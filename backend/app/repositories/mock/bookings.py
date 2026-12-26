"""Bookings in memory."""

from __future__ import annotations

from ...errors import InvalidTransition, NotFound
from ...models.entities import Booking
from ...models.enums import BookingStatus
from .. import abstract
from .store import InMemoryCollection, lock, page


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
        def matches(booking) -> bool:
            return (
                (not visitor_id or booking.visitor.id == visitor_id)
                and (not listing_id or booking.listing.id == listing_id)
                and (listing_types is None or booking.listing.type in listing_types)
                and (statuses is None or booking.status in statuses)
                and (not name or booking.listing.title.contains(name))
                and (min_price is None or booking.total_invoice_ils >= min_price)
                and (max_price is None or booking.total_invoice_ils <= max_price)
                and (not starts_from or booking.window_start >= starts_from)
                and (not starts_to or booking.window_start <= starts_to)
            )

        rows = [booking for booking in self.all() if matches(booking)]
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
