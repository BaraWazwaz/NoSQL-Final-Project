"""Bookings in Firestore."""

from __future__ import annotations

from contextlib import suppress
from typing import cast
from pydantic import TypeAdapter

from ...errors import InvalidTransition, NotFound
from ...models.entities import Booking
from ...models.enums import BookingStatus
from .. import abstract
from .documents import FirestoreCollection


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
        def matches_conditions_firestore_cannot_check(booking: Booking) -> bool:
            """Part of the title, a price range and a range of start times."""
            title_matches = not name or booking.listing.title.contains(name)
            price_in_range = (min_price is None or booking.total_invoice_ils >= min_price) and (
                max_price is None or booking.total_invoice_ils <= max_price
            )
            starts_in_range = (not starts_from or booking.window_start >= starts_from) and (
                not starts_to or booking.window_start <= starts_to
            )
            return title_matches and price_in_range and starts_in_range

        needs_python_check = bool(name or starts_from or starts_to or min_price is not None or max_price is not None)
        if sort == "name":
            sort_by = lambda booking: (booking.listing.title.pick(lang).casefold(), booking.id)  # noqa: E731
        else:
            sort_by = "created_at"
        return self.find_documents(
            ("visitor.id", "==", visitor_id or None),
            ("listing.id", "==", listing_id or None),
            ("listing.type", "in", listing_types),
            ("status", "in", statuses),
            limit=limit,
            offset=offset,
            sort=sort_by,
            descending=sort == "newest",
            filter_in_python=matches_conditions_firestore_cannot_check if needs_python_check else None,
        )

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
