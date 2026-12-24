from __future__ import annotations

from datetime import datetime

from ..controllers.analytics import AnalyticsEvent
from ..models.entities import Booking, Review
from ..models.enums import BookableType, ListingType, MetricKind, ReviewTarget, Sentiment
from .base import Ctx


class AnalyticsService:
    """Builds events and hands them to the analytics database. Analytics is a derived copy:
    if a write fails the business operation still succeeds and `rebuild` can restore the data."""

    def __init__(self, ctx: Ctx):
        self.ctx = ctx

    def _safe_record(self, events: list[AnalyticsEvent]) -> None:
        if not events:
            return
        try:
            self.ctx.analytics.record(events)
        except Exception:  # noqa: BLE001 - analytics must never break bookings
            import logging
            logging.getLogger(__name__).exception("analytics write failed; run rebuild_analytics to repair")

    def view(self, listing_type: ListingType, listing_id: str, city_id: str | None = None) -> None:
        self._safe_record([AnalyticsEvent(listing_type=listing_type, listing_id=listing_id, kind=MetricKind.VIEW,
                                          timestamp=self.ctx.now(), city_id=city_id)])

    # ---- events derived from bookings and reviews (also used by rebuild)
    def booking_events(self, booking: Booking, site_ids: list[str], sign: int, at: datetime) -> list[AnalyticsEvent]:
        listings = [(ListingType(booking.listing_type), booking.listing_id)] + [(ListingType.SITE, s) for s in site_ids]
        return [AnalyticsEvent(listing_type=t, listing_id=i, kind=MetricKind.BOOKING, timestamp=at, value=sign)
                for t, i in listings]

    def attendance_events(self, booking: Booking, site_ids: list[str]) -> list[AnalyticsEvent]:
        lead = (booking.window_start - booking.metadata.created_at).total_seconds() / 3600
        listings = [(ListingType(booking.listing_type), booking.listing_id)] + [(ListingType.SITE, s) for s in site_ids]
        return [AnalyticsEvent(listing_type=t, listing_id=i, kind=MetricKind.ATTENDANCE, timestamp=booking.window_start,
                               value=booking.guests, lead_time_hours=round(max(lead, 0), 2)) for t, i in listings]

    def review_events(self, review: Review, sign: int, at: datetime) -> list[AnalyticsEvent]:
        if review.target_type == ReviewTarget.GUIDE or review.sentiment == Sentiment.NEUTRAL:
            return []  # guides are not listings; neutral reviews are neither positive nor negative
        kind = MetricKind.REVIEW_POSITIVE if review.sentiment == Sentiment.POSITIVE else MetricKind.REVIEW_NEGATIVE
        return [AnalyticsEvent(listing_type=ListingType(review.target_type), listing_id=review.target_id,
                               kind=kind, timestamp=at, value=sign)]

    def record_booking(self, booking: Booking, site_ids: list[str], sign: int = 1) -> None:
        self._safe_record(self.booking_events(booking, site_ids, sign, self.ctx.now()))

    def record_attendance(self, booking: Booking, site_ids: list[str]) -> None:
        self._safe_record(self.attendance_events(booking, site_ids))

    def record_review(self, review: Review, sign: int) -> None:
        self._safe_record(self.review_events(review, sign, self.ctx.now()))

    def site_ids_of(self, booking: Booking | dict) -> list[str]:
        b = booking if isinstance(booking, dict) else booking.model_dump()
        if b["listing_type"] != BookableType.TOUR:
            return []
        tour = self.ctx.store.get("tours", b["listing_id"])
        return list(tour["site_ids"]) if tour else []
