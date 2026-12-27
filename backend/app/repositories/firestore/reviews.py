"""Reviews in Firestore."""

from __future__ import annotations

from pydantic import TypeAdapter

from ...tracing import traced
from ...models.entities import Review
from .. import abstract
from .documents import CALL, FirestoreCollection


@traced
class FirestoreReviewRepository(FirestoreCollection[Review], abstract.ReviewRepository):
    name, adapter = "reviews", TypeAdapter(Review)

    def list_reviews(self, target_id, target_type=None, sentiment=None, from_date=None, to_date=None):
        return self.find_documents(
            ("target_id", "==", target_id),
            ("target_type", "==", target_type),
            ("sentiment", "==", sentiment),
            ("created_at", ">=", from_date),
            ("created_at", "<=", to_date),
            order_by="created_at",
            descending=True,
        )

    def ratings(self, target_type, target_id=None) -> dict[str, list[int]]:
        """target id -> its ratings. Only these two fields are read."""
        query = self.where(("target_type", "==", target_type), ("target_id", "==", target_id)).select(
            ["target_id", "rating"]
        )
        by_target: dict[str, list[int]] = {}
        for snapshot in query.get(**CALL):
            by_target.setdefault(snapshot.get("target_id"), []).append(snapshot.get("rating"))
        return by_target

    def rating_summary(self, target_type, target_id):
        ratings = self.ratings(target_type, target_id).get(target_id, [])
        return len(ratings), (round(sum(ratings) / len(ratings), 2) if ratings else None)

    def rating_ranking(self, target_type):
        rows = [
            abstract.RatingRow(target_id=k, count=len(v), average=round(sum(v) / len(v), 2))
            for k, v in self.ratings(target_type).items()
        ]
        rows.sort(key=lambda r: (-r.average, -r.count, r.target_id))
        return rows
