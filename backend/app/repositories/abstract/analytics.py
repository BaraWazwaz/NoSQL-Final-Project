"""Counting events over time, per listing."""

from __future__ import annotations

from abc import abstractmethod
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

from ...models.enums import ListingType, MetricKind
from .health import Pingable


class AnalyticsEvent(BaseModel):
    """One InfluxDB point: measurement `listing_event`, tags listing_type / listing_id / kind, fields value and lead_time_hours."""

    listing_type: ListingType
    listing_id: str
    kind: MetricKind
    timestamp: datetime
    value: int = Field(default=1, description="Signed delta: -1 undoes a booking or review. Attendance counts people.")
    lead_time_hours: float | None = Field(default=None, description="ATTENDANCE only: hours from booking to visit")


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


class AnalyticsRepository(Pingable):
    """InfluxDB. All sums are over `value` (signed), in UTC."""

    @abstractmethod
    def record(self, events: list[AnalyticsEvent]) -> None:
        """Must be readable immediately afterwards."""

    @abstractmethod
    def totals(
        self, listing_type: ListingType, listing_id: str, start: datetime | None, end: datetime | None
    ) -> dict[str, int]:
        """Sum per MetricKind; every kind present, 0 when empty."""

    @abstractmethod
    def timeseries(
        self,
        listing_type: ListingType,
        listing_id: str,
        kind: MetricKind,
        bucket: Literal["day", "month"],
        start: datetime | None,
        end: datetime | None,
    ) -> list[SeriesPoint]:
        """Ascending; `t` is the bucket start; empty buckets may be omitted."""

    @abstractmethod
    def top(
        self,
        listing_type: ListingType,
        kind: MetricKind,
        start: datetime | None,
        end: datetime | None,
        limit: int,
    ) -> list[TopEntry]:
        """Listings by summed value, highest first (ties by id); entries <= 0 are left out."""

    @abstractmethod
    def distribution(
        self,
        kind: MetricKind,
        by: Literal["month", "weekday"],
        listing_type: ListingType | None,
        start: datetime | None,
        end: datetime | None,
    ) -> dict[str, int]:
        """Sum per UTC month ("1".."12") or weekday ("0"=Monday..."6"); every key present."""

    @abstractmethod
    def lead_times(self, listing_type: ListingType, listing_id: str | None) -> LeadTimeStats:
        """Over the lead_time_hours of ATTENDANCE events."""
