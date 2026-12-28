"""Stores the analytics events (views, bookings, attendance, reviews) in InfluxDB, a database made for values that change over time,
and answers the dashboard questions (totals, charts, rankings) by letting the database do the adding up.

It talks to InfluxDB with plain HTTP. One event is one point: measurement `listing_event`, with the tags listing_type, listing_id and kind
(tags are what queries filter on) and the fields value and lead_time_hours. Queries are written in Flux, InfluxDB's language:
data flows from the bucket through filters and sums, one step per `|>`.
"""

from __future__ import annotations

import csv
import io
import json
import os
import random
import urllib.error
import urllib.request
from datetime import datetime, timezone

from ..tracing import traced
from ..errors import RepositoryUnavailable
from ..models.enums import MetricKind
from .abstract import AnalyticsEvent, AnalyticsRepository, LeadTimeStats, SeriesPoint, TopEntry

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
FAR_FUTURE = datetime(2100, 1, 1, tzinfo=timezone.utc)  # without a stop, Flux would leave out everything after "now"
NS_PER_MS = 1_000_000


def utc(t: datetime) -> datetime:
    """`t` as UTC; a time without a zone is taken to be UTC already."""
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


def flux_text(value: object) -> str:
    """`value` as a Flux string literal."""
    return json.dumps(str(value), ensure_ascii=False).replace("${", "\\${")


