"""Bookings of tours and rooms."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Collection
from datetime import datetime
from typing import Literal

from ...models.common import Lang
from ...models.entities import Booking
from ...models.enums import BookingStatus


class BookingRepository(ABC):
    """Firestore: `bookings`."""

    @abstractmethod
    def get(self, id: str) -> Booking | None: ...

    @abstractmethod
    def insert_or_replace(self, booking: Booking, /) -> None:
        """Insert or replace."""

    @abstractmethod
    def list_page(
        self,
        *,
        visitor_id: str | None,
        listing_id: str | None,
        listing_types: Collection[str] | None,
        statuses: Collection[BookingStatus] | None,
        name: str | None,
        min_price: int | None,
        max_price: int | None,
        starts_from: datetime | None,
        starts_to: datetime | None,
        sort: Literal["newest", "oldest", "name"],
        lang: Lang,
        limit: int,
        offset: int,
    ) -> list[Booking]:
        """Filters are ANDed. `name` matches listing.title; the prices bound total_invoice_ils; `starts_*` bound window_start;
        "newest" is by created_at; "name" sorts listing.title in `lang`."""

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
