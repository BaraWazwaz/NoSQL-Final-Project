from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.controllers.document_store import Filter
from app.errors import CapacityExceeded, DuplicateBooking, IdempotencyKeyReused, InvalidTransition, NotFound

NOW = datetime(2026, 6, 1, 9, 0, tzinfo=timezone.utc)
START = NOW + timedelta(days=10)


def booking(uid, n, account="a1", units=1, status="PENDING_PAYMENT", expires=None, start=START, listing="tour-" , room=None, key=None, fp="fp"):
    return {
        "id": f"bk-{uid}-{n}", "account_id": f"{account}-{uid}", "listing_type": "TOUR", "listing_id": f"{listing}{uid}",
        "room_type_id": room, "units": units, "guests": units, "window_start": start, "window_end": start + timedelta(hours=4),
        "status": status, "expires_at": expires if expires is not None else NOW + timedelta(minutes=20),
        "idempotency_key": key or f"key-{uid}-{n}", "fingerprint": fp, "total_amount": 10 * units,
    }


# ------------------------------------------------------------------- generic
def test_put_get_replace_delete(store, uid):
    store.put("things", f"t-{uid}", {"id": f"t-{uid}", "n": 1, "when": NOW, "nested": {"x": [1, 2]}})
    doc = store.get("things", f"t-{uid}")
    assert doc["n"] == 1 and doc["when"] == NOW and doc["nested"]["x"] == [1, 2]
    store.put("things", f"t-{uid}", {"id": f"t-{uid}", "n": 2})
    assert store.get("things", f"t-{uid}") == {"id": f"t-{uid}", "n": 2}
    assert store.delete("things", f"t-{uid}") is True and store.delete("things", f"t-{uid}") is False
    assert store.get("things", f"t-{uid}") is None


def test_query_operators(store, uid):
    col = f"items_{uid}"
    docs = [
        {"id": "a", "n": 1, "tags": ["x", "y"], "city": {"id": "c1"}, "kind": "A"},
        {"id": "b", "n": 2, "tags": ["y"], "city": {"id": "c2"}, "kind": "B"},
        {"id": "c", "n": 3, "tags": ["z"], "city": {"id": "c1"}, "kind": "A"},
    ]
    for d in docs:
        store.put(col, d["id"], d)
    ids = lambda *f, **kw: sorted(d["id"] for d in store.query(col, f, **kw))  # noqa: E731
    assert ids() == ["a", "b", "c"]
    assert ids(Filter("kind", "==", "A")) == ["a", "c"]
    assert ids(Filter("kind", "!=", "A")) == ["b"]
    assert ids(Filter("n", ">", 1)) == ["b", "c"] and ids(Filter("n", "<=", 2)) == ["a", "b"]
    assert ids(Filter("kind", "in", ["B", "C"])) == ["b"]
    assert ids(Filter("tags", "array-contains", "y")) == ["a", "b"]
    assert ids(Filter("tags", "array-contains-any", ["x", "z"])) == ["a", "c"]
    assert ids(Filter("city.id", "==", "c1")) == ["a", "c"]  # dotted path into an embedded document
    assert ids(Filter("kind", "==", "A"), Filter("n", ">", 1)) == ["c"]
    assert [d["id"] for d in store.query(col, order_by="n", descending=True, limit=2)] == ["c", "b"]
    # pagination: stable order, offset skips, limit caps
    pages = [[d["id"] for d in store.query(col, limit=2, offset=o)] for o in (0, 2, 4)]
    assert pages == [["a", "b"], ["c"], []]
    for d in docs:
        store.delete(col, d["id"])


# ------------------------------------------------------------------ bookings
def test_reserve_inserts_and_enforces_capacity(store, uid):
    saved, replay = store.reserve_booking(booking(uid, 1, "a", units=3), capacity=5, now=NOW)
    assert replay is False and saved["status"] == "PENDING_PAYMENT"
    with pytest.raises(CapacityExceeded) as e:
        store.reserve_booking(booking(uid, 2, "b", units=3), capacity=5, now=NOW)
    assert e.value.details["available"] == 2
    store.reserve_booking(booking(uid, 3, "b", units=2), capacity=5, now=NOW)
    assert store.occupied_units(listing_type="TOUR", listing_id=f"tour-{uid}", room_type_id=None,
                                window_start=START, window_end=START + timedelta(hours=4), now=NOW) == 5