@traced
class InfluxAnalyticsRepository(AnalyticsRepository):
    def __init__(
        self, url: str | None = None, token: str | None = None, org: str | None = None, bucket: str | None = None
    ):
        """Defaults come from INFLUXDB_URL, INFLUXDB_TOKEN, INFLUXDB_ORG and INFLUXDB_BUCKET."""
        env = os.environ.get
        self.url = (url or env("INFLUXDB_URL", "http://localhost:8086")).rstrip("/")
        self.token = token or env("INFLUXDB_TOKEN", "")
        self.org = org or env("INFLUXDB_ORG", "nosql_project")
        self.bucket = bucket or env("INFLUXDB_BUCKET", "metrics")

    def request(self, method: str, path: str, body: bytes | None = None, content_type: str = "application/json") -> str:
        """Send one HTTP request to InfluxDB and return the answer's text. Any failure becomes RepositoryUnavailable (the API answers 503)."""
        request = urllib.request.Request(
            self.url + path,
            data=body,
            method=method,
            headers={"Authorization": f"Token {self.token}", "Content-Type": content_type, "Accept": "application/csv"},
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.read().decode()
        except urllib.error.HTTPError as error:
            raise RepositoryUnavailable(f"InfluxDB refused the request: {error.read().decode()[:200]}") from error
        except OSError as error:  # refused, unreachable or timed out
            raise RepositoryUnavailable("InfluxDB is unreachable") from error

    def ping(self):
        """InfluxDB's /health route."""
        self.request("GET", "/health")
        return f"InfluxDB at {self.url}, bucket {self.bucket}"

    def record(self, events: list[AnalyticsEvent]) -> None:
        """InMemoryCollection the events. InfluxDB keeps one point per tags-and-time, so a second one would replace the first: everybody who
        attends a tour has the same tags and time, so each event gets its own nanoseconds inside its millisecond."""
        lines = []
        for e in events:
            since = utc(e.timestamp) - EPOCH
            ms = (since.days * 86400 + since.seconds) * 1000 + since.microseconds // 1000
            tags = ",".join(
                f"{name}={str(value).replace(',', '\\,').replace(' ', '\\ ').replace('=', '\\=')}"
                for name, value in (("listing_type", e.listing_type), ("listing_id", e.listing_id), ("kind", e.kind))
            )
            fields = f"value={e.value}i" + (
                "" if e.lead_time_hours is None else f",lead_time_hours={float(e.lead_time_hours)}"
            )
            lines.append(f"listing_event,{tags} {fields} {ms * NS_PER_MS + random.randrange(NS_PER_MS)}")
        for first in range(0, len(lines), 5000):  # a few thousand points per request
            self.request(
                "POST",
                f"/api/v2/write?org={self.org}&bucket={self.bucket}&precision=ns",
                "\n".join(lines[first : first + 5000]).encode(),
                "text/plain",
            )

    def query(
        self, steps: str, start: datetime | None = None, end: datetime | None = None, field: str = "value", **tags
    ) -> list[dict]:
        """Run a Flux query and return its rows as dicts. `steps` starts from `@events`, which stands for the events
        in the time range with the given field and tags (a tag left as None is not filtered on)."""
        start, end = utc(start or EPOCH), utc(end or FAR_FUTURE)
        if start >= end:
            return []  # Flux answers an empty range with an error
        where = "".join(f" and r.{name} == {flux_text(value)}" for name, value in tags.items() if value)
        events = (
            f"from(bucket: {flux_text(self.bucket)}) |> range(start: {start.isoformat().replace('+00:00', 'Z')}, stop: {end.isoformat().replace('+00:00', 'Z')})"
            f' |> filter(fn: (r) => r._measurement == "listing_event" and r._field == {flux_text(field)}{where})'
        )
        body = json.dumps({"query": steps.replace("@events", events), "dialect": {"annotations": []}}).encode()
        rows, header = [], None
        for line in csv.reader(io.StringIO(self.request("POST", f"/api/v2/query?org={self.org}", body))):
            if not line:
                header = None  # a blank line starts the next table, which has its own header
            elif header is None:
                header = line
            else:
                rows.append(dict(zip(header, line)))
        return rows

    def totals(self, listing_type, listing_id, start, end):
        """The sum of each kind of event for one listing; every kind is present, 0 when there were none."""
        rows = self.query(
            '@events |> group(columns: ["kind"]) |> sum()', start, end, listing_type=listing_type, listing_id=listing_id
        )
        return {k.value: 0 for k in MetricKind} | {r["kind"]: int(r["_value"]) for r in rows}

    def timeseries(self, listing_type, listing_id, kind, bucket, start, end):
        """The sum of one kind of event per day or per month, oldest first, for a line chart."""
        unit = {"day": "1d", "month": "1mo"}[bucket]
        rows = self.query(
            f'@events |> group() |> truncateTimeColumn(unit: {unit}) |> group(columns: ["_time"]) |> sum()',
            start,
            end,
            listing_type=listing_type,
            listing_id=listing_id,
            kind=kind,
        )
        return sorted(
            (SeriesPoint(t=datetime.fromisoformat(r["_time"]), value=int(r["_value"])) for r in rows), key=lambda p: p.t
        )

    def top(self, listing_type, kind, start, end, limit):
        """The listings with the highest sum of one kind of event, highest first (ties by id), for a ranking."""
        # `sort` has one direction for all its columns, so sorting by the negative sum gives "highest first, ties by id"
        rows = self.query(
            f"""@events |> group(columns: ["listing_id"]) |> sum() |> group() |> filter(fn: (r) => r._value > 0)
            |> map(fn: (r) => ({{listing_id: r.listing_id, _value: r._value, negative: -r._value}}))
            |> sort(columns: ["negative", "listing_id"]) |> limit(n: {int(limit)})""",
            start,
            end,
            listing_type=listing_type,
            kind=kind,
        )
        return [TopEntry(listing_id=r["listing_id"], value=int(r["_value"])) for r in rows]

    def distribution(self, kind, by, listing_type, start, end):
        """The sum of one kind of event for each month (1-12) or weekday (0 = Monday), to find the busy seasons and days."""
        # Flux counts weekdays from Sunday = 0; we count from Monday = 0
        key = "date.month(t: r._time)" if by == "month" else "(date.weekDay(t: r._time) + 6) % 7"
        rows = self.query(
            f"""import "date"
            @events |> group() |> map(fn: (r) => ({{key: {key}, _value: r._value}})) |> group(columns: ["key"]) |> sum()""",
            start,
            end,
            kind=kind,
            listing_type=listing_type,
        )
        return {str(k): 0 for k in (range(1, 13) if by == "month" else range(7))} | {
            str(int(r["key"])): int(r["_value"]) for r in rows
        }

    def lead_times(self, listing_type, listing_id):
        """How many hours before the visit people booked (count, mean, median, smallest, largest), for one listing or a whole type."""
        rows = self.query(
            """events = @events |> group()
            events |> count() |> toFloat() |> yield(name: "count")
            events |> mean() |> yield(name: "mean_hours")
            events |> median(method: "exact_mean") |> yield(name: "median_hours")
            events |> min() |> yield(name: "min_hours")
            events |> max() |> yield(name: "max_hours")""",
            field="lead_time_hours",
            listing_type=listing_type,
            listing_id=listing_id,
            kind=MetricKind.ATTENDANCE,
        )
        stats = {r["result"]: round(float(r["_value"]), 2) for r in rows}
        return LeadTimeStats(count=int(stats.pop("count", 0)), **stats)
