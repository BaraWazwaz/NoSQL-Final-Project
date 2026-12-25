from __future__ import annotations


def test_only_guides_create_tours_and_the_guide_is_the_actor(world):
    w = world
    assert w.client.post("/tours", json=w.tour_body(), headers=w.h(w.visitors[0])).status_code == 403
    r = w.client.post("/tours", json={**w.tour_body(), "guide_id": "x"}, headers=w.h(w.guide))
    assert r.status_code == 422  # a guide never names another guide
    t = w.client.get(f"/tours/{w.make_tour()}", headers=w.h(w.visitors[0])).json()
    assert (t["guide_id"], t["status"], t["sites"][0]["id"]) == (w.guide, "SCHEDULED", w.site)


def test_guide_flow_attend_start_complete(world):
    w = world
    t = w.make_tour()
    bookings = [w.book(v, t, 1).json() for v in w.visitors[:3]]
    for b, v in zip(bookings, w.visitors):
        w.pay(b["id"], v)
    H = w.h(w.guide)
    # the guide registers the visitors who showed up, then starts the tour
    assert w.client.post(f"/bookings/{bookings[0]['id']}/attend", headers=H).json()["status"] == "ATTENDED"
    assert w.client.post(f"/bookings/{bookings[0]['id']}/attend", headers=H).status_code == 409  # already registered
    assert w.client.post(f"/bookings/{bookings[1]['id']}/attend", headers=w.h(w.guide2)).status_code == 403
    assert w.client.post(f"/tours/{t}/start", headers=w.h(w.guide2)).status_code == 403
    assert w.client.post(f"/tours/{t}/complete", headers=H).status_code == 409  # not started
    assert w.client.post(f"/tours/{t}/start", headers=H).json()["status"] == "RUNNING"
    assert w.book(w.visitors[4], t).status_code == 409  # booking only while SCHEDULED
    late = w.client.post(f"/bookings/{bookings[2]['id']}/attend", headers=H)  # latecomer joins while running
    assert late.json()["status"] == "ATTENDED"
    # a visitor cannot walk out of a running tour with a refund
    assert w.client.post(f"/bookings/{bookings[1]['id']}/cancel", headers=w.h(w.visitors[1])).status_code == 409
    assert w.client.post(f"/tours/{t}/complete", headers=H).json()["status"] == "COMPLETED"
    assert w.client.post(f"/tours/{t}/cancel", headers=H).status_code == 409
    assert w.client.post(f"/bookings/{bookings[1]['id']}/attend", headers=H).status_code == 409  # tour is over


def test_guide_lists_the_bookings_of_their_own_tour_only(world):
    w = world
    t = w.make_tour()
    w.book(w.visitors[0], t)
    assert len(w.client.get(f"/bookings?listing_id={t}", headers=w.h(w.guide)).json()["items"]) == 1
    assert w.client.get(f"/bookings?listing_id={t}", headers=w.h(w.guide2)).status_code == 403
    assert w.client.get("/bookings", headers=w.h(w.guide)).status_code == 403


def test_aborting_a_running_tour_refunds_everyone(world):
    w = world
    t = w.make_tour(price=100, capacity=10)
    b = [w.book(v, t, 2).json() for v in w.visitors[:3]]
    w.pay(b[0]["id"], w.visitors[0])
    w.pay(b[1]["id"], w.visitors[1])
    H = w.h(w.guide)
    w.client.post(f"/bookings/{b[0]['id']}/attend", headers=H)
    w.client.post(f"/tours/{t}/start", headers=H)
    out = w.client.post(f"/tours/{t}/cancel", headers=H).json()
    assert (out["tour"]["status"], out["bookings_cancelled"]) == ("CANCELLED", 3)
    got = {x["id"]: x for x in w.client.get("/bookings", headers=w.h(w.desk)).json()["items"]}
    assert [(got[x["id"]]["status"], got[x["id"]]["refund_amount"]) for x in b] == [("CANCELLED", 200), ("CANCELLED", 200), ("CANCELLED", 0)]


def test_tour_filters(world):
    w = world
    a, b = w.make_tour(), w.make_tour(guide=w.guide2, days=20)
    w.client.post(f"/tours/{a}/start", headers=w.h(w.guide))
    get = lambda q: [t["id"] for t in w.client.get(f"/tours?{q}", headers=w.h(w.visitors[0])).json()["items"]]  # noqa: E731
    assert sorted(get("")) == sorted([a, b])
    assert get(f"guide_id={w.guide2}") == [b]
    assert get("status=RUNNING") == [a]
    assert get(f"site_id={w.site}&name=walk&status=SCHEDULED&status=RUNNING&newest_first=true") == [b, a]
    assert get("name=zzz") == []


def test_editing_a_tour_protects_bookings(world):
    w = world
    t = w.make_tour(capacity=5)
    w.book(w.visitors[0], t, 3)
    body = w.tour_body(capacity=2)
    assert w.client.put(f"/tours/{t}", json=body, headers=w.h(w.guide)).status_code == 409
    other = w.tour_body(capacity=5, days=11)
    assert w.client.put(f"/tours/{t}", json=other, headers=w.h(w.guide)).status_code == 409  # moving a booked tour
    ok = {**w.tour_body(capacity=8), "title": {"en": "Renamed"}}
    assert w.client.put(f"/tours/{t}", json=ok, headers=w.h(w.guide)).json()["title"]["en"] == "Renamed"
    assert w.client.put(f"/tours/{t}", json=ok, headers=w.h(w.guide2)).status_code == 403


def test_guide_edits_own_profile_and_expertise(world):
    w = world
    r = w.client.patch(f"/accounts/{w.guide}", json={"expertise_site_ids": [w.site, w.site2]}, headers=w.h(w.guide))
    assert r.status_code == 200
    ids = lambda q: [g["id"] for g in w.client.get(f"/guides{q}", headers=w.h(w.visitors[0])).json()["items"]]  # noqa: E731
    assert ids(f"?site_id={w.site2}") == [w.guide]
    assert ids("?name=guide two") == [w.guide2]
    assert len(ids("")) == 2
    assert w.client.patch(f"/accounts/{w.guide}", json={"bio": {"en": "x"}}, headers=w.h(w.guide2)).status_code == 403
    assert w.client.patch(f"/accounts/{w.guide}", json={"expertise_site_ids": ["nope"]}, headers=w.h(w.guide)).status_code == 422
    assert w.client.get(f"/guides/{w.visitors[0]}", headers=w.h(w.guide)).status_code == 404
