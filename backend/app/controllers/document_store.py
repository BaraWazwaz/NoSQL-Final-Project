"""Document store controller: the contract for Firestore (Khalid).

Everything except analytics, caching and vector search lives behind this class.
Documents are plain dicts that contain their own "id". Datetimes are timezone-aware.
Dotted field paths ("city.id") address embedded documents.

Read docs/TEAM_CONTRACTS.md before implementing; `tests/contract/` checks an
implementation against the rules below (run it with DOCUMENT_STORE=<your name>).
"""
from __future__ import annotations

from abc import abstractmethod
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from ..models.enums import BookingStatus
from .base import Controller

Op = Literal["==", "!=", "<", "<=", ">", ">=", "in", "array-contains", "array-contains-any"]


@dataclass(frozen=True)
class Filter:
    """Mirrors Firestore's where() operators one to one."""
    field: str
    op: Op
    value: Any


def counts_toward_capacity(booking: dict, now: datetime) -> bool:
    """A booking holds its seats/rooms while it is PAID or ATTENDED, or PENDING_PAYMENT and not yet expired."""
    status = booking["status"]
    if status in (BookingStatus.PAID, BookingStatus.ATTENDED):
        return True
    return status == BookingStatus.PENDING_PAYMENT and booking["expires_at"] > now


def windows_overlap(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


class DocumentStoreController(Controller):
    name = "document_store"

    # ------------------------------------------------------------ generic CRUD

    @abstractmethod
    def get(self, collection: str, id: str) -> dict | None: ...

    @abstractmethod
    def put(self, collection: str, id: str, doc: dict) -> None:
        """Create or fully replace."""

    @abstractmethod
    def delete(self, collection: str, id: str) -> bool:
        """Return True if something was deleted."""

    @abstractmethod
    def query(
        self,
        collection: str,
        filters: Sequence[Filter] = (),
        order_by: str | None = None,
        descending: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict]:
        """Equality/array filters, optional ordering, then skip `offset` and return at most `limit`.
        Without `order_by` the order must still be stable between calls (Firestore: by document id)
        because pagination relies on it."""

    # ----------------------------------------------- atomic booking operations
    # These three must be atomic (Firestore transaction). They are the reason this
    # class is more than a CRUD wrapper.

    @abstractmethod
    def reserve_booking(self, booking: dict, *, capacity: int, now: datetime) -> tuple[dict, bool]:
        """Insert `booking` into the "bookings" collection, atomically, or refuse.

        Steps, all inside one transaction:
        1. IDEMPOTENCY: if a booking with the same (account_id, idempotency_key) exists:
           same `fingerprint` -> return (existing, True); different -> raise IdempotencyKeyReused.
        2. DUPLICATE: if the same account already has a booking on the same
           (listing_type, listing_id, room_type_id) that counts_toward_capacity and whose
           window overlaps -> raise DuplicateBooking.
        3. CAPACITY: occupied = sum of `units` of bookings on the same
           (listing_type, listing_id, room_type_id) that count_toward_capacity and overlap the
           window. If occupied + booking.units > capacity -> raise CapacityExceeded(available=...).
        4. Insert and return (booking, False).
        """

    @abstractmethod
    def transition_booking(self, booking_id: str, *, expected: Collection[str], changes: dict) -> dict:
        """Compare-and-set: if the booking's status is in `expected`, apply `changes`
        (a partial dict, including the new "status") and return the updated booking;
        raise NotFound if missing, InvalidTransition if the status is not in `expected`."""

    @abstractmethod
    def expire_due_bookings(self, now: datetime) -> list[dict]:
        """Move every PENDING_PAYMENT booking with expires_at <= now to EXPIRED
        (set cancelled_at = now). Return the bookings that changed."""

    @abstractmethod
    def occupied_units(
        self,
        *,
        listing_type: str,
        listing_id: str,
        room_type_id: str | None,
        window_start: datetime,
        window_end: datetime,
        now: datetime,
    ) -> int:
        """Sum of `units` of capacity-holding bookings overlapping the window (read-only)."""
