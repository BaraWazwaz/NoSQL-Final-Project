from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter

from ..controllers.analytics import Bucket, GroupBy
from ..models.common import Page
from ..models.enums import ListingType, MetricKind, ReviewTarget
from .deps import AnalyticUser, C, Paging

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _name(c, listing_type: str, id: str):
    repo = {"SITE": c.sites.repo, "GUESTHOUSE": c.guesthouses.repo, "TOUR": c.tours.repo}[listing_type]
    e = repo.find(id)
    if e is None:
        return None
    return (getattr(e, "name", None) or getattr(e, "title", None)).model_dump()


@router.get("/listings/{listing_type}/{listing_id}/totals", summary="All counters of one listing: views, bookings, attendance, positive/negative reviews")
def totals(listing_type: ListingType, listing_id: str, c: C, user: AnalyticUser, start: datetime | None = None, end: datetime | None = None):
    return c.ctx.analytics.totals(listing_type, listing_id, start, end)


@router.get("/listings/{listing_type}/{listing_id}/timeseries")
def timeseries(listing_type: ListingType, listing_id: str, kind: MetricKind, c: C, user: AnalyticUser,
               bucket: Bucket = "day", start: datetime | None = None, end: datetime | None = None):
    return c.ctx.analytics.timeseries(listing_type, listing_id, kind, bucket, start, end)


@router.get("/top", summary="Most visited / booked / reviewed listings (use kind=ATTENDANCE for most visited)")
def top(listing_type: ListingType, c: C, user: AnalyticUser, page: Paging, kind: MetricKind = MetricKind.ATTENDANCE,
        start: datetime | None = None, end: datetime | None = None) -> Page[dict[str, Any]]:
    ranked = c.ctx.analytics.top(listing_type, kind, page.offset + page.limit + 1, start, end)
    window = ranked[page.offset:page.offset + page.limit]
    return Page(items=[{"listing_id": e.listing_id, "value": e.value, "rank": page.offset + i + 1, "name": _name(c, listing_type, e.listing_id)}
                       for i, e in enumerate(window)],
                limit=page.limit, offset=page.offset, next_offset=page.offset + page.limit if len(ranked) > page.offset + page.limit else None)


@router.get("/distribution", summary="Peak seasons (by=month) and busiest days (by=weekday, 0=Monday) or hours")
def distribution(kind: MetricKind, by: GroupBy, c: C, user: AnalyticUser, listing_type: ListingType | None = None,
                 listing_id: str | None = None, start: datetime | None = None, end: datetime | None = None):
    return c.ctx.analytics.distribution(kind, by, listing_type, listing_id, start, end)


@router.get("/lead-times", summary="Booking-to-visit lead time statistics, in hours")
def lead_times(listing_type: ListingType, c: C, user: AnalyticUser, listing_id: str | None = None):
    return c.ctx.analytics.lead_times(listing_type, listing_id)


@router.get("/ratings", summary="Average rating per site, guide, tour or guesthouse (computed from reviews)")
def ratings(target_type: ReviewTarget, c: C, user: AnalyticUser, page: Paging) -> Page[dict]:
    p = c.reviews.averages(target_type, page.limit, page.offset)
    for r in p.items:
        if target_type == ReviewTarget.GUIDE:
            g = c.accounts.repo.find(r["target_id"])
            r["name"] = g.name.model_dump() if g else None
        else:
            r["name"] = _name(c, target_type.value, r["target_id"])
    return p


@router.get("/sessions/active", summary="Signed-in sessions currently held in the cache")
def active_sessions(c: C, user: AnalyticUser, page: Paging) -> Page[dict]:
    return c.sessions.active(page.limit, page.offset)
