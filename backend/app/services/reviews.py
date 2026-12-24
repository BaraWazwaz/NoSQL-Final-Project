from __future__ import annotations

from ..controllers.document_store import Filter
from ..errors import Conflict, Forbidden, Invalid
from ..models.common import Page, paginate
from ..models.entities import Account, Booking, Review, ReviewIn, ReviewPatch, Tour
from ..models.enums import BookableType, BookingStatus, ReviewTarget, Role, SearchKind
from . import indexing
from .analytics import AnalyticsService
from .base import Ctx, Repo, has_role


class ReviewService:
    def __init__(self, ctx: Ctx, analytics: AnalyticsService):
        self.ctx, self.analytics = ctx, analytics
        self.reviews = Repo(ctx, "reviews", Review)
        self.bookings = Repo(ctx, "bookings", Booking)
        self.tours = Repo(ctx, "tours", Tour)
        self.accounts = Repo(ctx, "accounts", Account)

    def allowed_targets(self, booking: Booking) -> set[tuple[str, str]]:
        """What an attended booking may review."""
        if booking.listing_type == BookableType.GUESTHOUSE:
            return {(ReviewTarget.GUESTHOUSE.value, booking.listing_id)}
        tour = self.tours.get(booking.listing_id)
        return ({(ReviewTarget.TOUR.value, tour.id), (ReviewTarget.GUIDE.value, tour.guide_id)}
                | {(ReviewTarget.SITE.value, s) for s in tour.site_ids})

    def create(self, data: ReviewIn, actor: Account) -> Review:
        booking = self.bookings.get(data.booking_id)
        if booking.account_id != actor.id:
            raise Forbidden("Not your booking")
        if booking.status != BookingStatus.ATTENDED:
            raise Conflict("You can review only after you attended")
        if (data.target_type, data.target_id) not in self.allowed_targets(booking):
            raise Invalid("This booking does not cover that target")
        id = f"rev_{booking.id}_{data.target_type}_{data.target_id}"  # one review per booking and target
        if self.reviews.find(id):
            raise Conflict("You already reviewed this target for this booking; edit it instead")
        review = Review(
            id=id, booking_id=booking.id, account_id=actor.id, reviewer_name=actor.name,
            target_type=data.target_type, target_id=data.target_id, rating=data.rating, text=data.text, lang=data.lang,
            sentiment=self.ctx.sentiment(data.text), created_at=self.ctx.now(),
        )
        self.reviews.save(review)
        self.analytics.record_review(review, +1)
        self._after_write(review)
        return review

    def update(self, id: str, patch: ReviewPatch, actor: Account) -> Review:
        review = self.reviews.get(id)
        if review.account_id != actor.id:
            raise Forbidden("Not your review")
        old = review.model_copy(deep=True)
        changes = patch.model_dump(exclude_unset=True)
        if "rating" in changes:
            review.rating = changes["rating"]
        if "text" in changes:
            review.text = changes["text"]
            review.sentiment = self.ctx.sentiment(review.text)  # deduced again from the new text
        review.edited_at = self.ctx.now()
        self.reviews.save(review)
        if old.sentiment != review.sentiment:
            self.analytics.record_review(old, -1)
            self.analytics.record_review(review, +1)
        self._after_write(review)
        return review

    def delete(self, id: str, actor: Account) -> None:
        review = self.reviews.get(id)
        if review.account_id != actor.id and not has_role(actor, Role.DESK):
            raise Forbidden("Only the author or the desk can delete a review")
        self.reviews.delete(id)
        self.ctx.unindex(SearchKind.REVIEW, id)
        self.analytics.record_review(review, -1)
        self.ctx.invalidate()

    def for_target(self, target_type: ReviewTarget, target_id: str, limit: int, offset: int = 0) -> Page[Review]:
        rows = self.reviews.query(Filter("target_type", "==", target_type.value), Filter("target_id", "==", target_id))
        rows.sort(key=lambda r: (r.rating, r.created_at), reverse=True)
        return paginate(rows, limit, offset)

    def summary(self, target_type: ReviewTarget | str, target_id: str) -> dict:
        rows = self.reviews.query(Filter("target_type", "==", str(target_type)), Filter("target_id", "==", target_id))
        n = len(rows)
        return {"count": n, "average": round(sum(r.rating for r in rows) / n, 2) if n else None}

    def averages(self, target_type: ReviewTarget, limit: int, offset: int) -> Page[dict]:
        """Average rating per target of one type (e.g. every site, every guide)."""
        groups: dict[str, list[int]] = {}
        for r in self.reviews.query(Filter("target_type", "==", target_type.value)):
            groups.setdefault(r.target_id, []).append(r.rating)
        out = [{"target_id": k, "count": len(v), "average": round(sum(v) / len(v), 2)} for k, v in groups.items()]
        out.sort(key=lambda x: (-x["average"], -x["count"], x["target_id"]))
        return paginate(out, limit, offset)

    def _after_write(self, review: Review) -> None:
        self.ctx.index([indexing.review_doc(review)])
        self.ctx.invalidate()
