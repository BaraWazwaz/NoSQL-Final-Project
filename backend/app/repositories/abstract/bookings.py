"""Bookings of tours and rooms."""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Collection
from datetime import datetime

from ...models.entities import Booking
from ...models.enums import BookingStatus
from .base import Editable


class BookingRepository(Editable):
    """Firestore: `bookings`."""

    @abstractmethod
    def get(self, id: str) -> Booking | None: ...

    @abstractmethod
    def insert_or_replace(self, booking: Booking, /) -> None:
        """Insert or replace."""

    @abstractmethod
    def list_bookings(
        self,
        visitor_id: str | None,
        listing_id: str | None,
        status: BookingStatus | None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
    ) -> list[Booking]:
        """Soonest first (by window_start). The callers pass at most one of the three filters; `from_date` and `to_date`
        keep the bookings whose window_start lies between them (both ends included)."""

    @abstractmethod
    def active_for_listing(self, listing_id: str) -> list[Booking]:
        """PENDING_PAYMENT, PAID and ATTENDED bookings of one tour or guesthouse (not paginated)."""

    @abstractmethod
    def exists_for_listing(self, listing_id: str) -> bool: ...

    @abstractmethod
    def transition(self, booking_id: str, expected: Collection[BookingStatus], changes: dict) -> Booking:
        """ATOMIC compare-and-set: if the status is in `expected` apply `changes` (a partial dict including the new "status")
        and return the booking; NotFound if missing, InvalidTransition if the status is not expected."""

    @abstractmethod
    def expire_due(self, now: datetime) -> list[Booking]:
        """ATOMIC: PENDING_PAYMENT with expires_at <= now become EXPIRED (cancelled_at = now). Return those that changed."""
