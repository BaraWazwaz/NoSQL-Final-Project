"""Bookings in memory."""

from __future__ import annotations

from ...tracing import traced
from ...errors import InvalidTransition, NotFound
from ...models.entities import Booking
from ...models.enums import BookingStatus
from .. import abstract
from .store import InMemoryCollection, lock, page


@traced
class MockBookingRepository(InMemoryCollection[Booking], abstract.BookingRepository):
    def list_page(
        self,
        *,
        visitor_id,
        listing_id,
        listing_types,
        statuses,
        name,
        min_price,
        max_price,
        starts_from,
        starts_to,
        sort,
        lang,
        limit,
        offset,
    ):
        rows = self.all()
        if visitor_id:
            rows = [b for b in rows if b.visitor.id == visitor_id]
        if listing_id:
            rows = [b for b in rows if b.listing.id == listing_id]
        if listing_types is not None:
            rows = [b for b in rows if b.listing.type in listing_types]
        if statuses is not None:
            rows = [b for b in rows if b.status in statuses]
        if name:
            rows = [b for b in rows if b.listing.title.contains(name)]
        if min_price is not None:
            rows = [b for b in rows if b.total_invoice_ils >= min_price]
        if max_price is not None:
            rows = [b for b in rows if b.total_invoice_ils <= max_price]
        if starts_from:
            rows = [b for b in rows if b.window_start >= starts_from]
        if starts_to:
            rows = [b for b in rows if b.window_start <= starts_to]
        if sort == "name":
            rows.sort(key=lambda b: (b.listing.title.pick(lang).casefold(), b.id))
        else:
            rows.sort(key=lambda b: b.created_at, reverse=sort == "newest")
        return page(rows, limit, offset)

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
