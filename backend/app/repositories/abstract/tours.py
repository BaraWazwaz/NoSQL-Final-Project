"""Tours."""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Collection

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
    def list_page(
        self,
        site_id: str | None,
        guide_id: str | None,
        statuses: Collection[TourStatus] | None,
        name: str | None,
        newest_first: bool,
        limit: int,
        offset: int,
    ) -> list[Tour]:
        """Filters are ANDed; `site_id` matches tours whose `sites` contain it. Sorted by starts_at."""

    @abstractmethod
    def add_participant(self, id: str, visitor: VisitorRef) -> None:
        """ATOMIC: append to `participants`. CapacityExceeded when `capacity` people are already in,
        DuplicateBooking when this visitor is already in, NotFound for an unknown tour."""

    @abstractmethod
    def remove_participant(self, id: str, visitor_id: str) -> None:
        """ATOMIC. Quietly do nothing if absent."""
