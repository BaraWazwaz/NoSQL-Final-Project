from __future__ import annotations

from .conftest import Api


def test_only_guides_create_tours_and_the_guide_is_the_actor(world: Api):
    w = world
    assert w.client.post("/tours", data=w.tour_body(), headers=w.h(w.visitors[0])).status_code == 403
    t = w.client.get(f"/tours/{w.make_tour()}", headers=w.h(w.visitors[0])).json()
    assert (t["guide"]["id"], t["status"], t["sites"][0]["id"]) == (w.guide, "SCHEDULED", w.site)
    assert t["guide"]["name"]["en"] == "Guide One" and t["sites"][0]["name"]["en"] == "Church of the Nativity"  # embedded copies


def test_guide_flow_attend_start_complete(world: Api):
    w = world
    t = w.make_tour()
    bookings = [w.book(v, t).json() for v in w.visitors[:3]]
    for b, v in zip(bookings, w.visitors):
        w.pay(b["id"], v)
    H = w.h(w.guide)
    assert w.client.post(f"/bookings/{bookings[0]['id']}/attend", headers=H).json()["status"] == "ATTENDED"
    assert w.client.post(f"/bookings/{bookings[0]['id']}/attend", headers=H).status_code == 409  # already registered
    assert w.client.post(f"/bookings/{bookings[1]['id']}/attend", headers=w.h(w.guide2)).status_code == 403
    assert w.client.post(f"/tours/{t}/start", headers=w.h(w.guide2)).status_code == 403
    assert w.client.post(f"/tours/{t}/complete", headers=H).status_code == 409  # not started
    assert w.client.post(f"/tours/{t}/start", headers=H).json()["status"] == "RUNNING"
    assert w.book(w.visitors[4], t).status_code == 409  # booking only while SCHEDULED
    assert w.client.post(f"/bookings/{bookings[2]['id']}/attend", headers=H).json()["status"] == "ATTENDED"  # a latecomer joins
    assert w.client.post(f"/bookings/{bookings[1]['id']}/cancel", headers=w.h(w.visitors[1])).status_code == 409  # no walking out with a refund
    assert w.client.post(f"/tours/{t}/complete", headers=H).json()["status"] == "COMPLETED"
    assert w.client.post(f"/tours/{t}/cancel", headers=H).status_code == 409
    assert w.client.post(f"/bookings/{bookings[1]['id']}/attend", headers=H).status_code == 409  # the tour is over


def test_guide_lists_the_bookings_of_their_own_tour_only(world: Api):
    w = world
    t = w.make_tour()
    w.book(w.visitors[0], t)
    assert len(w.client.get(f"/bookings?listing_id={t}", headers=w.h(w.guide)).json()["items"]) == 1
    assert w.client.get(f"/bookings?listing_id={t}", headers=w.h(w.guide2)).status_code == 403
    assert w.client.get("/bookings", headers=w.h(w.guide)).status_code == 403


def test_aborting_a_running_tour_refunds_everyone(world: Api):
    w = world
    t = w.make_tour(price=100, capacity=10)
    b = [w.book(v, t).json() for v in w.visitors[:3]]
    w.pay(b[0]["id"], w.visitors[0])
    w.pay(b[1]["id"], w.visitors[1])
    H = w.h(w.guide)
    w.client.post(f"/bookings/{b[0]['id']}/attend", headers=H)
    w.client.post(f"/tours/{t}/start", headers=H)
    out = w.client.post(f"/tours/{t}/cancel", headers=H).json()
    assert (out["tour"]["status"], out["bookings_cancelled"]) == ("CANCELLED", 3)
    got = {x["id"]: x for x in w.client.get("/bookings", headers=w.h(w.desk)).json()["items"]}
    assert [(got[x["id"]]["status"], got[x["id"]]["refund_amount"]) for x in b] == [("CANCELLED", 100), ("CANCELLED", 100), ("CANCELLED", 0)]
    assert w.client.get(f"/tours/{t}", headers=H).json()["participants"] == []


