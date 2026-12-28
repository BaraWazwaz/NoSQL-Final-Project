"""Reviews in memory."""

from __future__ import annotations

from ...tracing import traced
from ...models.entities import Review
from .. import abstract
from .store import InMemoryCollection, copies


@traced
class MockReviewRepository(InMemoryCollection[Review], abstract.ReviewRepository):
    def list_reviews(self, target_id, target_type=None, sentiment=None, from_date=None, to_date=None):
        rows = [
            r
            for r in self.all()
            if (not target_id or r.target_id == target_id)
            and (not target_type or r.target_type == target_type)
            and (not sentiment or r.sentiment == sentiment)
            and (not from_date or r.created_at >= from_date)
            and (not to_date or r.created_at <= to_date)
        ]
        return copies(sorted(rows, key=lambda r: r.created_at, reverse=True))

    def rating_summary(self, target_type, target_id):
        ratings = [r.rating for r in self.rows.values() if r.target_type == target_type and r.target_id == target_id]
        return len(ratings), (round(sum(ratings) / len(ratings), 2) if ratings else None)

    def rating_ranking(self, target_type):
        by_target: dict[str, list[int]] = {}
        for r in self.rows.values():
            if r.target_type == target_type:
                by_target.setdefault(r.target_id, []).append(r.rating)
        rows = [
            abstract.RatingRow(target_id=k, count=len(v), average=round(sum(v) / len(v), 2))
            for k, v in by_target.items()
        ]
        rows.sort(key=lambda r: (-r.average, -r.count, r.target_id))
        return rows
