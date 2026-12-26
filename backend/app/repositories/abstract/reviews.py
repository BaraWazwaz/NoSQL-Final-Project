"""Reviews of tours, sites, guides and guesthouses."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Literal
from pydantic import BaseModel

from ...models.entities import Review
from ...models.enums import ReviewTarget, Sentiment


class RatingRow(BaseModel):
    target_id: str
    count: int
    average: float


class ReviewRepository(ABC):
    """Firestore: `reviews`."""

    @abstractmethod
    def get(self, id: str) -> Review | None: ...

    @abstractmethod
    def insert_or_replace(self, review: Review, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list_page(
        self,
        target_type: ReviewTarget | None,
        target_id: str | None,
        sentiment: Sentiment | None,
        sort: Literal["newest", "oldest", "positive", "negative"],
        limit: int,
        offset: int,
    ) -> list[Review]:
        """ "newest/oldest" by created_at; "positive" by sentiment_score descending then rating descending, "negative" the reverse."""

    @abstractmethod
    def rating_summary(self, target_type: ReviewTarget, target_id: str) -> tuple[int, float | None]:
        """(number of reviews, average rating or None)."""

    @abstractmethod
    def rating_ranking(self, target_type: ReviewTarget, limit: int, offset: int) -> list[RatingRow]:
        """Average rating per target of one type, best first (ties: more reviews first, then id)."""


# ================================================================= other databases
