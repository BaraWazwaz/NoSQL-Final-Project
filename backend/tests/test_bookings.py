from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta


def test_everything_needs_an_account(world):
    w = world
    assert w.client.get("/sites").status_code == 401
    assert w.client.get("/sites", headers={"X-Account-Id": "nope"}).status_code == 401
    assert w.client.get("/sites", headers=w.h(w.visitors[0])).status_code == 200


def test_each_account_type_has_its_own_route(world):
    w = world
    body = {"name_en": "New", "email": "new@t.example"}
    assert w.client.post("/accounts/visitors", data=body).status_code == 201  # open sign-up
    assert w.client.post("/accounts/visitors", data=body).status_code == 409  # same email
    guide = {"name_en": "G", "email": "g@t.example", "expertise_site_ids": [w.site], "services_en": ["Walking tours"], "services_ar": ["جولات مشي"]}
    assert w.client.post("/accounts/guides", data=guide).status_code == 401
    assert w.client.post("/accounts/guides", data=guide, headers=w.h(w.desk)).status_code == 403  # only the admin
    made = w.client.post("/accounts/guides", data=guide, headers=w.h(w.admin))
    assert (made.status_code, made.json()["role"], made.json()["services"][0]["ar"]) == (201, "GUIDE", "جولات مشي")
    for route, role in (("desk", "DESK"), ("analysts", "ANALYTIC"), ("admins", "ADMIN")):
        r = w.client.post(f"/accounts/{route}", data={"name_en": role, "email": f"{role}@t.example"}, headers=w.h(w.admin))
        assert (r.status_code, r.json()["role"]) == (201, role)
    assert w.client.post("/accounts/visitors", data={"email": "x@t.example"}).status_code == 422  # a name in some language is needed


def test_tour_booking_and_capacity(world):
    w = world
    t = w.make_tour(capacity=5)
    assert w.book(w.visitors[0], t, 3).status_code == 201
    r = w.book(w.visitors[1], t, 3)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "CAPACITY_EXCEEDED")
    assert w.book(w.visitors[1], t, 2).status_code == 201
    assert w.client.get(f"/tours/{t}", headers=w.h(w.visitors[2])).json()["seats_left"] == 0


def test_capacity_is_atomic_under_concurrency(world):
    w = world
    t = w.make_tour(capacity=3)
    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(lambda v: w.book(v, t, 1).status_code, w.visitors))
    assert sorted(codes) == [201, 201, 201, 409, 409, 409]


def test_idempotency(world):
    w = world
    t = w.make_tour()
    first = w.book(w.visitors[0], t, 2, key="same-key-1")
    again = w.book(w.visitors[0], t, 2, key="same-key-1")
    assert (again.status_code, again.headers["Idempotent-Replayed"], again.json()["id"]) == (200, "true", first.json()["id"])
    reused = w.book(w.visitors[0], t, 3, key="same-key-1")
    assert reused.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"


def test_duplicate_active_booking_is_refused(world):
    w = world
    t = w.make_tour()
    w.book(w.visitors[0], t, 1)
    assert w.book(w.visitors[0], t, 1).json()["error"]["code"] == "DUPLICATE_BOOKING"


def test_only_visitors_book(world):
    w = world
    assert w.book(w.guide, w.make_tour()).status_code == 403


def test_pay_then_unpaid_booking_expires_after_20_minutes(world):
    w = world
    t = w.make_tour()
    b1 = w.book(w.visitors[0], t, 1).json()
    b2 = w.book(w.visitors[1], t, 1).json()
    assert w.pay(b1["id"], w.visitors[0]).json()["status"] == "PAID"
    w.clock.advance(minutes=21)
    assert w.pay(b2["id"], w.visitors[1]).json()["error"]["code"] == "BOOKING_EXPIRED"
    assert w.client.get(f"/bookings/{b2['id']}", headers=w.h(w.visitors[1])).json()["status"] == "EXPIRED"
    assert w.client.get(f"/tours/{t}", headers=w.h(w.visitors[1])).json()["seats_left"] == 4  # the seat is free again


def test_refund_policy_for_visitors(world):
    w = world
    far, near = w.make_tour(days=10), w.make_tour(days=1)
    a = w.book(w.visitors[0], far, 2).json()
    w.pay(a["id"], w.visitors[0])
    assert w.client.post(f"/bookings/{a['id']}/cancel", headers=w.h(w.visitors[0])).json()["refund_amount"] == 200
    b = w.book(w.visitors[0], near, 2).json()
    w.pay(b["id"], w.visitors[0])
    out = w.client.post(f"/bookings/{b['id']}/cancel", headers=w.h(w.visitors[0])).json()
    assert (out["status"], out["refund_amount"]) == ("CANCELLED", 0)
    # the desk always refunds in full, and a booking that is cancelled while waiting for payment refunds nothing (nothing was paid)
    c = w.book(w.visitors[1], near, 1).json()
    w.pay(c["id"], w.visitors[1])
    assert w.client.post(f"/bookings/{c['id']}/cancel", headers=w.h(w.desk)).json()["refund_amount"] == 100
    d = w.book(w.visitors[2], near, 1).json()
    assert w.client.post(f"/bookings/{d['id']}/cancel", headers=w.h(w.desk)).json()["refund_amount"] == 0


