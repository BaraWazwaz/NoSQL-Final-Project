"""Reviews of tours, sites, guides and guesthouses."""

from __future__ import annotations

from abc import abstractmethod
from pydantic import BaseModel

from ...models.entities import Review
from ...models.enums import ReviewTarget
from .base import Editable


class RatingRow(BaseModel):
    target_id: str
    count: int
    average: float


class ReviewRepository(Editable):
    """Firestore: `reviews`."""

    @abstractmethod
    def get(self, id: str) -> Review | None: ...

    @abstractmethod
    def insert_or_replace(self, review: Review, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list_reviews(self, target_id: str | None) -> list[Review]:
        """Newest first (by created_at). With `target_id`, only the reviews of that tour, site, guide or guesthouse."""

    @abstractmethod
    def rating_summary(self, target_type: ReviewTarget, target_id: str) -> tuple[int, float | None]:
        """(number of reviews, average rating or None)."""

    @abstractmethod
    def rating_ranking(self, target_type: ReviewTarget) -> list[RatingRow]:
        """Average rating per target of one type, best first (ties: more reviews first, then id)."""


# ================================================================= other databases
