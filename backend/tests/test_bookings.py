from __future__ import annotations

import threading
from datetime import timedelta

from .conftest import Api


def test_everything_needs_an_account(world: Api):
    w = world
    assert w.client.get("/sites").status_code == 401
    assert w.client.get("/sites", headers={"X-Account-Id": "nope"}).status_code == 401
    assert w.client.get("/sites", headers=w.h(w.visitors[0])).status_code == 200


def test_each_account_type_has_its_own_route(world: Api):
    w = world
    body = {"name_en": "New", "email": "new@test.example"}
    assert w.client.post("/accounts/visitors", data=body).status_code == 201  # open sign-up
    assert w.client.post("/accounts/visitors", data=body).status_code == 409  # same email
    guide = {"name_en": "G", "email": "g@test.example", "expertise_site_ids": [w.site]}
    assert w.client.post("/accounts/guides", data=guide).status_code == 401
    assert w.client.post("/accounts/guides", data=guide, headers=w.h(w.desk)).status_code == 403  # only the admin
    made = w.client.post("/accounts/guides", data=guide, headers=w.h(w.admin)).json()
    assert (made["role"], made["expertise"][0]["id"]) == ("GUIDE", w.site)  # the guide embeds a copy of the site
    for route, role in (("desk", "DESK"), ("analysts", "ANALYST"), ("admins", "ADMIN")):
        r = w.client.post(f"/accounts/{route}", data={"name_en": role, "email": f"{role.lower()}@test.example"}, headers=w.h(w.admin))
        assert (r.status_code, r.json()["role"]) == (201, role)
        assert not {"bio", "pfp", "interests", "expertise"} & r.json().keys()  # staff accounts carry no profile
    visitor = w.client.post("/accounts/visitors", data={"name_en": "V", "email": "v@test.example"}).json()
    assert "expertise" not in visitor and visitor["role"] == "VISITOR"
    assert w.client.post("/accounts/visitors", data={"email": "x@test.example"}).status_code == 422  # a name in some language is needed


def test_input_formats_are_checked(world: Api):
    w = world
    bad_email = w.client.post("/accounts/visitors", data={"name_en": "X", "email": "not-an-email"})
    assert (bad_email.status_code, bad_email.json()["error"]["code"]) == (422, "INVALID")
    H = w.h(w.admin)
    site = {"name_en": "x", "description_en": "y", "city": "c", "lat": 31, "lng": 35}
    assert w.client.post("/sites", data={**site, "lat": 95}, headers=H).status_code == 422
    assert w.client.post("/sites", data={**site, "photo_urls": ["javascript:alert(1)"]}, headers=H).status_code == 422
    assert w.client.post("/sites", data={**site, "nearby_site_ids": ["bad id!"]}, headers=H).status_code == 422
    contact = {"line_name_en": "Reception", "contact_method": "PHONE", "contact_address": "call me maybe"}
    assert w.client.post(f"/guesthouses/{w.house}/contacts", data=contact, headers=H).status_code == 422
    assert w.client.post(f"/guesthouses/{w.house}/contacts", data={**contact, "contact_address": "+970 2 274 0000"}, headers=H).status_code == 201
    assert w.client.post("/tours", data={**w.tour_body(), "capacity": 0}, headers=w.h(w.guide)).status_code == 422
    assert w.client.get("/bookings?limit=0", headers=w.h(w.visitors[0])).status_code == 422
    assert w.book(w.visitors[0], w.make_tour(), key="short").status_code == 422  # the Idempotency-Key must be 8+ characters


def test_tour_seats_are_one_per_booking(world: Api):
    w = world
    t = w.make_tour(capacity=2)
    first = w.book(w.visitors[0], t)
    assert (first.status_code, first.json()["status"], first.json()["total_invoice_ils"]) == (201, "PENDING_PAYMENT", 100)
    assert w.book(w.visitors[0], t).json()["error"]["code"] == "DUPLICATE_BOOKING"  # the same visitor holds a seat already
    assert w.book(w.visitors[1], t).status_code == 201
    refused = w.book(w.visitors[2], t, key="retry-key-1")
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "CAPACITY_EXCEEDED")
    assert w.client.get(f"/tours/{t}", headers=w.h(w.visitors[2])).json()["seats_left"] == 0
    assert [p["id"] for p in w.client.get(f"/tours/{t}", headers=w.h(w.guide)).json()["participants"]] == w.visitors[:2]
    w.client.post(f"/bookings/{first.json()['id']}/cancel", headers=w.h(w.visitors[0]))  # a seat is free again
    assert w.book(w.visitors[2], t, key="retry-key-1").status_code == 201  # and a refused request did not burn its key


