"""Reviews of tours, sites, guides and guesthouses."""

from __future__ import annotations

from abc import abstractmethod
from datetime import datetime
from pydantic import BaseModel

from ...models.entities import Review
from ...models.enums import ReviewTarget, Sentiment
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
    def list_reviews(
        self,
        target_id: str | None,
        target_type: ReviewTarget | None = None,
        sentiment: Sentiment | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
    ) -> list[Review]:
        """Newest first (by created_at). With `target_id`, only the reviews of that tour, site, guide or guesthouse; with
        `target_type`, those of that kind of target; with `sentiment`, those with that label (the callers pass at most one of the three).
        `from_date` and `to_date` keep the reviews written between them (both ends included)."""

    @abstractmethod
    def rating_summary(self, target_type: ReviewTarget, target_id: str) -> tuple[int, float | None]:
        """(number of reviews, average rating or None)."""

    @abstractmethod
    def rating_ranking(self, target_type: ReviewTarget) -> list[RatingRow]:
        """Average rating per target of one type, best first (ties: more reviews first, then id)."""


# ================================================================= other databases
