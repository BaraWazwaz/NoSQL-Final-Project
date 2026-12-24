from __future__ import annotations

import threading
from datetime import timedelta

from app.errors import CapacityExceeded


def codes(r):
    return r.json()["error"]["code"]


def test_create_booking_is_pending_with_20_minute_window(world):
    r = world.book(world.visitors[0], world.tour, units=2)
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["status"] == "PENDING_PAYMENT" and b["total_amount"] == 200 and b["guests"] == 2
    assert b["expires_at"] == (world.clock.now() + timedelta(minutes=20)).isoformat().replace("+00:00", "Z") or b["expires_at"].startswith(
        (world.clock.now() + timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M"))


def test_idempotent_replay_and_key_reuse(world):
    v = world.visitors[0]
    first = world.book(v, world.tour, 2, key="same-key-123")
    again = world.book(v, world.tour, 2, key="same-key-123")
    assert first.status_code == 201 and again.status_code == 200
    assert again.headers["Idempotent-Replayed"] == "true" and again.json()["id"] == first.json()["id"]
    clash = world.book(v, world.tour, 3, key="same-key-123")
    assert clash.status_code == 409 and codes(clash) == "IDEMPOTENCY_KEY_REUSED"
    assert world.client.get("/tours/" + world.tour).json()["seats_left"] == 3  # replay did not take seats twice


def test_idempotency_key_is_required(world):
    r = world.client.post("/bookings", json={"listing_type": "TOUR", "listing_id": world.tour, "units": 1}, headers=world.as_(world.visitors[0]))
    assert r.status_code == 422


def test_duplicate_booking_from_same_account_is_blocked(world):
    v = world.visitors[0]
    assert world.book(v, world.tour, 1, key="key-one-aaa").status_code == 201
    dup = world.book(v, world.tour, 1, key="key-two-bbb")
    assert dup.status_code == 409 and codes(dup) == "DUPLICATE_BOOKING"


def test_capacity_is_enforced(world):
    a, b, c = world.visitors[:3]
    assert world.book(a, world.tour, 3).status_code == 201
    over = world.book(b, world.tour, 3)
    assert over.status_code == 409 and codes(over) == "CAPACITY_EXCEEDED" and over.json()["error"]["details"]["available"] == 2
    assert world.book(b, world.tour, 2).status_code == 201
    assert world.book(c, world.tour, 1).status_code == 409
    assert world.client.get(f"/tours/{world.tour}").json()["seats_left"] == 0


def test_concurrent_requests_never_overbook(world):
    results = []

    def go(v):
        try:
            world.c.bookings.create(
                __import__("app.models.entities", fromlist=["BookingIn"]).BookingIn(listing_type="TOUR", listing_id=world.tour, units=1),
                world.c.accounts.get(v), f"concurrent-{v}")
            results.append("ok")
        except CapacityExceeded:
            results.append("full")

    threads = [threading.Thread(target=go, args=(v,)) for v in world.visitors]  # 8 visitors, 5 seats
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results.count("ok") == 5 and results.count("full") == 3


def test_unpaid_booking_expires_and_frees_seats(world):
    v, w = world.visitors[:2]
    b = world.book(v, world.tour, 5).json()
    assert world.book(w, world.tour, 1).status_code == 409
    world.clock.advance(minutes=21)
    # seats are free again immediately, even before the sweeper runs
    assert world.client.get(f"/tours/{world.tour}").json()["seats_left"] == 5
    pay = world.client.post(f"/bookings/{b['id']}/pay", headers=world.as_(v))
    assert pay.status_code == 409 and codes(pay) == "BOOKING_EXPIRED"
    assert world.client.get(f"/bookings/{b['id']}", headers=world.as_(v)).json()["status"] == "EXPIRED"
    assert world.book(w, world.tour, 5).status_code == 201


def test_pay_then_cancel_refund_policy(world):
    v, w, x = world.visitors[:3]
    # far from the start: full refund
    b = world.book(v, world.tour, 2).json()
    paid = world.client.post(f"/bookings/{b['id']}/pay", headers=world.as_(v)).json()
    assert paid["status"] == "PAID" and paid["expires_at"] is None
    cancelled = world.client.post(f"/bookings/{b['id']}/cancel", headers=world.as_(v)).json()
    assert cancelled["status"] == "CANCELLED" and cancelled["refund_amount"] == 200
    # inside 48h: visitor gets nothing, desk gets everything
    b2 = world.book(w, world.tour, 1).json()
    b3 = world.book(x, world.tour, 1).json()
    for b_, who in ((b2, w), (b3, x)):
        world.client.post(f"/bookings/{b_['id']}/pay", headers=world.as_(who))
    world.clock.advance(days=8, hours=2)  # 47h before the start
    by_visitor = world.client.post(f"/bookings/{b2['id']}/cancel", headers=world.as_(w)).json()
    by_desk = world.client.post(f"/bookings/{b3['id']}/cancel", headers=world.as_(world.desk)).json()
    assert by_visitor["refund_amount"] == 0 and by_desk["refund_amount"] == 100


def test_unbook_then_book_again(world):
    v = world.visitors[0]
    b = world.book(v, world.tour, 2, key="first-key-aa").json()
    assert world.client.post(f"/bookings/{b['id']}/cancel", headers=world.as_(v)).json()["refund_amount"] == 0  # never paid
    assert world.book(v, world.tour, 3, key="second-key-bb").status_code == 201


def test_cancelled_booking_cannot_be_paid_or_cancelled_twice(world):
    v = world.visitors[0]
    b = world.book(v, world.tour).json()
    world.client.post(f"/bookings/{b['id']}/cancel", headers=world.as_(v))
    assert codes(world.client.post(f"/bookings/{b['id']}/pay", headers=world.as_(v))) == "INVALID_TRANSITION"
    assert codes(world.client.post(f"/bookings/{b['id']}/cancel", headers=world.as_(v))) == "INVALID_TRANSITION"


def test_only_visitors_book_and_only_the_owner_pays(world):
    assert world.book(world.desk, world.tour).status_code == 403
    assert world.client.post("/bookings", json={}, headers={"Idempotency-Key": "abcdefgh"}).status_code == 401
    b = world.book(world.visitors[0], world.tour).json()
    assert world.client.post(f"/bookings/{b['id']}/pay", headers=world.as_(world.visitors[1])).status_code == 403
    assert world.client.get(f"/bookings/{b['id']}", headers=world.as_(world.visitors[1])).status_code == 403


def test_attendance_rules_and_analytics(world):
    v = world.visitors[0]
    b = world.book(v, world.tour, 2).json()
    world.client.post(f"/bookings/{b['id']}/pay", headers=world.as_(v))
    url = f"/bookings/{b['id']}/attend"
    assert codes(world.client.post(url, headers=world.as_(world.guide))) == "CONFLICT"  # not started yet
    world.clock.advance(days=10, hours=1)
    assert world.client.post(url, headers=world.as_(world.guide2)).status_code == 403  # someone else's tour
    assert world.client.post(url, headers=world.as_(v)).status_code == 403
    done = world.client.post(url, headers=world.as_(world.guide)).json()
    assert done["status"] == "ATTENDED"
    A = world.as_(world.analytic)
    site_totals = world.client.get(f"/analytics/listings/SITE/{world.site1}/totals", headers=A).json()
    assert site_totals["ATTENDANCE"] == 2 and site_totals["BOOKING"] == 1
    lead = world.client.get("/analytics/lead-times?listing_type=TOUR", headers=A).json()
    assert lead["count"] == 1 and 239 < lead["mean_hours"] < 241  # booked 10 days (240 h) before the visit
    assert world.client.get("/analytics/lead-times?listing_type=TOUR", headers=world.as_(v)).status_code == 403


def test_cancelling_a_tour_refunds_everyone(world):
    a, b = world.visitors[:2]
    ba = world.book(a, world.tour, 2).json()
    world.client.post(f"/bookings/{ba['id']}/pay", headers=world.as_(a))
    world.book(b, world.tour, 1)
    r = world.client.post(f"/tours/{world.tour}/cancel", headers=world.as_(world.desk))
    assert r.json() == {"cancelled_bookings": 2}
    assert world.client.get(f"/bookings/{ba['id']}", headers=world.as_(a)).json()["refund_amount"] == 200
    assert world.book(world.visitors[2], world.tour).status_code == 409


def test_guesthouse_booking_uses_rooms_and_time_overlap(world):
    start = world.clock.now() + timedelta(days=3)

    def stay(who, rooms, offset=0, nights=2, key=None):
        return world.client.post("/bookings", headers={**world.as_(who), "Idempotency-Key": key or f"gh-{who}-{rooms}-{offset}"}, json={
            "listing_type": "GUESTHOUSE", "listing_id": world.house, "room_type_id": "dbl", "units": rooms, "guests": rooms * 2,
            "arrival": (start + timedelta(days=offset)).isoformat(), "departure": (start + timedelta(days=offset + nights)).isoformat()})

    a, b, c = world.visitors[:3]
    first = stay(a, 1)
    assert first.status_code == 201 and first.json()["total_amount"] == 400  # 1 room x 2 nights x 200
    assert stay(b, 2).status_code == 409  # only one room left
    assert stay(b, 1).status_code == 201
    assert stay(c, 1).status_code == 409  # both rooms taken
    assert stay(c, 1, offset=2).status_code == 201  # checks in the day the others leave: no overlap
    assert world.client.post("/bookings", headers={**world.as_(a), "Idempotency-Key": "too-many-guests"}, json={
        "listing_type": "GUESTHOUSE", "listing_id": world.house, "room_type_id": "dbl", "units": 1, "guests": 3,
        "arrival": (start + timedelta(days=9)).isoformat(), "departure": (start + timedelta(days=10)).isoformat()}).status_code == 422
