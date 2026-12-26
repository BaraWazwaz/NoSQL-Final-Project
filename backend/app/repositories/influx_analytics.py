"""The InfluxDB implementation of AnalyticsRepository.

One event is one point: measurement `listing_event`; tags listing_type, listing_id and kind (tags are indexed, so
filtering on them is fast); fields value and lead_time_hours. The queries are written in Flux, InfluxDB 2's language:
data flows from the bucket through filters and sums, one step per `|>`. The database does all the adding up.
"""
from __future__ import annotations

import os
import random
from datetime import datetime, timezone

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from influxdb_client.rest import ApiException
from urllib3 import Retry
from urllib3.exceptions import HTTPError

from ..errors import RepositoryUnavailable
from ..models.enums import MetricKind
from .abstract import AnalyticsEvent, AnalyticsRepository, LeadTimeStats, SeriesPoint, TopEntry

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
FAR_FUTURE = datetime(2100, 1, 1, tzinfo=timezone.utc)  # without a stop, Flux would leave out everything after "now"
NS_PER_MS = 1_000_000
UNITS = {"day": "1d", "month": "1mo"}


def utc(t: datetime) -> datetime:
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


def to_point(e: AnalyticsEvent, offset_ns: int) -> Point:
    since = utc(e.timestamp) - EPOCH
    ms = (since.days * 86400 + since.seconds) * 1000 + since.microseconds // 1000
    point = (Point("listing_event").tag("listing_type", str(e.listing_type)).tag("listing_id", e.listing_id).tag("kind", str(e.kind))
             .field("value", e.value).time(ms * NS_PER_MS + offset_ns, WritePrecision.NS))
    return point if e.lead_time_hours is None else point.field("lead_time_hours", float(e.lead_time_hours))


class InfluxAnalyticsRepository(AnalyticsRepository):
    def __init__(self, url: str | None = None, token: str | None = None, org: str | None = None, bucket: str | None = None):
        env = os.environ.get
        self.bucket = bucket or env("INFLUXDB_BUCKET", "metrics")
        self.client = InfluxDBClient(url=url or env("INFLUXDB_URL", "http://localhost:8086"), token=token or env("INFLUXDB_TOKEN", ""),
                                     org=org or env("INFLUXDB_ORG", "nosql_project"), timeout=10_000, retries=Retry(0))
        self.writer = self.client.write_api(write_options=SYNCHRONOUS)  # returns when the data is stored, so it can be read at once
        self.reader = self.client.query_api()

    def _call(self, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except HTTPError as error:
            raise RepositoryUnavailable("InfluxDB is unreachable") from error
        except ApiException as error:
            if error.status and error.status < 500:
                raise  # our own mistake (a wrong token or bucket, a bad query): do not hide it as an outage
            raise RepositoryUnavailable("InfluxDB is unavailable") from error

    def record(self, events: list[AnalyticsEvent]) -> None:
        # InfluxDB keeps ONE point per set of tags and timestamp: a second one silently replaces the first. Everybody who
        # attends a tour has the same tags and the same time, so each event gets its own nanoseconds inside its millisecond.
        offsets = random.sample(range(NS_PER_MS), len(events))
        self._call(self.writer.write, bucket=self.bucket, record=[to_point(e, n) for e, n in zip(events, offsets)])

    def _query(self, steps: str, start: datetime | None = None, end: datetime | None = None, field: str = "value", **tags) -> list[dict]:
        """Select the events, then run `steps` on them. `@events` in `steps` stands for the selection.
        Values are sent as parameters, never pasted into the query text, so a listing_id cannot change the query."""
        start, end = utc(start or EPOCH), utc(end or FAR_FUTURE)
        if start >= end:
            return []  # Flux answers an empty range with an error
        tags = {name: str(value) for name, value in tags.items() if value}
        where = "".join(f" and r.{name} == _{name}" for name in tags)
        events = ("from(bucket: _bucket) |> range(start: _start, stop: _stop)"
                  f' |> filter(fn: (r) => r._measurement == "listing_event" and r._field == _field{where})')
        params = {"_bucket": self.bucket, "_start": start, "_stop": end, "_field": field, **{f"_{name}": value for name, value in tags.items()}}
        tables = self._call(self.reader.query, steps.replace("@events", events), params=params)
        return [record.values for table in tables for record in table.records]

    def totals(self, listing_type, listing_id, start, end):
        rows = self._query('@events |> group(columns: ["kind"]) |> sum()', start, end, listing_type=listing_type, listing_id=listing_id)
        return {k.value: 0 for k in MetricKind} | {r["kind"]: r["_value"] for r in rows}

    def timeseries(self, listing_type, listing_id, kind, bucket, start, end):
        rows = self._query(f'@events |> group() |> truncateTimeColumn(unit: {UNITS[bucket]}) |> group(columns: ["_time"]) |> sum()',
                           start, end, listing_type=listing_type, listing_id=listing_id, kind=kind)
        return sorted((SeriesPoint(t=r["_time"], value=r["_value"]) for r in rows), key=lambda p: p.t)

    def top(self, listing_type, kind, start, end, limit, offset):
        # `sort` has one direction for all its columns, so sorting by the negative sum gives "highest first, ties by id"
        rows = self._query(f"""@events |> group(columns: ["listing_id"]) |> sum() |> group() |> filter(fn: (r) => r._value > 0)
            |> map(fn: (r) => ({{listing_id: r.listing_id, _value: r._value, negative: -r._value}}))
            |> sort(columns: ["negative", "listing_id"]) |> limit(n: {int(limit)}, offset: {int(offset)})""",
                           start, end, listing_type=listing_type, kind=kind)
        return [TopEntry(listing_id=r["listing_id"], value=r["_value"]) for r in rows]

    def distribution(self, kind, by, listing_type, start, end):
        # Flux counts weekdays from Sunday = 0; we count from Monday = 0
        key = "date.month(t: r._time)" if by == "month" else "(date.weekDay(t: r._time) + 6) % 7"
        rows = self._query(f"""import "date"
            @events |> group() |> map(fn: (r) => ({{key: {key}, _value: r._value}})) |> group(columns: ["key"]) |> sum()""",
                           start, end, kind=kind, listing_type=listing_type)
        return {str(k): 0 for k in (range(1, 13) if by == "month" else range(7))} | {str(r["key"]): r["_value"] for r in rows}

    def lead_times(self, listing_type, listing_id):
        rows = self._query("""events = @events |> group()
            events |> count() |> toFloat() |> yield(name: "count")
            events |> mean() |> yield(name: "mean_hours")
            events |> median(method: "exact_mean") |> yield(name: "median_hours")
            events |> min() |> yield(name: "min_hours")
            events |> max() |> yield(name: "max_hours")""",
                           field="lead_time_hours", listing_type=listing_type, listing_id=listing_id, kind=MetricKind.ATTENDANCE)
        stats = {r["result"]: round(r["_value"], 2) for r in rows}
        return LeadTimeStats(**stats | {"count": int(stats.get("count", 0))})
