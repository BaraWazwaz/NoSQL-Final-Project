from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.controllers.analytics import AnalyticsEvent
from app.models.enums import ListingType, MetricKind

# 2026-03-02 is a Monday
T0 = datetime(2026, 3, 2, 10, 0, tzinfo=timezone.utc)


def ev(lid, kind, when, value=1, ltype=ListingType.SITE, lead=None):
    return AnalyticsEvent(listing_type=ltype, listing_id=lid, kind=kind, timestamp=when, value=value, lead_time_hours=lead)


def load(analytics, uid):
    s1, s2 = f"s1-{uid}", f"s2-{uid}"
    analytics.record([
        ev(s1, MetricKind.ATTENDANCE, T0, 4, lead=48), ev(s1, MetricKind.ATTENDANCE, T0 + timedelta(days=1), 2, lead=100),
        ev(s1, MetricKind.ATTENDANCE, T0 + timedelta(days=35), 1, lead=10), ev(s2, MetricKind.ATTENDANCE, T0, 3, lead=20),
        ev(s1, MetricKind.VIEW, T0), ev(s1, MetricKind.BOOKING, T0), ev(s1, MetricKind.BOOKING, T0, -1),
        ev(s1, MetricKind.REVIEW_POSITIVE, T0),
    ])
    return s1, s2


def test_totals_include_every_kind_and_net_out_negatives(analytics, uid):
    s1, _ = load(analytics, uid)
    t = analytics.totals(ListingType.SITE, s1)
    assert set(t) == {k.value for k in MetricKind}
    assert t["ATTENDANCE"] == 7 and t["VIEW"] == 1 and t["BOOKING"] == 0 and t["REVIEW_POSITIVE"] == 1 and t["REVIEW_NEGATIVE"] == 0
    assert analytics.totals(ListingType.SITE, s1, start=T0 + timedelta(days=30))["ATTENDANCE"] == 1


def test_timeseries_buckets(analytics, uid):
    s1, _ = load(analytics, uid)
    day = analytics.timeseries(ListingType.SITE, s1, MetricKind.ATTENDANCE, "day")
    assert [p.value for p in day] == [4, 2, 1]
    month = analytics.timeseries(ListingType.SITE, s1, MetricKind.ATTENDANCE, "month")
    assert [(p.t.month, p.value) for p in month] == [(3, 6), (4, 1)]
    week = analytics.timeseries(ListingType.SITE, s1, MetricKind.ATTENDANCE, "week")
    assert week[0].t.weekday() == 0 and week[0].value == 6


def test_top_ranks_by_value(analytics, uid):
    s1, s2 = load(analytics, uid)
    top = [e for e in analytics.top(ListingType.SITE, MetricKind.ATTENDANCE, 50) if e.listing_id in (s1, s2)]
    assert [(e.listing_id, e.value) for e in top][:2] == [(s1, 7), (s2, 3)]
    assert analytics.top(ListingType.SITE, MetricKind.ATTENDANCE, 1)[0].value >= 7


def test_distribution_has_every_key(analytics, uid):
    s1, _ = load(analytics, uid)
    by_month = analytics.distribution(MetricKind.ATTENDANCE, "month", ListingType.SITE, s1)
    assert len(by_month) == 12 and by_month["3"] == 6 and by_month["4"] == 1
    by_day = analytics.distribution(MetricKind.ATTENDANCE, "weekday", ListingType.SITE, s1)
    assert len(by_day) == 7 and by_day["0"] == 5 and by_day["1"] == 2  # 0 = Monday (T0 and T0+35d are both Mondays)
    assert len(analytics.distribution(MetricKind.ATTENDANCE, "hour", ListingType.SITE, s1)) == 24


def test_lead_times(analytics, uid):
    s1, _ = load(analytics, uid)
    stats = analytics.lead_times(ListingType.SITE, s1)
    assert stats.count == 3 and stats.min_hours == 10 and stats.max_hours == 100 and stats.median_hours == 48
    assert round(stats.mean_hours, 2) == round((48 + 100 + 10) / 3, 2)
    assert analytics.lead_times(ListingType.SITE, f"empty-{uid}").count == 0