def test_seats_are_atomic_under_concurrency(world: Api):
    w = world
    t = w.make_tour(capacity=3)
    codes: list[int] = []
    threads = [threading.Thread(target=lambda v=v: codes.append(w.book(v, t).status_code)) for v in w.visitors]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert sorted(codes) == [201, 201, 201, 409, 409, 409]


def test_idempotency_key_makes_a_repeat_a_duplicate(world: Api):
    w = world
    t = w.make_tour()
    assert w.book(w.visitors[0], t, key="same-key-1").status_code == 201
    again = w.book(w.visitors[0], t, key="same-key-1")
    assert (again.status_code, again.json()["error"]["code"]) == (409, "DUPLICATE_REQUEST")
    assert len(w.client.get("/bookings", headers=w.h(w.visitors[0])).json()["items"]) == 1
    assert w.book(w.visitors[1], t, key="same-key-1").status_code == 201  # keys belong to the account


def test_only_visitors_book(world: Api):
    w = world
    assert w.book(w.guide, w.make_tour()).status_code == 403


def test_unpaid_booking_expires_after_20_minutes(world: Api):
    w = world
    t = w.make_tour()
    b1 = w.book(w.visitors[0], t).json()
    b2 = w.book(w.visitors[1], t).json()
    assert w.pay(b1["id"], w.visitors[0]).json()["status"] == "PAID"
    w.clock.advance(minutes=21)
    assert w.pay(b2["id"], w.visitors[1]).json()["error"]["code"] == "BOOKING_EXPIRED"
    assert w.client.get(f"/bookings/{b2['id']}", headers=w.h(w.visitors[1])).json()["status"] == "EXPIRED"
    assert w.client.get(f"/tours/{t}", headers=w.h(w.visitors[1])).json()["seats_left"] == 4  # the seat is free again


def test_refund_policy(world: Api):
    w = world
    far, near = w.make_tour(days=10), w.make_tour(days=1)
    a = w.book(w.visitors[0], far).json()
    w.pay(a["id"], w.visitors[0])
    assert w.client.post(f"/bookings/{a['id']}/cancel", headers=w.h(w.visitors[0])).json()["refund_amount"] == 100
    b = w.book(w.visitors[0], near).json()
    w.pay(b["id"], w.visitors[0])
    out = w.client.post(f"/bookings/{b['id']}/cancel", headers=w.h(w.visitors[0])).json()
    assert (out["status"], out["refund_amount"]) == ("CANCELLED", 0)  # less than 48 hours before the start
    c = w.book(w.visitors[1], near).json()
    w.pay(c["id"], w.visitors[1])
    assert w.client.post(f"/bookings/{c['id']}/cancel", headers=w.h(w.desk)).json()["refund_amount"] == 100  # the desk always refunds in full
    d = w.book(w.visitors[2], near).json()
    assert w.client.post(f"/bookings/{d['id']}/cancel", headers=w.h(w.desk)).json()["refund_amount"] == 0  # nothing was paid


def test_cannot_touch_somebody_elses_booking(world: Api):
    w = world
    b = w.book(w.visitors[0], w.make_tour()).json()
    assert w.pay(b["id"], w.visitors[1]).status_code == 403
    assert w.client.post(f"/bookings/{b['id']}/cancel", headers=w.h(w.visitors[1])).status_code == 403