def test_tour_filters(world: Api):
    w = world
    a, b = w.make_tour(), w.make_tour(guide=w.guide2, days=20)
    w.client.post(f"/tours/{a}/start", headers=w.h(w.guide))
    get = lambda q: [t["id"] for t in w.client.get(f"/tours?{q}", headers=w.h(w.visitors[0])).json()["items"]]  # noqa: E731
    assert sorted(get("")) == sorted([a, b])
    assert get(f"guide_id={w.guide2}") == [b]
    assert get("status=RUNNING") == [a]
    assert get(f"site_id={w.site}&name=walk&status=SCHEDULED&status=RUNNING&newest_first=true") == [b, a]
    assert get("name=zzz") == []


def test_editing_a_tour_protects_bookings(world: Api):
    w = world
    t = w.make_tour(capacity=5)
    for v in w.visitors[:3]:
        w.book(v, t)
    assert w.client.put(f"/tours/{t}", data=w.tour_body(capacity=2), headers=w.h(w.guide)).status_code == 409  # fewer seats than visitors
    assert w.client.put(f"/tours/{t}", data=w.tour_body(capacity=5, days=11), headers=w.h(w.guide)).status_code == 409  # moving a booked tour
    ok = {**w.tour_body(capacity=8), "title_en": "Renamed"}
    assert w.client.put(f"/tours/{t}", data=ok, headers=w.h(w.guide)).json()["title"]["en"] == "Renamed"
    assert w.client.put(f"/tours/{t}", data=ok, headers=w.h(w.guide2)).status_code == 403
    assert len(w.client.get(f"/tours/{t}", headers=w.h(w.guide)).json()["participants"]) == 3  # an edit never drops the seats


def test_profiles_by_account_type(world: Api):
    w = world
    r = w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": [w.site, w.site2], "bio_en": "Licensed guide"}, headers=w.h(w.guide))
    assert r.status_code == 200 and [s["id"] for s in r.json()["expertise"]] == [w.site, w.site2]
    ids = lambda q: [g["id"] for g in w.client.get(f"/guides{q}", headers=w.h(w.visitors[0])).json()["items"]]  # noqa: E731
    assert ids(f"?site_id={w.site2}") == [w.guide] and ids("?name=guide two") == [w.guide2] and len(ids("")) == 2
    assert w.client.patch(f"/accounts/{w.guide}", data={"bio_en": "x"}, headers=w.h(w.guide2)).status_code == 403
    assert w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": ["nope"]}, headers=w.h(w.guide)).status_code == 422
    assert w.client.get(f"/guides/{w.visitors[0]}", headers=w.h(w.guide)).status_code == 404
    # a visitor has no expertise and a desk account has no profile at all
    assert w.client.patch(f"/accounts/{w.visitors[0]}", data={"expertise_site_ids": [w.site]}, headers=w.h(w.visitors[0])).status_code == 422
    assert w.client.patch(f"/accounts/{w.visitors[0]}", data={"interests": ["food"], "bio_en": "Hi"}, headers=w.h(w.visitors[0])).json()["interests"] == ["food"]
    assert w.client.patch(f"/accounts/{w.desk}", data={"bio_en": "Hi"}, headers=w.h(w.desk)).status_code == 422


def test_tour_listing_is_cached_and_follows_every_seat(world: Api, monkeypatch):
    w, reads = world, []
    t = w.make_tour(capacity=3)
    real = w.c.ctx.r.tours.list
    monkeypatch.setattr(w.c.ctx.r.tours, "list", lambda *a: reads.append(a) or real(*a))

    def seats(who: str = w.visitors[5], **params):
        items = w.client.get("/tours", params=params, headers=w.h(who)).json()["items"]
        return [(i["id"], i["seats_left"], len(i["participants"])) for i in items]

    assert seats() == seats() == [(t, 3, 0)] and len(reads) == 1  # the second answer came from the cache
    assert seats(name="nothing like this") == [] and len(reads) == 2  # other filters, another entry
    assert seats(name="nothing like this") == [] and len(reads) == 2  # an empty list is cached too
    booking = w.book(w.visitors[0], t).json()["id"]
    assert seats() == [(t, 2, 0)]  # a new booking empties the cached lists
    assert seats(w.guide) == [(t, 2, 1)]  # same entry, but the guide may see who holds the seat
    w.client.post(f"/bookings/{booking}/cancel", headers=w.h(w.visitors[0]))
    assert seats() == [(t, 3, 0)]
