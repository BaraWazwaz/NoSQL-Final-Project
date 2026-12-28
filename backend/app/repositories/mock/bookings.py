"""Bookings in memory."""

from __future__ import annotations

from ...tracing import traced
from ...errors import InvalidTransition, NotFound
from ...models.entities import Booking
from ...models.enums import BookingStatus
from .. import abstract
from .store import InMemoryCollection, copies, lock


@traced
class MockBookingRepository(InMemoryCollection[Booking], abstract.BookingRepository):
    def list_bookings(self, visitor_id, listing_id, status, from_date=None, to_date=None):
        rows = self.all()
        if from_date:
            rows = [b for b in rows if b.window_start >= from_date]
        if to_date:
            rows = [b for b in rows if b.window_start <= to_date]
        if visitor_id:
            rows = [b for b in rows if b.visitor.id == visitor_id]
        if listing_id:
            rows = [b for b in rows if b.listing.id == listing_id]
        if status:
            rows = [b for b in rows if b.status == status]
        return copies(sorted(rows, key=lambda b: b.window_start))

    def active_for_listing(self, listing_id):
        active = (BookingStatus.PENDING_PAYMENT, BookingStatus.PAID, BookingStatus.ATTENDED)
        return [b.model_copy(deep=True) for b in self.all() if b.listing.id == listing_id and b.status in active]

    def exists_for_listing(self, listing_id):
        return any(b.listing.id == listing_id for b in self.rows.values())

    def transition(self, booking_id, expected, changes):
        with lock:
            b = self.rows.get(booking_id)
            if b is None:
                raise NotFound("Booking not found")
            if b.status not in expected:
                raise InvalidTransition(f"Booking is {b.status}", status=b.status)
            self.rows[booking_id] = updated = Booking.model_validate({**b.model_dump(), **changes})
            return updated.model_copy(deep=True)

    def expire_due(self, now):
        with lock:
            due = [
                b
                for b in self.rows.values()
                if b.status == BookingStatus.PENDING_PAYMENT and b.expires_at and b.expires_at <= now
            ]
            for b in due:
                b.status, b.cancelled_at = BookingStatus.EXPIRED, now
            return [b.model_copy(deep=True) for b in due]