def test_guesthouse_room_nights(world: Api):
    w = world
    r = w.stay(w.visitors[0])
    assert (r.status_code, r.json()["total_invoice_ils"], r.json()["listing"]["room_id"]) == (201, 400, w.room)
    taken = w.stay(w.visitors[1])  # the same room, the same nights
    assert (taken.status_code, taken.json()["error"]["code"]) == (409, "CAPACITY_EXCEEDED")
    assert w.stay(w.visitors[1], room=w.room2).status_code == 201  # another room is free
    assert w.stay(w.visitors[2], days_ahead=7).status_code == 201  # the day the first stay leaves is free
    assert w.stay(w.visitors[3], days_ahead=6).status_code == 409  # one night overlaps
    house = w.client.get(f"/guesthouses/{w.house}", headers=w.h(w.visitors[0])).json()
    assert len(house["rooms"][0]["available_dates"]) == 60 + 1 - 4  # 61 free nights minus the two stays
    w.client.post(f"/bookings/{r.json()['id']}/cancel", headers=w.h(w.visitors[0]))
    assert w.stay(w.visitors[3], days_ahead=6, nights=1).status_code == 201  # cancelling gave the nights back


def test_guesthouse_request_is_checked(world: Api):
    w = world
    arrival = w.clock.now() + timedelta(days=5)
    ask = lambda **q: w.book(w.visitors[0], w.house, listing_type="GUESTHOUSE", **q)  # noqa: E731
    assert ask(room_id=w.room).status_code == 422  # no dates
    assert ask(room_id="nope", arrival=arrival.isoformat(), departure=(arrival + timedelta(days=1)).isoformat()).status_code == 422
    assert ask(room_id=w.room, arrival=arrival.isoformat(), departure=arrival.isoformat()).status_code == 422  # no night
    past = w.clock.now() - timedelta(days=1)
    assert ask(room_id=w.room, arrival=past.isoformat(), departure=arrival.isoformat()).status_code == 422
    assert w.book(w.visitors[0], w.make_tour(), room_id=w.room).status_code == 422  # a tour has no rooms


def test_guesthouse_arrival_is_reported_by_the_desk(world: Api):
    w = world
    b = w.stay(w.visitors[0], days_ahead=2, nights=1).json()
    w.pay(b["id"], w.visitors[0])
    assert w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.desk)).status_code == 409  # not arrived yet
    w.clock.advance(days=2, hours=1)
    assert w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.visitors[0])).status_code == 403
    assert w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.desk)).json()["status"] == "ATTENDED"


def test_my_bookings_filters_and_sorts(world: Api):
    w = world
    v = w.visitors[0]
    t1, t2 = w.make_tour(days=3, price=50), w.make_tour(days=6, price=300)
    w.book(v, t1)
    w.clock.advance(minutes=1)  # distinct created_at so the sort is meaningful
    b2 = w.book(v, t2).json()
    w.pay(b2["id"], v)
    w.stay(v, days_ahead=4)
    get = lambda q: w.client.get(f"/bookings?{q}", headers=w.h(v)).json()["items"]  # noqa: E731
    assert len(get("")) == 3
    assert len(get("listing_type=TOUR")) == 2 and len(get("listing_type=GUESTHOUSE")) == 1
    assert len(get("listing_type=TOUR&listing_type=GUESTHOUSE")) == 3
    assert [b["id"] for b in get("status=PAID")] == [b2["id"]]
    assert len(get("min_price=100")) == 2 and len(get("max_price=100")) == 1
    assert len(get("name=olive")) == 1
    assert [b["listing"]["id"] for b in get("sort=oldest&listing_type=TOUR")] == [t1, t2]
    assert [b["listing"]["id"] for b in get("sort=newest&listing_type=TOUR")] == [t2, t1]
    start = (w.clock.now() + timedelta(days=5)).isoformat().replace("+", "%2B")
    assert [b["listing"]["id"] for b in get(f"listing_type=TOUR&starts_from={start}")] == [t2]
    assert w.client.get("/bookings", headers=w.h(w.visitors[1])).json()["items"] == []  # other people's bookings are invisible
    assert len(w.client.get(f"/bookings?visitor_id={v}", headers=w.h(w.desk)).json()["items"]) == 3
    assert len(w.client.get("/bookings?status=PAID", headers=w.h(w.desk)).json()["items"]) == 1


def test_pagination(world: Api):
    w = world
    for _ in range(6):
        w.make_tour()
    p = w.client.get("/tours?limit=4", headers=w.h(w.visitors[0])).json()
    assert (len(p["items"]), p["next_offset"]) == (4, 4)
    p = w.client.get("/tours?limit=4&offset=4", headers=w.h(w.visitors[0])).json()
    assert (len(p["items"]), p["next_offset"]) == (2, None)
