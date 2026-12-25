"""Builds analytics events and answers the analytic dashboards."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from ..models.entities import Booking, Review
from ..models.enums import BookableType, ListingType, MetricKind, ReviewTarget, Sentiment
from ..repositories.abstract import AnalyticsEvent
from .base import Ctx

SEASONS = {"winter": (12, 1, 2), "spring": (3, 4, 5), "summer": (6, 7, 8), "autumn": (9, 10, 11)}


class AnalyticsService:
    def __init__(self, ctx: Ctx):
        self.ctx, self.r = ctx, ctx.r

    def view(self, listing_type: ListingType, listing_id: str) -> None:
        self.r.analytics.record([AnalyticsEvent(listing_type=listing_type, listing_id=listing_id, kind=MetricKind.VIEW, timestamp=self.ctx.now())])

    def _listings(self, b: Booking) -> list[tuple[ListingType, str]]:
        """A tour booking counts for the tour and for each of its sites."""
        out = [(ListingType(b.listing_type), b.listing_id)]
        if b.listing_type == BookableType.TOUR and (t := self.r.tours.get(b.listing_id)):
            out += [(ListingType.SITE, s) for s in t.site_ids]
        return out

    def booking_events(self, b: Booking, sign: int, at: datetime) -> list[AnalyticsEvent]:
        return [AnalyticsEvent(listing_type=t, listing_id=i, kind=MetricKind.BOOKING, timestamp=at, value=sign) for t, i in self._listings(b)]

    def attendance_events(self, b: Booking) -> list[AnalyticsEvent]:
        lead = max((b.window_start - b.created_at).total_seconds() / 3600, 0)
        return [AnalyticsEvent(listing_type=t, listing_id=i, kind=MetricKind.ATTENDANCE, timestamp=b.window_start, value=b.guests,
                               lead_time_hours=round(lead, 2)) for t, i in self._listings(b)]

    @staticmethod
    def review_events(review: Review, sign: int, at: datetime) -> list[AnalyticsEvent]:
        if review.target_type == ReviewTarget.GUIDE or review.sentiment == Sentiment.NEUTRAL:
            return []  # guides are not listings; neutral is neither positive nor negative
        kind = MetricKind.REVIEW_POSITIVE if review.sentiment == Sentiment.POSITIVE else MetricKind.REVIEW_NEGATIVE
        return [AnalyticsEvent(listing_type=ListingType(review.target_type), listing_id=review.target_id, kind=kind, timestamp=at, value=sign)]

    def record(self, events: list[AnalyticsEvent]) -> None:
        if events:
            self.r.analytics.record(events)

    def distribution(self, kind: MetricKind, by: Literal["month", "weekday", "season"], listing_type: ListingType | None, start, end) -> dict[str, int]:
        """by = month | weekday | season (winter, spring, summer, autumn: sums of the months)."""
        months = self.r.analytics.distribution(kind, "month" if by == "season" else by, listing_type, start, end)
        if by != "season":
            return months
        return {name: sum(months[str(m)] for m in ms) for name, ms in SEASONS.items()}
