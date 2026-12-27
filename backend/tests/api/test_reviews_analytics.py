from __future__ import annotations

from ..conftest import Api


def attended_booking(w: Api, visitor: str):
    t = w.make_tour()
    b = w.book(visitor, t).json()
    w.pay(b["id"], visitor)
    w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.guide))
    return t, b


def review(w: Api, who: str, b: dict, ttype: str, tid: str, rating: int, text: str):
    return w.client.post(
        "/reviews",
        data={"booking_id": b["id"], "target_type": ttype, "target_id": tid, "rating": rating, "text": text},
        headers=w.h(who),
    )


def test_review_rules_and_deduced_sentiment(world: Api):
    w = world
    v = w.visitors[0]
    t = w.make_tour()
    b = w.book(v, t).json()
    assert review(w, v, b, "TOUR", t, 5, "Wonderful experience").status_code == 409  # not attended yet
    w.pay(b["id"], v)
    w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.guide))
    r = review(w, v, b, "TOUR", t, 5, "A wonderful, beautiful experience")
    assert (r.status_code, r.json()["sentiment"], r.json()["commentor"]["id"]) == (201, "POSITIVE", v)
    assert r.json()["sentiment_score"] is None  # the number is for analysts and admins
    assert review(w, v, b, "TOUR", t, 5, "Wonderful again").status_code == 409  # once per booking and target
    assert review(w, v, b, "GUIDE", w.guide, 2, "Terrible and boring, very bad").json()["sentiment"] == "NEGATIVE"
    assert review(w, v, b, "SITE", w.site, 3, "It was a site").json()["sentiment"] == "NEUTRAL"
    assert review(w, v, b, "SITE", w.site2, 3, "It was a site").status_code == 409  # not part of this tour
    assert review(w, w.visitors[1], b, "TOUR", t, 5, "Not my booking").status_code == 403
    assert review(w, v, b, "SITE", w.site, 6, "Too high a rating").status_code == 422
    edited = w.client.patch(f"/reviews/{r.json()['id']}", data={"text": "Terrible, never again"}, headers=w.h(v)).json()
    assert (edited["sentiment"], edited["rating"]) == ("NEGATIVE", 5) and edited[
        "edited_at"
    ]  # a text edit re-deduces the sentiment


def test_only_analysts_and_admins_see_the_sentiment_score(world: Api):
    w = world
    t, b = attended_booking(w, w.visitors[0])
    review(w, w.visitors[0], b, "TOUR", t, 5, "Wonderful and beautiful")
    score = lambda who: w.client.get("/reviews", headers=w.h(who)).json()[0]["sentiment_score"]  # noqa: E731
    assert [score(x) for x in (w.visitors[1], w.guide, w.desk)] == [None, None, None]
    assert score(w.analyst) > 0 and score(w.admin) > 0


def test_review_lists_sorts_and_deletes(world: Api):
    w = world
    t, b = attended_booking(w, w.visitors[0])
    t2, b2 = attended_booking(w, w.visitors[1])
    review(w, w.visitors[0], b, "TOUR", t, 5, "Wonderful and beautiful")
    w.clock.advance(hours=1)
    review(w, w.visitors[1], b2, "TOUR", t2, 1, "Terrible and boring")
    H = w.h(w.visitors[2])
    get = lambda q: [x["sentiment"] for x in w.client.get(f"/reviews{q}", headers=H).json()]  # noqa: E731
    assert get("") == ["NEGATIVE", "POSITIVE"]  # newest first
    assert get(f"?target_id={t}") == ["POSITIVE"]
    rid = w.client.get(f"/reviews?target_id={t2}", headers=H).json()[0]["id"]
    assert w.client.delete(f"/reviews/{rid}", headers=H).status_code == 403
    assert w.client.delete(f"/reviews/{rid}", headers=w.h(w.desk)).status_code == 204
    assert len(get("")) == 1


def test_analytics_dashboards(world: Api):
    w = world
    A = w.h(w.analyst)
    t, b = attended_booking(w, w.visitors[0])
    w.client.get(f"/tours/{t}/details", headers=w.h(w.visitors[1]))
    w.client.get(f"/sites/{w.site}/details", headers=w.h(w.visitors[1]))
    w.client.get(f"/guesthouses/{w.house}/details", headers=w.h(w.visitors[1]))
    review(w, w.visitors[0], b, "SITE", w.site, 5, "Wonderful beautiful place")
    review(w, w.visitors[0], b, "GUIDE", w.guide, 2, "Terrible and boring")
    q = lambda p: w.client.get(f"/analytics/{p}", headers=A)  # noqa: E731
    assert q(f"listings/TOUR/{t}/totals").json() == {
        "VIEW": 1,
        "BOOKING": 1,
        "ATTENDANCE": 1,
        "REVIEW_POSITIVE": 0,
        "REVIEW_NEGATIVE": 0,
    }
    site_totals = q(f"listings/SITE/{w.site}/totals").json()
    assert (site_totals["VIEW"], site_totals["BOOKING"], site_totals["REVIEW_POSITIVE"]) == (
        1,
        1,
        1,
    )  # a tour booking counts for its sites
    assert q("top-listings?listing_type=GUESTHOUSE").json()[0]["listing"]["id"] == w.house
    assert q("top-listings?listing_type=SITE&kind=REVIEW_POSITIVE").json()[0]["count"] == 1
    months = q("activity-by-month?kind=BOOKING&listing_type=TOUR").json()
    assert sum(months.values()) == 1 and months[str(w.clock.now().month)] == 1
    assert sum(q("activity-by-season?kind=BOOKING&listing_type=TOUR").json().values()) == 1
    assert sum(q("activity-by-weekday?kind=BOOKING&listing_type=TOUR").json().values()) == 1
    assert q(f"timeseries?listing_type=TOUR&listing_id={t}&kind=BOOKING&bucket=month").json()[0]["value"] == 1
    assert (
        q("top-rated?target_type=GUIDE").json()[0]["target"]["id"],
        q("top-rated?target_type=GUIDE").json()[0]["average_rating"],
    ) == (w.guide, 2.0)
    assert q("top-rated").status_code == 422  # the target type is required
    row = q("top-listings?listing_type=SITE").json()[0]
    assert set(row) == {"listing", "kind", "count"} and row["listing"]["title"]["en"] == "Church of the Nativity"
    assert q("listing-types/SITE/totals").json()["VIEW"] == 1 and q("listing-types/TOUR/totals").json()["BOOKING"] == 1
    assert q(f"lead-times?listing_type=TOUR&listing_id={t}").json()["mean_hours"] == 240.0  # the tour is 10 days away
    w.client.post(f"/tours/{t}/cancel", headers=w.h(w.guide))  # cancelling undoes the booking count
    assert q(f"listings/TOUR/{t}/totals").json()["BOOKING"] == 0
    assert w.client.get("/analytics/top-listings?listing_type=SITE", headers=w.h(w.desk)).status_code == 403
    assert w.client.get("/analytics/top-listings?listing_type=SITE", headers=w.h(w.admin)).status_code == 200
