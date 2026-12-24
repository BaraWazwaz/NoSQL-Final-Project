"""Analytics controller: the contract for InfluxDB (Ameer).

The backend writes one event per measurable thing that happens to a listing
(Tour, Site, GuestHouse). Think of each as one InfluxDB point:
measurement "listing_event", tags listing_type / listing_id / kind, field value (and lead_time_hours).
"""
from __future__ import annotations

from abc import abstractmethod
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from ..models.enums import ListingType, MetricKind
from .base import Controller

Bucket = Literal["day", "week", "month"]
GroupBy = Literal["month", "weekday", "hour"]


class AnalyticsEvent(BaseModel):
    listing_type: ListingType
    listing_id: str
    kind: MetricKind
    timestamp: datetime
    value: int = Field(default=1, description="Signed delta: +1 normally, -1 when undoing (cancelled booking, deleted review). Attendance uses the number of people.")
    city_id: str | None = None
    lead_time_hours: float | None = Field(default=None, description="Only on ATTENDANCE: hours between booking and the visit.")


class SeriesPoint(BaseModel):
    t: datetime
    value: int


class TopEntry(BaseModel):
    listing_id: str
    value: int


class LeadTimeStats(BaseModel):
    count: int = 0
    mean_hours: float | None = None
    median_hours: float | None = None
    min_hours: float | None = None
    max_hours: float | None = None


class AnalyticsController(Controller):
    name = "analytics"

    @abstractmethod
    def record(self, events: list[AnalyticsEvent]) -> None: ...

    @abstractmethod
    def totals(
        self, listing_type: ListingType, listing_id: str, start: datetime | None = None, end: datetime | None = None
    ) -> dict[str, int]:
        """Sum of `value` per MetricKind. Every MetricKind must be present (0 when empty)."""

    @abstractmethod
    def timeseries(
        self,
        listing_type: ListingType,
        listing_id: str,
        kind: MetricKind,
        bucket: Bucket = "day",
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[SeriesPoint]:
        """Sums per UTC bucket, ascending, bucket starts as `t`; empty buckets may be omitted."""

    @abstractmethod
    def top(
        self,
        listing_type: ListingType,
        kind: MetricKind,
        limit: int = 10,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[TopEntry]:
        """Listings ranked by summed value, highest first; ignore entries <= 0."""

    @abstractmethod
    def distribution(
        self,
        kind: MetricKind,
        by: GroupBy,
        listing_type: ListingType | None = None,
        listing_id: str | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> dict[str, int]:
        """Sum per month ("1".."12"), weekday ("0"=Monday..."6") or hour ("0".."23") in UTC. All keys present."""

    @abstractmethod
    def lead_times(self, listing_type: ListingType | None = None, listing_id: str | None = None) -> LeadTimeStats:
        """Statistics over `lead_time_hours` of ATTENDANCE events."""
