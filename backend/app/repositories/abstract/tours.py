"""Tours."""

from __future__ import annotations

from abc import abstractmethod
from datetime import datetime

from ...models.entities import Tour, VisitorRef
from ...models.enums import TourStatus
from .base import Referable


class TourRepository(Referable):
    """Firestore: `tours`, participants embedded."""

    @abstractmethod
    def get(self, id: str) -> Tour | None: ...

    @abstractmethod
    def insert_or_replace(self, tour: Tour, /) -> None: ...

    @abstractmethod
    def list_tours(
        self,
        site_id: str | None,
        guide_id: str | None,
        status: TourStatus | None,
        starting_after: datetime | None,
    ) -> list[Tour]:
        """Soonest first (by starts_at). `site_id` matches tours whose `sites` contain it. The callers pass at most one of
        `site_id`, `guide_id` and `status`; `starting_after` only keeps tours that start at or after it."""

    @abstractmethod
    def add_participant(self, id: str, visitor: VisitorRef) -> None:
        """ATOMIC: append to `participants`. CapacityExceeded when `capacity` people are already in,
        DuplicateBooking when this visitor is already in, NotFound for an unknown tour."""

    @abstractmethod
    def remove_participant(self, id: str, visitor_id: str) -> None:
        """ATOMIC. Quietly do nothing if absent."""
