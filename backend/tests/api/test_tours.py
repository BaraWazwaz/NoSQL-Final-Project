from __future__ import annotations

from datetime import timedelta

from ..conftest import Api


def test_only_guides_create_tours_and_the_guide_is_the_actor(world: Api):
    w = world
    assert w.client.post("/tours", data=w.tour_body(), headers=w.h(w.visitors[0])).status_code == 403
    t = w.client.get(f"/tours/{w.make_tour()}/details", headers=w.h(w.visitors[0])).json()
    assert (t["guide"]["id"], t["status"], t["sites"][0]["id"]) == (w.guide, "SCHEDULED", w.site)
    assert (
        t["guide"]["name"]["en"] == "Guide One" and t["sites"][0]["name"]["en"] == "Church of the Nativity"
    )  # embedded copies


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
    assert (
        w.client.post(f"/bookings/{bookings[2]['id']}/attend", headers=H).json()["status"] == "ATTENDED"
    )  # a latecomer joins
    assert (
        w.client.post(f"/bookings/{bookings[1]['id']}/cancel", headers=w.h(w.visitors[1])).status_code == 409
    )  # no walking out with a refund
    assert w.client.post(f"/tours/{t}/complete", headers=H).json()["status"] == "COMPLETED"
    assert w.client.post(f"/tours/{t}/cancel", headers=H).status_code == 409
    assert w.client.post(f"/bookings/{bookings[1]['id']}/attend", headers=H).status_code == 409  # the tour is over


def test_guide_lists_the_bookings_of_their_own_tour_only(world: Api):
    w = world
    t = w.make_tour()
    w.book(w.visitors[0], t)
    assert len(w.client.get(f"/tours/{t}/bookings", headers=w.h(w.guide)).json()) == 1
    assert w.client.get(f"/tours/{t}/bookings", headers=w.h(w.guide2)).status_code == 403
    assert w.client.get("/bookings", headers=w.h(w.guide)).status_code == 403  # the desk list is not for guides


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
    got = {x["id"]: w.client.get(f"/bookings/{x['id']}", headers=w.h(w.desk)).json() for x in b}
    assert [(got[x["id"]]["status"], got[x["id"]]["refund_amount"]) for x in b] == [
        ("CANCELLED", 100),
        ("CANCELLED", 100),
        ("CANCELLED", 0),
    ]
    assert "participants" not in w.client.get(f"/tours/{t}/details", headers=H).json()


def test_tour_filters(world: Api):
    w = world
    a, b = w.make_tour(), w.make_tour(days=20)
    w.client.post(f"/tours/{a}/start", headers=w.h(w.guide))
    get = lambda q: [t["id"] for t in w.client.get(f"/tours?{q}", headers=w.h(w.visitors[0])).json()]  # noqa: E731
    assert sorted(get("")) == sorted([a, b])
    assert get("status=RUNNING") == [a]
    assert get(f"site_id={w.site}") == [a, b]  # soonest first
    assert get(f"from_date={(w.clock.now() + timedelta(days=15)).isoformat().replace('+', '%2B')}") == [b]
    day = lambda n: (w.clock.now() + timedelta(days=n)).isoformat().replace("+", "%2B")  # noqa: E731
    assert get(f"to_date={day(15)}") == [a]
    assert get(f"from_date={day(15)}&to_date={day(25)}") == [b]
    assert w.client.get(f"/tours?site_id={w.site}&status=RUNNING", headers=w.h(w.visitors[0])).status_code == 422


def test_editing_a_tour_protects_bookings(world: Api):
    w = world
    t = w.make_tour(capacity=5)
    for v in w.visitors[:3]:
        w.book(v, t)
    assert (
        w.client.put(f"/tours/{t}", data=w.tour_body(capacity=2), headers=w.h(w.guide)).status_code == 409
    )  # fewer seats than visitors
    assert (
        w.client.put(f"/tours/{t}", data=w.tour_body(capacity=5, days=11), headers=w.h(w.guide)).status_code == 409
    )  # moving a booked tour
    ok = {**w.tour_body(capacity=8), "title_en": "Renamed"}
    assert w.client.put(f"/tours/{t}", data=ok, headers=w.h(w.guide)).json()["title"]["en"] == "Renamed"
    assert w.client.put(f"/tours/{t}", data=ok, headers=w.h(w.guide2)).status_code == 403
    assert (
        len(w.client.get(f"/tours/{t}", headers=w.h(w.guide)).json()["participants"]) == 3
    )  # an edit never drops the seats


def test_tour_listing_follows_every_seat_and_never_names_the_holders(world: Api):
    w = world
    t = w.make_tour(capacity=3)

    def seats_left():
        items = w.client.get("/tours", headers=w.h(w.visitors[5])).json()
        assert all(
            "participants" not in item for item in items
        )  # a list says how many seats are left, not who holds them
        return [(i["id"], i["seats_left"]) for i in items]

    assert seats_left() == [(t, 3)]
    booking = w.book(w.visitors[0], t).json()["id"]
    assert seats_left() == [(t, 2)]
    assert len(w.client.get(f"/tours/{t}", headers=w.h(w.guide)).json()["participants"]) == 1  # the guide may see them
    w.client.post(f"/bookings/{booking}/cancel", headers=w.h(w.visitors[0]))
    assert seats_left() == [(t, 3)]


def test_tour_details_count_seats_and_say_only_whether_you_are_booked(world: Api):
    w = world
    t = w.make_tour()
    w.book(w.visitors[0], t)
    mine = w.client.get(f"/tours/{t}/details", headers=w.h(w.visitors[0])).json()
    other = w.client.get(f"/tours/{t}/details", headers=w.h(w.visitors[1])).json()
    assert (mine["seats_taken"], mine["booked"], other["seats_taken"], other["booked"]) == (1, True, 1, False)
