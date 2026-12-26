"""Builds analytics events and answers the analytic dashboards."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from ..tracing import traced
from ..models.entities import Booking, Review
from ..models.enums import BookableType, ListingType, MetricKind, ReviewTarget, Sentiment
from ..repositories.abstract import AnalyticsEvent
from .context import ServiceContext

SEASONS = {"winter": (12, 1, 2), "spring": (3, 4, 5), "summer": (6, 7, 8), "autumn": (9, 10, 11)}


@traced
class AnalyticsService:
    def __init__(self, context: ServiceContext):
        self.context, self.repositories = context, context.repositories

    def view(self, listing_type: ListingType, listing_id: str) -> None:
        self.repositories.analytics.record(
            [
                AnalyticsEvent(
                    listing_type=listing_type, listing_id=listing_id, kind=MetricKind.VIEW, timestamp=self.context.now()
                )
            ]
        )

    def _listings(self, b: Booking) -> list[tuple[ListingType, str]]:
        """A tour booking counts for the tour and for each of its sites."""
        out = [(ListingType(b.listing.type), b.listing.id)]
        if b.listing.type == BookableType.TOUR and (tour := self.repositories.tours.get(b.listing.id)):
            out += [(ListingType.SITE, s.id) for s in tour.sites]
        return out

    def booking_events(self, b: Booking, sign: int, at: datetime) -> list[AnalyticsEvent]:
        return [
            AnalyticsEvent(listing_type=t, listing_id=i, kind=MetricKind.BOOKING, timestamp=at, value=sign)
            for t, i in self._listings(b)
        ]

    def attendance_events(self, b: Booking) -> list[AnalyticsEvent]:
        lead = round(max((b.window_start - b.created_at).total_seconds() / 3600, 0), 2)
        return [
            AnalyticsEvent(
                listing_type=t, listing_id=i, kind=MetricKind.ATTENDANCE, timestamp=b.window_start, lead_time_hours=lead
            )
            for t, i in self._listings(b)
        ]

    @staticmethod
    def review_events(review: Review, sign: int, at: datetime) -> list[AnalyticsEvent]:
        if review.target_type == ReviewTarget.GUIDE or review.sentiment == Sentiment.NEUTRAL:
            return []  # guides are not listings; neutral is neither positive nor negative
        kind = MetricKind.REVIEW_POSITIVE if review.sentiment == Sentiment.POSITIVE else MetricKind.REVIEW_NEGATIVE
        return [
            AnalyticsEvent(
                listing_type=ListingType(review.target_type),
                listing_id=review.target_id,
                kind=kind,
                timestamp=at,
                value=sign,
            )
        ]

    def record(self, events: list[AnalyticsEvent]) -> None:
        if events:
            self.repositories.analytics.record(events)

    def distribution(
        self,
        kind: MetricKind,
        by: Literal["month", "weekday", "season"],
        listing_type: ListingType | None,
        start: datetime | None,
        end: datetime | None,
    ) -> dict[str, int]:
        """`season` sums the months: winter Dec-Feb, spring Mar-May, summer Jun-Aug, autumn Sep-Nov."""
        months = self.repositories.analytics.distribution(
            kind, "month" if by == "season" else by, listing_type, start, end
        )
        if by != "season":
            return months
        return {name: sum(months[str(m)] for m in ms) for name, ms in SEASONS.items()}