def test_reserve_is_idempotent(store, uid):
    first, _ = store.reserve_booking(booking(uid, 1, units=2, key=f"k-{uid}"), capacity=5, now=NOW)
    again, replay = store.reserve_booking(booking(uid, 2, units=2, key=f"k-{uid}"), capacity=5, now=NOW)
    assert replay is True and again["id"] == first["id"]
    with pytest.raises(IdempotencyKeyReused):
        store.reserve_booking(booking(uid, 3, units=3, key=f"k-{uid}", fp="different"), capacity=5, now=NOW)


def test_reserve_blocks_duplicates_from_same_account(store, uid):
    store.reserve_booking(booking(uid, 1, "a"), capacity=5, now=NOW)
    with pytest.raises(DuplicateBooking):
        store.reserve_booking(booking(uid, 2, "a"), capacity=5, now=NOW)
    store.reserve_booking(booking(uid, 3, "b"), capacity=5, now=NOW)  # another account is fine


def test_overlap_and_room_types_are_separate(store, uid):
    store.reserve_booking(booking(uid, 1, "a", units=2, room="dbl"), capacity=2, now=NOW)
    store.reserve_booking(booking(uid, 2, "b", units=2, room="suite"), capacity=2, now=NOW)  # other room type
    store.reserve_booking(booking(uid, 3, "c", units=2, room="dbl", start=START + timedelta(hours=4)), capacity=2, now=NOW)  # touching, not overlapping
    with pytest.raises(CapacityExceeded):
        store.reserve_booking(booking(uid, 4, "d", units=1, room="dbl", start=START + timedelta(hours=1)), capacity=2, now=NOW)


def test_expired_pending_does_not_hold_seats_but_paid_does(store, uid):
    store.reserve_booking(booking(uid, 1, "a", units=3, expires=NOW + timedelta(minutes=5)), capacity=5, now=NOW)
    store.reserve_booking(booking(uid, 2, "b", units=2, status="PAID", expires=None), capacity=5, now=NOW)
    later = NOW + timedelta(minutes=6)
    store.reserve_booking(booking(uid, 3, "c", units=3), capacity=5, now=later)  # a's seats are free again
    with pytest.raises(CapacityExceeded):
        store.reserve_booking(booking(uid, 4, "d", units=1), capacity=5, now=later)


def test_cancelled_and_expired_release_seats(store, uid):
    store.reserve_booking(booking(uid, 1, "a", units=5), capacity=5, now=NOW)
    store.transition_booking(f"bk-{uid}-1", expected=["PENDING_PAYMENT"], changes={"status": "CANCELLED"})
    store.reserve_booking(booking(uid, 2, "b", units=5), capacity=5, now=NOW)


def test_transition_is_compare_and_set(store, uid):
    store.reserve_booking(booking(uid, 1), capacity=5, now=NOW)
    paid = store.transition_booking(f"bk-{uid}-1", expected=["PENDING_PAYMENT"], changes={"status": "PAID", "expires_at": None})
    assert paid["status"] == "PAID" and paid["expires_at"] is None and paid["units"] == 1
    with pytest.raises(InvalidTransition):
        store.transition_booking(f"bk-{uid}-1", expected=["PENDING_PAYMENT"], changes={"status": "PAID"})
    with pytest.raises(NotFound):
        store.transition_booking("nope-" + uid, expected=["PAID"], changes={})


def test_expire_due_bookings(store, uid):
    store.reserve_booking(booking(uid, 1, "a", expires=NOW + timedelta(minutes=5)), capacity=9, now=NOW)
    store.reserve_booking(booking(uid, 2, "b", expires=NOW + timedelta(minutes=50)), capacity=9, now=NOW)
    store.reserve_booking(booking(uid, 3, "c", status="PAID", expires=None), capacity=9, now=NOW)
    changed = store.expire_due_bookings(NOW + timedelta(minutes=10))
    mine = [b for b in changed if b["id"].startswith(f"bk-{uid}-")]
    assert [b["id"] for b in mine] == [f"bk-{uid}-1"] and mine[0]["status"] == "EXPIRED"
    assert store.get("bookings", f"bk-{uid}-2")["status"] == "PENDING_PAYMENT"
    assert store.get("bookings", f"bk-{uid}-3")["status"] == "PAID"
