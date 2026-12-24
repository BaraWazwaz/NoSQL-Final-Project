from __future__ import annotations

import copy
import threading
from collections import defaultdict
from collections.abc import Collection, Sequence
from datetime import datetime

from ...errors import CapacityExceeded, DuplicateBooking, IdempotencyKeyReused, InvalidTransition, NotFound
from ...models.enums import BookingStatus
from ..document_store import DocumentStoreController, Filter, counts_toward_capacity, windows_overlap

_MISSING = object()


def _dig(doc: dict, path: str):
    cur = doc
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


def _matches(doc: dict, f: Filter) -> bool:
    v = _dig(doc, f.field)
    if v is _MISSING:
        return False
    op = f.op
    if op == "==":
        return v == f.value
    if op == "!=":
        return v != f.value
    if op == "<":
        return v < f.value
    if op == "<=":
        return v <= f.value
    if op == ">":
        return v > f.value
    if op == ">=":
        return v >= f.value
    if op == "in":
        return v in f.value
    if op == "array-contains":
        return isinstance(v, list) and f.value in v
    if op == "array-contains-any":
        return isinstance(v, list) and any(x in v for x in f.value)
    raise ValueError(f"unknown operator {op}")


class MemoryDocumentStore(DocumentStoreController):
    def __init__(self) -> None:
        self._data: dict[str, dict[str, dict]] = defaultdict(dict)
        self._lock = threading.RLock()

    def ping(self) -> bool:
        return True

    # ---- generic
    def get(self, collection, id):
        with self._lock:
            doc = self._data[collection].get(id)
            return copy.deepcopy(doc) if doc is not None else None

    def put(self, collection, id, doc):
        with self._lock:
            self._data[collection][id] = copy.deepcopy(doc)

    def delete(self, collection, id):
        with self._lock:
            return self._data[collection].pop(id, None) is not None

    def query(self, collection, filters: Sequence[Filter] = (), order_by=None, descending=False, limit=None, offset=0):
        with self._lock:
            rows = [d for d in self._data[collection].values() if all(_matches(d, f) for f in filters)]
            if order_by:
                rows = [d for d in rows if _dig(d, order_by) is not _MISSING]
                rows.sort(key=lambda d: _dig(d, order_by), reverse=descending)
            else:
                rows.sort(key=lambda d: str(d.get("id", "")))  # stable, like Firestore's document-id order
            rows = rows[offset:]
            if limit is not None:
                rows = rows[:limit]
            return copy.deepcopy(rows)

    # ---- bookings
    def _same_listing(self, b: dict, other: dict) -> bool:
        return (
            other["listing_type"] == b["listing_type"]
            and other["listing_id"] == b["listing_id"]
            and other.get("room_type_id") == b.get("room_type_id")
        )

    def _occupied(self, b: dict, now: datetime) -> int:
        return sum(
            o["units"]
            for o in self._data["bookings"].values()
            if self._same_listing(b, o)
            and counts_toward_capacity(o, now)
            and windows_overlap(b["window_start"], b["window_end"], o["window_start"], o["window_end"])
        )

    def reserve_booking(self, booking, *, capacity, now):
        with self._lock:
            rows = self._data["bookings"].values()
            for o in rows:
                if o["account_id"] == booking["account_id"] and o["idempotency_key"] == booking["idempotency_key"]:
                    if o["fingerprint"] == booking["fingerprint"]:
                        return copy.deepcopy(o), True
                    raise IdempotencyKeyReused("This Idempotency-Key was already used with a different request")
            for o in rows:
                if (
                    o["account_id"] == booking["account_id"]
                    and self._same_listing(booking, o)
                    and counts_toward_capacity(o, now)
                    and windows_overlap(booking["window_start"], booking["window_end"], o["window_start"], o["window_end"])
                ):
                    raise DuplicateBooking("You already have an active booking for this listing", booking_id=o["id"])
            occupied = self._occupied(booking, now)
            if occupied + booking["units"] > capacity:
                raise CapacityExceeded(
                    f"Only {max(capacity - occupied, 0)} left", available=max(capacity - occupied, 0)
                )
            self._data["bookings"][booking["id"]] = copy.deepcopy(booking)
            return copy.deepcopy(booking), False

    def transition_booking(self, booking_id, *, expected: Collection[str], changes: dict):
        with self._lock:
            doc = self._data["bookings"].get(booking_id)
            if doc is None:
                raise NotFound("Booking not found")
            if doc["status"] not in expected:
                raise InvalidTransition(f"Booking is {doc['status']}", status=doc["status"])
            doc.update(copy.deepcopy(changes))
            return copy.deepcopy(doc)

    def expire_due_bookings(self, now):
        with self._lock:
            changed = []
            for doc in self._data["bookings"].values():
                if doc["status"] == BookingStatus.PENDING_PAYMENT and doc["expires_at"] <= now:
                    doc.update(status=BookingStatus.EXPIRED.value, cancelled_at=now)
                    changed.append(copy.deepcopy(doc))
            return changed

    def occupied_units(self, *, listing_type, listing_id, room_type_id, window_start, window_end, now):
        with self._lock:
            probe = dict(listing_type=listing_type, listing_id=listing_id, room_type_id=room_type_id,
                         window_start=window_start, window_end=window_end)
            return self._occupied(probe, now)
