from __future__ import annotations

import statistics
import threading
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from ...models.enums import ListingType, MetricKind
from ..analytics import AnalyticsController, AnalyticsEvent, Bucket, LeadTimeStats, SeriesPoint, TopEntry


def _bucket_start(t: datetime, bucket: str) -> datetime:
    t = t.astimezone(timezone.utc)
    day = t.replace(hour=0, minute=0, second=0, microsecond=0)
    if bucket == "day":
        return day
    if bucket == "week":
        return day - timedelta(days=day.weekday())
    return day.replace(day=1)


class MemoryAnalytics(AnalyticsController):
    def __init__(self) -> None:
        self._events: list[AnalyticsEvent] = []
        self._lock = threading.RLock()

    def ping(self) -> bool:
        return True

    def record(self, events):
        with self._lock:
            self._events.extend(events)

    def _select(self, listing_type=None, listing_id=None, kind=None, start=None, end=None):
        for e in self._events:
            if listing_type and e.listing_type != listing_type:
                continue
            if listing_id and e.listing_id != listing_id:
                continue
            if kind and e.kind != kind:
                continue
            if start and e.timestamp < start:
                continue
            if end and e.timestamp >= end:
                continue
            yield e

    def totals(self, listing_type, listing_id, start=None, end=None):
        with self._lock:
            out = {k.value: 0 for k in MetricKind}
            for e in self._select(listing_type, listing_id, None, start, end):
                out[e.kind] += e.value
            return out

    def timeseries(self, listing_type, listing_id, kind, bucket: Bucket = "day", start=None, end=None):
        with self._lock:
            sums: dict[datetime, int] = defaultdict(int)
            for e in self._select(listing_type, listing_id, kind, start, end):
                sums[_bucket_start(e.timestamp, bucket)] += e.value
            return [SeriesPoint(t=t, value=v) for t, v in sorted(sums.items())]

    def top(self, listing_type, kind, limit=10, start=None, end=None):
        with self._lock:
            sums: dict[str, int] = defaultdict(int)
            for e in self._select(listing_type, None, kind, start, end):
                sums[e.listing_id] += e.value
            ranked = sorted(((i, v) for i, v in sums.items() if v > 0), key=lambda x: (-x[1], x[0]))
            return [TopEntry(listing_id=i, value=v) for i, v in ranked[:limit]]

    def distribution(self, kind, by, listing_type=None, listing_id=None, start=None, end=None):
        keys = {"month": range(1, 13), "weekday": range(7), "hour": range(24)}[by]
        out = {str(k): 0 for k in keys}
        with self._lock:
            for e in self._select(listing_type, listing_id, kind, start, end):
                t = e.timestamp.astimezone(timezone.utc)
                k = t.month if by == "month" else t.weekday() if by == "weekday" else t.hour
                out[str(k)] += e.value
        return out

    def lead_times(self, listing_type=None, listing_id=None):
        with self._lock:
            xs = [
                e.lead_time_hours
                for e in self._select(listing_type, listing_id, MetricKind.ATTENDANCE)
                if e.lead_time_hours is not None
            ]
        if not xs:
            return LeadTimeStats()
        return LeadTimeStats(
            count=len(xs),
            mean_hours=round(statistics.fmean(xs), 2),
            median_hours=round(statistics.median(xs), 2),
            min_hours=round(min(xs), 2),
            max_hours=round(max(xs), 2),
        )
