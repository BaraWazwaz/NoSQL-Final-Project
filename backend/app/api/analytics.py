from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter

from ..models.enums import ListingType, MetricKind, ReviewTarget
from ..repositories.abstract import LeadTimeStats, RatingRow, SeriesPoint, TopEntry
from .deps import AnalyticUser, C, Paging

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/top", response_model=list[TopEntry],
            summary="Most viewed / booked / attended listings; kind=REVIEW_POSITIVE or REVIEW_NEGATIVE ranks review sentiment")
def top(c: C, _: AnalyticUser, page: Paging, listing_type: ListingType, kind: MetricKind = MetricKind.VIEW,
        start: datetime | None = None, end: datetime | None = None):
    return c.ctx.r.analytics.top(listing_type, kind, start, end, page.limit, page.offset)


@router.get("/totals", summary="Every metric of one listing")
def totals(c: C, _: AnalyticUser, listing_type: ListingType, listing_id: str, start: datetime | None = None, end: datetime | None = None):
    return c.ctx.r.analytics.totals(listing_type, listing_id, start, end)


@router.get("/timeseries", response_model=list[SeriesPoint], summary="One metric of one listing per day or month")
def timeseries(c: C, _: AnalyticUser, listing_type: ListingType, listing_id: str, kind: MetricKind = MetricKind.VIEW,
               bucket: Literal["day", "month"] = "month", start: datetime | None = None, end: datetime | None = None):
    return c.ctx.r.analytics.timeseries(listing_type, listing_id, kind, bucket, start, end)


@router.get("/distribution", summary="Peak seasons and busiest days: totals per month, weekday (0=Monday) or season")
def distribution(c: C, _: AnalyticUser, by: Literal["month", "weekday", "season"] = "month", kind: MetricKind = MetricKind.BOOKING,
                 listing_type: ListingType | None = None, start: datetime | None = None, end: datetime | None = None):
    return c.analytics.distribution(kind, by, listing_type, start, end)


@router.get("/ratings", response_model=list[RatingRow], summary="Average rating per site, guide, tour or guesthouse, best first")
def ratings(c: C, _: AnalyticUser, page: Paging, target_type: ReviewTarget = ReviewTarget.SITE):
    return c.ctx.r.reviews.rating_ranking(target_type, page.limit, page.offset)


@router.get("/lead-times", response_model=LeadTimeStats, summary="Hours between booking and visit")
def lead_times(c: C, _: AnalyticUser, listing_type: ListingType, listing_id: str | None = None):
    return c.ctx.r.analytics.lead_times(listing_type, listing_id)
