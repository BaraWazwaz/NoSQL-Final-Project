from __future__ import annotations

from ..tracing import traced
from ..errors import Conflict, Forbidden, NotFound
from ..models.common import Page
from ..models.entities import Account, Booking, Review
from ..models.enums import BookableType, BookingStatus, ReviewTarget, Role, Sentiment
from ..models.inputs import ReviewIn
from .analytics import AnalyticsService
from .context import ServiceContext
from .helpers import actor_has_role, get_tour_or_raise, paged
from .references import References

NEUTRAL_BAND = 0.2  # scores between -0.2 and +0.2 are NEUTRAL


def label_of(score: float) -> Sentiment:
    return (
        Sentiment.POSITIVE
        if score > NEUTRAL_BAND
        else Sentiment.NEGATIVE
        if score < -NEUTRAL_BAND
        else Sentiment.NEUTRAL
    )


@traced
class ReviewService:
    def __init__(self, context: ServiceContext, analytics: AnalyticsService, references: References):
        self.context, self.repositories, self.analytics, self.references = (
            context,
            context.repositories,
            analytics,
            references,
        )

    def allowed_targets(self, b: Booking) -> set[tuple[ReviewTarget, str]]:
        """What an attended booking may review: a tour booking the tour, its guide and its sites; a guesthouse booking the guesthouse."""
        if b.listing.type == BookableType.GUESTHOUSE:
            return {(ReviewTarget.GUESTHOUSE, b.listing.id)}
        t = get_tour_or_raise(self.repositories, b.listing.id)
        return {(ReviewTarget.TOUR, t.id), (ReviewTarget.GUIDE, t.guide.id)} | {
            (ReviewTarget.SITE, s.id) for s in t.sites
        }

    def score(self, review: Review) -> None:
        review.sentiment_score = self.repositories.search.sentiment(review.text)
        review.sentiment = label_of(review.sentiment_score)

    def create(self, data: ReviewIn, actor: Account) -> Review:
        b = self.repositories.bookings.get(data.booking_id)
        if b is None or b.visitor.id != actor.id:
            raise Forbidden("Not your booking")
        if b.status != BookingStatus.ATTENDED:
            raise Conflict("You can review only after you attended")
        if (data.target_type, data.target_id) not in self.allowed_targets(b):
            raise Conflict("This booking does not cover that target")
        id = f"rev_{b.id}_{data.target_type}_{data.target_id}"  # one review per booking and target
        if self.repositories.reviews.get(id):
            raise Conflict("You already reviewed this; edit it instead")
        review = Review(
            id=id,
            booking_id=b.id,
            commentor=b.visitor,
            target_type=data.target_type,
            target_id=data.target_id,
            rating=data.rating,
            text=data.text,
            lang=data.lang,
            sentiment=Sentiment.NEUTRAL,
            created_at=self.context.now(),
        )
        self.score(review)
        self.repositories.reviews.insert_or_replace(review)
        self.references.register("reviews", review)
        self.analytics.record(self.analytics.review_events(review, +1, self.context.now()))
        self.drop_page(review)
        return review

    def drop_page(self, review: Review) -> None:
        """A site's page shows its latest reviews: delete the cached page when one of them changes."""
        if review.target_type == ReviewTarget.SITE:
            self.context.forget_cached_site_pages(review.target_id)

    def get(self, id: str) -> Review:
        if (r := self.repositories.reviews.get(id)) is None:
            raise NotFound("Review not found")
        return r

    def update(self, id: str, rating: int | None, text: str | None, actor: Account) -> Review:
        review = self.get(id)
        if review.commentor.id != actor.id:
            raise Forbidden("Not your review")
        old = review.model_copy(deep=True)
        if rating is not None:
            review.rating = rating
        if text is not None:
            review.text = text
            self.score(review)  # deduced again from the new text
        review.edited_at = self.context.now()
        self.repositories.reviews.insert_or_replace(review)
        if old.sentiment != review.sentiment:
            self.analytics.record(
                self.analytics.review_events(old, -1, self.context.now())
                + self.analytics.review_events(review, +1, self.context.now())
            )
        self.drop_page(review)
        return review

    def delete(self, id: str, actor: Account) -> None:
        review = self.get(id)
        if review.commentor.id != actor.id and not actor_has_role(actor, Role.DESK):
            raise Forbidden("Only the author or the desk can delete a review")
        self.repositories.reviews.delete(id)
        self.analytics.record(self.analytics.review_events(review, -1, self.context.now()))
        self.drop_page(review)

    def list_page(self, actor: Account, target_type, target_id, sentiment, sort, limit, offset) -> Page[Review]:
        """Only analysts and admins get the numeric score."""
        page = paged(
            lambda n, o: self.repositories.reviews.list_page(target_type, target_id, sentiment, sort, n, o),
            limit,
            offset,
        )
        if not actor_has_role(actor, Role.ANALYST):
            for r in page.items:
                r.sentiment_score = None
        return page