def test_cannot_touch_somebody_elses_booking(world):
    w = world
    b = w.book(w.visitors[0], w.make_tour()).json()
    assert w.pay(b["id"], w.visitors[1]).status_code == 403
    assert w.client.post(f"/bookings/{b['id']}/cancel", headers=w.h(w.visitors[1])).status_code == 403


def test_guesthouse_booking_price_and_rooms(world):
    w = world
    arrival = w.clock.now() + timedelta(days=5)
    body = {"listing_type": "GUESTHOUSE", "listing_id": w.house, "room_type_id": "double", "units": 1,
            "arrival": arrival.isoformat(), "departure": (arrival + timedelta(days=2)).isoformat()}
    r = w.client.post("/bookings", data=body, headers=w.h(w.visitors[0], **{"Idempotency-Key": "gh-key-0001"}))
    assert (r.status_code, r.json()["total_amount"], r.json()["guests"]) == (201, 400, 2)
    r = w.client.post("/bookings", data={**body, "units": 2}, headers=w.h(w.visitors[1], **{"Idempotency-Key": "gh-key-0002"}))
    assert (r.status_code, r.json()["error"]["code"]) == (409, "CAPACITY_EXCEEDED")  # only one of the two rooms is left
    later = arrival + timedelta(days=3)
    r = w.client.post("/bookings", data={**body, "arrival": later.isoformat(), "departure": (later + timedelta(days=1)).isoformat(), "units": 2},
                      headers=w.h(w.visitors[1], **{"Idempotency-Key": "gh-key-0003"}))
    assert r.status_code == 201  # a different date range has rooms
    assert w.client.post("/bookings", data={**body, "guests": 3}, headers=w.h(w.visitors[2], **{"Idempotency-Key": "gh-key-0004"})).status_code == 422


def test_guesthouse_arrival_is_reported_by_the_desk(world):
    w = world
    arrival = w.clock.now() + timedelta(days=2)
    body = {"listing_type": "GUESTHOUSE", "listing_id": w.house, "room_type_id": "double", "units": 1,
            "arrival": arrival.isoformat(), "departure": (arrival + timedelta(days=1)).isoformat()}
    b = w.client.post("/bookings", data=body, headers=w.h(w.visitors[0], **{"Idempotency-Key": "gh-key-0009"})).json()
    w.pay(b["id"], w.visitors[0])
    assert w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.desk)).status_code == 409  # not arrived yet
    w.clock.advance(days=2, hours=1)
    assert w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.visitors[0])).status_code == 403
    assert w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.desk)).json()["status"] == "ATTENDED"


def test_my_bookings_filters_and_sorts(world):
    w = world
    v = w.visitors[0]
    t1, t2 = w.make_tour(days=3, price=50), w.make_tour(days=6, price=300)
    w.book(v, t1, 1)
    w.clock.advance(minutes=1)  # distinct created_at so the sort is meaningful
    b2 = w.book(v, t2, 1).json()
    w.pay(b2["id"], v)
    arrival = w.clock.now() + timedelta(days=4)
    w.client.post("/bookings", data={"listing_type": "GUESTHOUSE", "listing_id": w.house, "room_type_id": "double", "units": 1,
                                     "arrival": arrival.isoformat(), "departure": (arrival + timedelta(days=1)).isoformat()},
                  headers=w.h(v, **{"Idempotency-Key": "gh-key-0010"}))
    get = lambda q: w.client.get(f"/bookings?{q}", headers=w.h(v)).json()["items"]  # noqa: E731
    assert len(get("")) == 3
    assert len(get("listing_type=TOUR")) == 2
    assert len(get("listing_type=GUESTHOUSE")) == 1
    assert [b["id"] for b in get("status=PAID")] == [b2["id"]]
    assert len(get("min_price=100")) == 2 and len(get("max_price=100")) == 1
    assert len(get("name=olive")) == 1
    assert [b["listing_id"] for b in get("sort=oldest&listing_type=TOUR")] == [t1, t2]
    assert [b["listing_id"] for b in get("sort=newest&listing_type=TOUR")] == [t2, t1]
    start = (w.clock.now() + timedelta(days=5)).isoformat().replace("+", "%2B")
    assert [b["listing_id"] for b in get(f"starts_from={start}")] == [t2]
    # other people's bookings are invisible; the desk sees all and can filter by visitor
    assert w.client.get("/bookings", headers=w.h(w.visitors[1])).json()["items"] == []
    assert len(w.client.get(f"/bookings?account_id={v}", headers=w.h(w.desk)).json()["items"]) == 3
    assert len(w.client.get("/bookings?status=PAID", headers=w.h(w.desk)).json()["items"]) == 1


def test_pagination(world):
    w = world
    for v in w.visitors:
        w.book(v, w.make_tour(), 1)
    p = w.client.get("/tours?limit=4", headers=w.h(w.visitors[0])).json()
    assert (len(p["items"]), p["next_offset"]) == (4, 4)
    p = w.client.get("/tours?limit=4&offset=4", headers=w.h(w.visitors[0])).json()
    assert (len(p["items"]), p["next_offset"]) == (2, None)
    assert w.client.get("/tours?limit=0", headers=w.h(w.visitors[0])).status_code == 422
