"""Bookings in Firestore."""

from __future__ import annotations

from contextlib import suppress
from typing import cast
from pydantic import TypeAdapter

from ...tracing import traced
from ...errors import InvalidTransition, NotFound
from ...models.entities import Booking
from ...models.enums import BookingStatus
from .. import abstract
from ..paging import slice_page
from .documents import FirestoreCollection


@traced
class FirestoreBookingRepository(FirestoreCollection[Booking], abstract.BookingRepository):
    name, adapter = "bookings", TypeAdapter(Booking)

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
        bookings = self.find_documents(
            ("visitor.id", "==", visitor_id or None),
            ("listing.id", "==", listing_id or None),
            ("listing.type", "in", listing_types),
            ("status", "in", statuses),
        )
        if name:
            bookings = [b for b in bookings if b.listing.title.contains(name)]
        if min_price is not None:
            bookings = [b for b in bookings if b.total_invoice_ils >= min_price]
        if max_price is not None:
            bookings = [b for b in bookings if b.total_invoice_ils <= max_price]
        if starts_from:
            bookings = [b for b in bookings if b.window_start >= starts_from]
        if starts_to:
            bookings = [b for b in bookings if b.window_start <= starts_to]
        if sort == "name":
            bookings.sort(key=lambda b: (b.listing.title.pick(lang).casefold(), b.id))
        else:
            bookings.sort(key=lambda b: b.created_at, reverse=sort == "newest")
        return slice_page(bookings, limit, offset)

    def active_for_listing(self, listing_id):
        return self.find_documents(
            ("listing.id", "==", listing_id),
            ("status", "in", [BookingStatus.PENDING_PAYMENT, BookingStatus.PAID, BookingStatus.ATTENDED]),
        )

    def exists_for_listing(self, listing_id):
        return bool(self.find_documents(("listing.id", "==", listing_id), limit=1))

    def transition(self, booking_id, expected, changes):
        def move(booking):
            if booking is None:
                raise NotFound("Booking not found")
            if booking.status not in expected:
                raise InvalidTransition(f"Booking is {booking.status}", status=booking.status)
            return Booking.model_validate({**booking.model_dump(), **changes})

        return cast(Booking, self.update_atomically(booking_id, move))

    def expire_due(self, now):
        """Booking by booking: of two requests that find the same one, only one expires it and gives its seat back."""
        expired = []
        for b in self.find_documents(("status", "==", BookingStatus.PENDING_PAYMENT)):
            if b.expires_at and b.expires_at <= now:
                with suppress(InvalidTransition):  # paid, cancelled or expired by another request meanwhile
                    expired.append(
                        self.transition(
                            b.id,
                            [BookingStatus.PENDING_PAYMENT],
                            {"status": BookingStatus.EXPIRED, "cancelled_at": now},
                        )
                    )
        return expired
