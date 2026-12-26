"""What the shared contract tests do not cover. All but the last are skipped when InfluxDB is not running."""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

import pytest

from app.errors import RepositoryUnavailable
from app.models.enums import ListingType, MetricKind
from app.repositories.abstract import AnalyticsEvent
from app.repositories.influx_analytics import InfluxAnalyticsRepository
from app.repositories.mock import MockAnalyticsRepository

from .influx_testing import empty_influx_analytics

T = datetime(2026, 3, 1, 9, tzinfo=timezone.utc)
SITE, ATTENDANCE = ListingType.SITE, MetricKind.ATTENDANCE


@pytest.fixture()
def influx() -> InfluxAnalyticsRepository:
    return empty_influx_analytics()


def test_events_with_the_same_tags_and_time_are_all_kept(influx):
    event = AnalyticsEvent(listing_type=SITE, listing_id="s1", kind=ATTENDANCE, timestamp=T, lead_time_hours=24)
    influx.record([event] * 20)
    for _ in range(5):
        influx.record([event])
    assert influx.totals(SITE, "s1", None, None)["ATTENDANCE"] == 25
    assert influx.lead_times(SITE, "s1").count == 25


def test_a_listing_id_cannot_change_the_query(influx):
    influx.record([AnalyticsEvent(listing_type=SITE, listing_id="s1", kind=MetricKind.VIEW, timestamp=T)])
    for nasty in ('" or true or "" == "', "${r.listing_id}", "s1\\"):
        assert influx.totals(SITE, nasty, None, None)["VIEW"] == 0


def test_every_answer_equals_the_mock(influx):
    rng, mock = random.Random(1), MockAnalyticsRepository()
    events = []
    for _ in range(600):
        kind = rng.choice(list(MetricKind))
        events.append(
            AnalyticsEvent(
                listing_type=rng.choice(list(ListingType)),
                listing_id=f"l{rng.randint(1, 6)}",
                kind=kind,
                value=rng.choice([1, 1, 2, 3, -1]),
                timestamp=T + timedelta(days=rng.randint(-400, 400), hours=rng.randint(0, 23)),
                lead_time_hours=round(rng.uniform(0, 700), 2) if kind == ATTENDANCE else None,
            )
        )
    mock.record(events)
    influx.record(events)
    ranges = [(None, None), (T, None), (None, T), (T - timedelta(days=100, hours=5), T + timedelta(days=45)), (T, T)]
    for lt in ListingType:
        assert influx.lead_times(lt, None) == mock.lead_times(lt, None)
        assert influx.lead_times(lt, "l1") == mock.lead_times(lt, "l1")
        for start, end in ranges:
            assert influx.totals(lt, "l1", start, end) == mock.totals(lt, "l1", start, end)
            for kind in (MetricKind.VIEW, MetricKind.BOOKING):
                assert influx.top(lt, kind, start, end, 3, 1) == mock.top(lt, kind, start, end, 3, 1)
                for bucket in ("day", "month"):
                    assert influx.timeseries(lt, "l1", kind, bucket, start, end) == mock.timeseries(
                        lt, "l1", kind, bucket, start, end
                    )
                for by in ("month", "weekday"):
                    assert influx.distribution(kind, by, lt, start, end) == mock.distribution(kind, by, lt, start, end)
    assert influx.distribution(MetricKind.VIEW, "month", None, None, None) == mock.distribution(
        MetricKind.VIEW, "month", None, None, None
    )


def test_an_unreachable_influxdb_is_reported_as_unavailable():
    dead = InfluxAnalyticsRepository("http://localhost:1", "t", "o", "b")
    with pytest.raises(RepositoryUnavailable):
        dead.totals(SITE, "s1", None, None)
    with pytest.raises(RepositoryUnavailable):
        dead.record([AnalyticsEvent(listing_type=SITE, listing_id="s1", kind=MetricKind.VIEW, timestamp=T)])
