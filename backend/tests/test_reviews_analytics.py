from __future__ import annotations


def attended_booking(w, visitor, units=1):
    t = w.make_tour()
    b = w.book(visitor, t, units).json()
    w.pay(b["id"], visitor)
    w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.guide))
    return t, b


def review(w, who, b, ttype, tid, rating, text):
    return w.client.post("/reviews", data={"booking_id": b["id"], "target_type": ttype, "target_id": tid, "rating": rating, "text": text}, headers=w.h(who))


def test_review_rules_and_deduced_sentiment(world):
    w = world
    v = w.visitors[0]
    t = w.make_tour()
    b = w.book(v, t).json()
    assert review(w, v, b, "TOUR", t, 5, "Wonderful experience").status_code == 409  # not attended yet
    w.pay(b["id"], v)
    w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.guide))
    r = review(w, v, b, "TOUR", t, 5, "A wonderful, beautiful experience")
    assert (r.status_code, r.json()["sentiment"]) == (201, "POSITIVE")
    assert "sentiment_score" not in r.json()  # the number stays inside the server
    assert review(w, v, b, "TOUR", t, 5, "Wonderful again").status_code == 409  # once per booking and target
    assert review(w, v, b, "GUIDE", w.guide, 2, "Terrible and boring, very bad").json()["sentiment"] == "NEGATIVE"
    assert review(w, v, b, "SITE", w.site, 3, "It was a site").json()["sentiment"] == "NEUTRAL"
    assert review(w, v, b, "SITE", w.site2, 3, "It was a site").status_code == 422  # not part of this tour
    assert review(w, w.visitors[1], b, "TOUR", t, 5, "Not my booking").status_code == 403
    # a rating is the reviewer's own and a text edit re-deduces the sentiment
    edited = w.client.patch(f"/reviews/{r.json()['id']}", data={"text": "Terrible, never again"}, headers=w.h(v)).json()
    assert (edited["sentiment"], edited["rating"]) == ("NEGATIVE", 5) and edited["edited_at"]


def test_review_lists_sorts_and_deletes(world):
    w = world
    t, b = attended_booking(w, w.visitors[0])
    _, b2 = attended_booking(w, w.visitors[1])
    t2 = b2["listing_id"]
    review(w, w.visitors[0], b, "TOUR", t, 5, "Wonderful and beautiful")
    w.clock.advance(hours=1)
    review(w, w.visitors[1], b2, "TOUR", t2, 1, "Terrible and boring")
    H = w.h(w.visitors[2])
    get = lambda q: [x["sentiment"] for x in w.client.get(f"/reviews?{q}", headers=H).json()["items"]]  # noqa: E731
    assert get("sort=newest") == ["NEGATIVE", "POSITIVE"] and get("sort=oldest") == ["POSITIVE", "NEGATIVE"]
    assert get("sort=positive") == ["POSITIVE", "NEGATIVE"] and get("sort=negative") == ["NEGATIVE", "POSITIVE"]
    assert get("sentiment=NEGATIVE") == ["NEGATIVE"] and get("sentiment=NEUTRAL") == []
    assert all("sentiment_score" not in x for x in w.client.get("/reviews?sort=positive", headers=H).json()["items"])
    assert len(w.client.get(f"/reviews?target_type=TOUR&target_id={t}", headers=H).json()["items"]) == 1
    rid = w.client.get("/reviews?sentiment=NEGATIVE", headers=H).json()["items"][0]["id"]
    assert w.client.delete(f"/reviews/{rid}", headers=H).status_code == 403
    assert w.client.delete(f"/reviews/{rid}", headers=w.h(w.desk)).status_code == 204
    assert len(get("")) == 1


def test_analytics_dashboards(world):
    w = world
    A = w.h(w.analytic)
    t, b = attended_booking(w, w.visitors[0], units=2)
    w.client.get(f"/tours/{t}", headers=w.h(w.visitors[1]))
    w.client.get(f"/sites/{w.site}/page", headers=w.h(w.visitors[1]))
    w.client.get(f"/guesthouses/{w.house}", headers=w.h(w.visitors[1]))
    review(w, w.visitors[0], b, "SITE", w.site, 5, "Wonderful beautiful place")
    review(w, w.visitors[0], b, "GUIDE", w.guide, 2, "Terrible and boring")
    q = lambda p: w.client.get(f"/analytics/{p}", headers=A)  # noqa: E731
    assert q("totals?listing_type=TOUR&listing_id=" + t).json() == {"VIEW": 1, "BOOKING": 1, "ATTENDANCE": 2, "REVIEW_POSITIVE": 0, "REVIEW_NEGATIVE": 0}
    site_totals = q(f"totals?listing_type=SITE&listing_id={w.site}").json()
    assert (site_totals["VIEW"], site_totals["BOOKING"], site_totals["REVIEW_POSITIVE"]) == (1, 1, 1)  # a tour booking counts for its sites
    assert q("top?listing_type=GUESTHOUSE").json()[0]["listing_id"] == w.house
    assert q("top?listing_type=SITE&kind=REVIEW_POSITIVE").json()[0]["listing_id"] == w.site
    months = q("distribution?by=month&kind=BOOKING&listing_type=TOUR").json()
    assert sum(months.values()) == 1 and months[str(w.clock.now().month)] == 1  # booked now (June)
    assert q("distribution?by=season&kind=BOOKING&listing_type=TOUR").json() == {"winter": 0, "spring": 0, "summer": 1, "autumn": 0}
    assert sum(q("distribution?by=weekday&kind=BOOKING&listing_type=TOUR").json().values()) == 1
    assert q(f"timeseries?listing_type=TOUR&listing_id={t}&kind=BOOKING&bucket=month").json()[0]["value"] == 1
    assert q("ratings?target_type=GUIDE").json() == [{"target_id": w.guide, "count": 1, "average": 2.0}]
    assert q(f"lead-times?listing_type=TOUR&listing_id={t}").json()["mean_hours"] == 240.0  # tour is 10 days away
    # cancelling undoes the booking count; only analytic people get in
    w.client.post(f"/tours/{t}/cancel", headers=w.h(w.guide))
    assert q("totals?listing_type=TOUR&listing_id=" + t).json()["BOOKING"] == 0
    assert w.client.get("/analytics/top?listing_type=SITE", headers=w.h(w.desk)).status_code == 403
    assert w.client.get("/analytics/top?listing_type=SITE", headers=w.h(w.admin)).status_code == 200
