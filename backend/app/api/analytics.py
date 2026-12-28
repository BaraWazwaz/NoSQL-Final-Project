from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from ..models.enums import ListingType, MetricKind, ReviewTarget
from ..models.summaries import TopListing, TopRated
from ..repositories.abstract import LeadTimeStats, SeriesPoint
from .dependencies import AnalystUser, AppServicesDep

router = APIRouter(prefix="/analytics")


@router.get(
    "/top-listings",
    tags=["Analytics"],
    response_model=list[TopListing],
    summary="Listings of one type ranked by one metric (views, bookings, attendance, positive or negative reviews)",
)
def top_listings(
    services: AppServicesDep,
    _: AnalystUser,
    listing_type: ListingType,
    kind: MetricKind = MetricKind.VIEW,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100, description="How many of the best")] = 10,
):
    return services.analytics.top_listings(listing_type, kind, start, end, limit)


@router.get(
    "/listings/{listing_type}/{listing_id}/totals",
    tags=["Analytics"],
    summary="Every metric of one listing, summed over the range",
)
def listing_totals(
    services: AppServicesDep,
    _: AnalystUser,
    listing_type: ListingType,
    listing_id: str,
    start: datetime | None = None,
    end: datetime | None = None,
):
    return services.context.repositories.analytics.totals(listing_type, listing_id, start, end)


@router.get(
    "/listing-types/{listing_type}/totals",
    tags=["Analytics"],
    summary="Every metric of one listing type (all tours, all sites or all guesthouses), summed over the range",
)
def listing_type_totals(
    services: AppServicesDep,
    _: AnalystUser,
    listing_type: ListingType,
    start: datetime | None = None,
    end: datetime | None = None,
):
    return services.analytics.totals_of_type(listing_type, start, end)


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
    "/activity-by-month",
    tags=["Analytics"],
    summary="Busy months: one metric summed per calendar month; keys are the month numbers 1 (January) to 12",
)
def activity_by_month(
    services: AppServicesDep,
    _: AnalystUser,
    kind: MetricKind = MetricKind.BOOKING,
    listing_type: ListingType | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
):
    return services.analytics.distribution(kind, "month", listing_type, start, end)


@router.get(
    "/activity-by-weekday",
    tags=["Analytics"],
    summary="Busy days of the week: one metric summed per weekday; keys are 0 (Monday) to 6 (Sunday)",
)
def activity_by_weekday(
    services: AppServicesDep,
    _: AnalystUser,
    kind: MetricKind = MetricKind.BOOKING,
    listing_type: ListingType | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
):
    return services.analytics.distribution(kind, "weekday", listing_type, start, end)


@router.get(
    "/activity-by-season",
    tags=["Analytics"],
    summary="Peak seasons: one metric summed per season (winter Dec-Feb, spring Mar-May, summer Jun-Aug, autumn Sep-Nov)",
)
def activity_by_season(
    services: AppServicesDep,
    _: AnalystUser,
    kind: MetricKind = MetricKind.BOOKING,
    listing_type: ListingType | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
):
    return services.analytics.distribution(kind, "season", listing_type, start, end)


@router.get(
    "/top-rated",
    tags=["Analytics"],
    response_model=list[TopRated],
    summary="Targets of one type by average review rating, best first",
)
def top_rated(services: AppServicesDep, _: AnalystUser, target_type: ReviewTarget):
    return services.analytics.top_rated(target_type)


@router.get("/lead-times", tags=["Analytics"], response_model=LeadTimeStats, summary="Hours between booking and visit")
def lead_times(services: AppServicesDep, _: AnalystUser, listing_type: ListingType, listing_id: str | None = None):
    return services.context.repositories.analytics.lead_times(listing_type, listing_id)
