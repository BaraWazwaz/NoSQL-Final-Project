from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from ..models.enums import ListingType, MetricKind, ReviewTarget
from ..repositories.abstract import LeadTimeStats, RatingRow, SeriesPoint, TopEntry
from .dependencies import AnalystUser, AppServicesDep

router = APIRouter(prefix="/analytics")


@router.get(
    "/top-listings",
    tags=["Analytics"],
    response_model=list[TopEntry],
    summary="Most viewed / booked / attended listings; kind=REVIEW_POSITIVE or REVIEW_NEGATIVE ranks review sentiment",
)
def top(
    services: AppServicesDep,
    _: AnalystUser,
    listing_type: ListingType,
    kind: MetricKind = MetricKind.VIEW,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100, description="How many of the best")] = 10,
):
    return services.context.repositories.analytics.top(listing_type, kind, start, end, limit)


@router.get("/totals", tags=["Analytics"], summary="Every metric of one listing")
def totals(
    services: AppServicesDep,
    _: AnalystUser,
    listing_type: ListingType,
    listing_id: str,
    start: datetime | None = None,
    end: datetime | None = None,
):
    return services.context.repositories.analytics.totals(listing_type, listing_id, start, end)


@router.get(
    "/timeseries",
    tags=["Analytics"],
    response_model=list[SeriesPoint],
    summary="One metric of one listing per day or month",
)
def timeseries(
    services: AppServicesDep,
    _: AnalystUser,
    listing_type: ListingType,
    listing_id: str,
    kind: MetricKind = MetricKind.VIEW,
    bucket: Literal["day", "month"] = "month",
    start: datetime | None = None,
    end: datetime | None = None,
):
    return services.context.repositories.analytics.timeseries(listing_type, listing_id, kind, bucket, start, end)


@router.get(
    "/distribution",
    tags=["Analytics"],
    summary="Peak seasons and busiest days: totals per month, weekday (0=Monday) or season",
)
def distribution(
    services: AppServicesDep,
    _: AnalystUser,
    by: Literal["month", "weekday", "season"] = "month",
    kind: MetricKind = MetricKind.BOOKING,
    listing_type: ListingType | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
):
    return services.analytics.distribution(kind, by, listing_type, start, end)


@router.get(
    "/top-rated",
    tags=["Analytics"],
    response_model=list[RatingRow],
    summary="Average rating per site, guide, tour or guesthouse, best first",
)
def ratings(services: AppServicesDep, _: AnalystUser, target_type: ReviewTarget = ReviewTarget.SITE):
    return services.context.repositories.reviews.rating_ranking(target_type)


@router.get("/lead-times", tags=["Analytics"], response_model=LeadTimeStats, summary="Hours between booking and visit")
def lead_times(services: AppServicesDep, _: AnalystUser, listing_type: ListingType, listing_id: str | None = None):
    return services.context.repositories.analytics.lead_times(listing_type, listing_id)
