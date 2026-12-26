"""AnalyticsRepository: events are signed deltas; the answers are totals, series, rankings, distributions and lead times."""

from datetime import datetime, timezone

from app.models.enums import ListingType, MetricKind
from app.repositories.abstract import AnalyticsEvent

SITE = ListingType.SITE


def event(kind, day, value=1, listing="s1", lead=None, month=1):
    return AnalyticsEvent(
        listing_type=SITE,
        listing_id=listing,
        kind=kind,
        value=value,
        lead_time_hours=lead,
        timestamp=datetime(2026, month, day, 12, tzinfo=timezone.utc),
    )


def record_sample_events(analytics):
    analytics.record(
        [
            event(MetricKind.VIEW, 1),
            event(MetricKind.VIEW, 2),
            event(MetricKind.VIEW, 2, listing="s2"),
            event(MetricKind.VIEW, 4, value=5, month=7),
            event(MetricKind.BOOKING, 5, value=2),
            event(MetricKind.BOOKING, 6, value=-1),  # an unbooking
            event(MetricKind.ATTENDANCE, 7, value=2, lead=24),
            event(MetricKind.ATTENDANCE, 8, value=1, lead=48),
        ]
    )


def test_totals_add_the_signed_values_per_kind_and_within_the_period(analytics):
    record_sample_events(analytics)

    totals = analytics.totals(SITE, "s1", None, None)

    assert (totals["VIEW"], totals["BOOKING"], totals["ATTENDANCE"], totals["REVIEW_POSITIVE"]) == (7, 1, 3, 0)

    january = analytics.totals(
        SITE, "s1", datetime(2026, 1, 1, tzinfo=timezone.utc), datetime(2026, 2, 1, tzinfo=timezone.utc)
    )

    assert january["VIEW"] == 2


def test_series_and_rankings_follow_the_events(analytics):
    record_sample_events(analytics)

    series = analytics.timeseries(SITE, "s1", MetricKind.VIEW, "month", None, None)

    assert [(point.t.month, point.value) for point in series] == [(1, 2), (7, 5)]

    top = analytics.top(SITE, MetricKind.VIEW, None, None, 10, 0)

    assert [(entry.listing_id, entry.value) for entry in top] == [("s1", 7), ("s2", 1)]
    assert analytics.top(SITE, MetricKind.REVIEW_POSITIVE, None, None, 10, 0) == []


def test_a_distribution_has_every_month_and_every_weekday(analytics):
    record_sample_events(analytics)

    by_month = analytics.distribution(MetricKind.VIEW, "month", None, None, None)
    by_weekday = analytics.distribution(MetricKind.VIEW, "weekday", SITE, None, None)

    assert len(by_month) == 12
    assert (by_month["1"], by_month["7"], by_month["2"]) == (3, 5, 0)
    assert len(by_weekday) == 7
    assert sum(by_weekday.values()) == 8


def test_lead_times_are_the_hours_between_booking_and_attendance(analytics):
    record_sample_events(analytics)

    lead = analytics.lead_times(SITE, "s1")

    assert (lead.count, lead.mean_hours, lead.min_hours, lead.max_hours) == (2, 36.0, 24.0, 48.0)
    assert analytics.lead_times(SITE, "zz").count == 0
