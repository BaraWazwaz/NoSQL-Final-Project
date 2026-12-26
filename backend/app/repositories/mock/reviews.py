"""Reviews in memory."""

from __future__ import annotations

from ...tracing import traced
from ...models.entities import Review
from .. import abstract
from .store import InMemoryCollection, page


@traced
class MockReviewRepository(InMemoryCollection[Review], abstract.ReviewRepository):
    def list_page(self, target_type, target_id, sentiment, sort, limit, offset):
        rows = self.all()
        if target_type:
            rows = [r for r in rows if r.target_type == target_type]
        if target_id:
            rows = [r for r in rows if r.target_id == target_id]
        if sentiment:
            rows = [r for r in rows if r.sentiment == sentiment]
        if sort in ("positive", "negative"):
            rows.sort(key=lambda r: (r.sentiment_score, r.rating, r.created_at), reverse=sort == "positive")
        else:
            rows.sort(key=lambda r: r.created_at, reverse=sort == "newest")
        return page(rows, limit, offset)

    def rating_summary(self, target_type, target_id):
        ratings = [r.rating for r in self.rows.values() if r.target_type == target_type and r.target_id == target_id]
        return len(ratings), (round(sum(ratings) / len(ratings), 2) if ratings else None)

    def rating_ranking(self, target_type, limit, offset):
        by_target: dict[str, list[int]] = {}
        for r in self.rows.values():
            if r.target_type == target_type:
                by_target.setdefault(r.target_id, []).append(r.rating)
        rows = [
            abstract.RatingRow(target_id=k, count=len(v), average=round(sum(v) / len(v), 2))
            for k, v in by_target.items()
        ]
        rows.sort(key=lambda r: (-r.average, -r.count, r.target_id))
        return rows[offset : offset + limit]
