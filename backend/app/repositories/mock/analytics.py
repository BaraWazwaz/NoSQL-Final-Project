"""Analytics events in memory."""

from __future__ import annotations

import statistics
from datetime import datetime, timezone

from ...tracing import traced
from ...models.enums import MetricKind
from .. import abstract


@traced
class MockAnalyticsRepository(abstract.AnalyticsRepository):
    def ping(self):
        return "in-memory mock"

    def __init__(self) -> None:
        self.events: list[abstract.AnalyticsEvent] = []

    def record(self, events):
        self.events.extend(events)

    def select(self, listing_type=None, listing_id=None, kind=None, start=None, end=None):
        return [
            e
            for e in self.events
            if (not listing_type or e.listing_type == listing_type)
            and (not listing_id or e.listing_id == listing_id)
            and (not kind or e.kind == kind)
            and (not start or e.timestamp >= start)
            and (not end or e.timestamp < end)
        ]

    def totals(self, listing_type, listing_id, start, end):
        out = {k.value: 0 for k in MetricKind}
        for e in self.select(listing_type, listing_id, None, start, end):
            out[e.kind] += e.value
        return out

    def timeseries(self, listing_type, listing_id, kind, bucket, start, end):
        sums: dict[datetime, int] = {}
        for e in self.select(listing_type, listing_id, kind, start, end):
            t = e.timestamp.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
            t = t if bucket == "day" else t.replace(day=1)
            sums[t] = sums.get(t, 0) + e.value
        return [abstract.SeriesPoint(t=t, value=v) for t, v in sorted(sums.items())]

    def top(self, listing_type, kind, start, end, limit):
        sums: dict[str, int] = {}
        for e in self.select(listing_type, None, kind, start, end):
            sums[e.listing_id] = sums.get(e.listing_id, 0) + e.value
        ranked = sorted(((i, v) for i, v in sums.items() if v > 0), key=lambda x: (-x[1], x[0]))
        return [abstract.TopEntry(listing_id=i, value=v) for i, v in ranked[:limit]]

    def distribution(self, kind, by, listing_type, start, end):
        out = {str(k): 0 for k in (range(1, 13) if by == "month" else range(7))}
        for e in self.select(listing_type, None, kind, start, end):
            t = e.timestamp.astimezone(timezone.utc)
            out[str(t.month if by == "month" else t.weekday())] += e.value
        return out

    def lead_times(self, listing_type, listing_id):
        hours = [
            e.lead_time_hours
            for e in self.select(listing_type, listing_id, MetricKind.ATTENDANCE)
            if e.lead_time_hours is not None
        ]
        if not hours:
            return abstract.LeadTimeStats()
        return abstract.LeadTimeStats(
            count=len(hours),
            mean_hours=round(statistics.fmean(hours), 2),
            median_hours=round(statistics.median(hours), 2),
            min_hours=round(min(hours), 2),
            max_hours=round(max(hours), 2),
        )
