"""Contract tests. Every repository implementation must pass these.

Khalid / Ameer: add your factory to the matching list (e.g. FACTORIES gets `lambda: FirestoreAccountRepository(emulator)`)
and run `pytest tests/contract`. The mock one is the reference behaviour. Each factory must return an EMPTY repository.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.errors import CapacityExceeded, DuplicateBooking, IdempotencyKeyReused, InvalidTransition, NotFound
from app.models.entities import Account, Booking, City, GuestHouse, Review, RoomType, Site, Tour
from app.models.enums import BookingStatus, ListingType, MetricKind, ReviewTarget, SearchKind, Sentiment, TourStatus
from app.repositories import mock as M
from app.repositories.abstract import AnalyticsEvent

# Add the real implementations here, next to the mock ones.
ACCOUNTS = [M.MockAccountRepository]
SITES = [M.MockSiteRepository]
TOURS = [M.MockTourRepository]
BOOKINGS = [M.MockBookingRepository]
REVIEWS = [M.MockReviewRepository]
ANALYTICS = [M.MockAnalyticsRepository]
SEARCH = [M.MockSearchRepository]
CACHE = [M.MockCacheRepository]

NOW = datetime(2026, 6, 1, 9, tzinfo=timezone.utc)
L = lambda t: {"en": t}  # noqa: E731
GEO = {"lat": 1, "lng": 1}
CITY = {"id": "c1", "name": L("C")}


def site(i, name="S", city="c1", near=()):
    return Site(id=i, name=L(name), description=L("d"), location=GEO, city={"id": city, "name": L("City " + city)},
                nearby_sites=[{"id": n, "name": L("x"), "location": GEO} for n in near])


def tour(i, guide="g1", sites=("s1",), status=TourStatus.SCHEDULED, day=5, title="Walk"):
    start = NOW + timedelta(days=day)
    return Tour(id=i, title=L(title), description=L("d"), guide_id=guide, guide_name=L("G"), site_ids=list(sites),
                sites=[{"id": s, "name": L("S")} for s in sites], starts_at=start, ends_at=start + timedelta(hours=3),
                capacity=5, price_per_person=10, status=status)


def booking(i, account="a1", units=1, status=BookingStatus.PENDING_PAYMENT, key=None, fp="f", day=5, listing="t1", price=10, title="Walk"):
    start = NOW + timedelta(days=day)
    return Booking(id=i, account_id=account, listing_type="TOUR", listing_id=listing, listing_title=L(title), units=units, guests=units,
                   window_start=start, window_end=start + timedelta(hours=3), total_amount=price * units, status=status,
                   idempotency_key=key or f"key-{i}", fingerprint=fp, created_at=NOW + timedelta(minutes=int(i[1:]) if i[1:].isdigit() else 0),
                   expires_at=NOW + timedelta(minutes=20))


@pytest.fixture(params=SITES)
def sites(request):
    return request.param()


@pytest.fixture(params=BOOKINGS)
def bookings(request):
    return request.param()


def test_sites_crud_filter_sort_page_and_embedded_lookups(sites):
    sites.save(site("s2", "Beta", near=["s1"]))
    sites.save(site("s1", "Alpha"))
    sites.save(site("s3", "Gamma", city="c2"))
    assert sites.get("s1").name.en == "Alpha" and sites.get("nope") is None
    assert [s.id for s in sites.get_many(["s3", "s1", "zzz"])] == ["s3", "s1"]  # the order asked for; unknown ids skipped
    assert [s.id for s in sites.list("city c1", "en", 10, 0)] == ["s1", "s2"]  # filtered by the city's name and sorted by name
    assert [s.id for s in sites.list(None, "en", 2, 1)] == ["s2", "s3"]  # offset and limit
    assert len(sites.list(None, None, 100, 0)) == 3
    assert [s.id for s in sites.in_city("c2")] == ["s3"]
    assert [s.id for s in sites.with_nearby_site("s1")] == ["s2"]
    sites.delete("s2")
    assert sites.get("s2") is None


@pytest.fixture(params=ACCOUNTS)
def accounts(request):
    return request.param()


def test_accounts_by_email_role_and_guide_filters(accounts):
    def acc(i, role, name, sites=()):
        return Account(id=i, role=role, name=L(name), email=f"{i}@t.example", expertise_site_ids=list(sites))
    for a in (acc("g1", "GUIDE", "Omar", ["s1", "s2"]), acc("g2", "GUIDE", "Layla", ["s2"]), acc("v1", "VISITOR", "Sara")):
        accounts.save(a)
    assert accounts.get_by_email("v1@t.example").id == "v1"  # exact match; the service lowercases nothing
    assert accounts.get_by_email("none@t.example") is None
    assert [a.id for a in accounts.list("GUIDE", 10, 0)] == ["g1", "g2"]
    assert [a.id for a in accounts.list_guides("s2", None, 10, 0)] == ["g1", "g2"]
    assert [a.id for a in accounts.list_guides(None, "layl", 10, 0)] == ["g2"]
    accounts.remove_site_expertise("s2")
    assert accounts.get("g1").expertise_site_ids == ["s1"] and accounts.list_guides("s2", None, 10, 0) == []


@pytest.fixture(params=TOURS)
def tours(request):
    return request.param()


def test_tours_filters(tours):
    tours.save(tour("t1", day=3))
    tours.save(tour("t2", guide="g2", sites=("s1", "s2"), day=9, title="Hike"))
    tours.save(tour("t3", status=TourStatus.COMPLETED, day=-4))
    ids = lambda **k: [t.id for t in tours.list(**{"site_id": None, "guide_id": None, "statuses": None, "name": None,  # noqa: E731
                                                  "newest_first": False, "limit": 10, "offset": 0, **k})]
    assert ids() == ["t3", "t1", "t2"]  # by start time
    assert ids(newest_first=True) == ["t2", "t1", "t3"]
    assert ids(site_id="s2") == ["t2"] and ids(guide_id="g1") == ["t3", "t1"]
    assert ids(statuses=[TourStatus.COMPLETED]) == ["t3"] and ids(name="hik") == ["t2"] and ids(limit=1, offset=1) == ["t1"]
    assert sorted(t.id for t in tours.with_site("s1")) == ["t1", "t2", "t3"]


def test_booking_reserve_is_idempotent_unique_and_capacity_safe(bookings):
    got, replayed = bookings.reserve(booking("b1", "a1", 3, key="k1"), 5, NOW)
    assert not replayed and got.id == "b1"
    again, replayed = bookings.reserve(booking("b2", "a1", 3, key="k1"), 5, NOW)
    assert replayed and again.id == "b1"
    with pytest.raises(IdempotencyKeyReused):
        bookings.reserve(booking("b3", "a1", 3, key="k1", fp="other"), 5, NOW)
    with pytest.raises(DuplicateBooking):
        bookings.reserve(booking("b4", "a1", 1, key="k2"), 5, NOW)
    with pytest.raises(CapacityExceeded):
        bookings.reserve(booking("b5", "a2", 3, key="k3"), 5, NOW)
    bookings.reserve(booking("b6", "a2", 2, key="k4"), 5, NOW)
    assert bookings.occupied_units("TOUR", "t1", None, NOW, NOW + timedelta(days=30), NOW) == 5
    # an unpaid booking stops holding seats once it expires
    assert bookings.occupied_units("TOUR", "t1", None, NOW, NOW + timedelta(days=30), NOW + timedelta(minutes=21)) == 0


def test_booking_transitions_and_expiry(bookings):
    bookings.reserve(booking("b1", "a1", 1), 5, NOW)
    bookings.reserve(booking("b2", "a2", 1), 5, NOW)
    paid = bookings.transition("b1", [BookingStatus.PENDING_PAYMENT], {"status": BookingStatus.PAID, "paid_at": NOW})
    assert paid.status == BookingStatus.PAID and bookings.get("b1").paid_at == NOW
    with pytest.raises(InvalidTransition):
        bookings.transition("b1", [BookingStatus.PENDING_PAYMENT], {"status": BookingStatus.PAID})
    with pytest.raises(NotFound):
        bookings.transition("zz", [BookingStatus.PENDING_PAYMENT], {"status": BookingStatus.PAID})
    assert bookings.expire_due(NOW) == []
    assert [b.id for b in bookings.expire_due(NOW + timedelta(minutes=21))] == ["b2"]
    assert bookings.get("b2").status == BookingStatus.EXPIRED
    assert [b.id for b in bookings.active_for_listing("t1")] == ["b1"]
    assert bookings.exists_for_listing("t1") and not bookings.exists_for_listing("t9")


def test_booking_list_filters_and_sorts(bookings):
    bookings.reserve(booking("b1", "a1", 1, listing="t1", title="Beta", price=50, day=2), 9, NOW)
    bookings.reserve(booking("b2", "a1", 1, listing="t2", title="Alpha", price=300, day=9), 9, NOW)
    bookings.reserve(booking("b3", "a2", 1, listing="t3", title="Gamma", price=100, day=5), 9, NOW)
    bookings.transition("b2", [BookingStatus.PENDING_PAYMENT], {"status": BookingStatus.PAID})
    args = {"account_id": None, "listing_id": None, "listing_types": None, "statuses": None, "name": None, "min_price": None, "max_price": None,
            "starts_from": None, "starts_to": None, "sort": "newest", "lang": "en", "limit": 10, "offset": 0}
    ids = lambda **k: [b.id for b in bookings.list(**{**args, **k})]  # noqa: E731
    assert ids() == ["b3", "b2", "b1"] and ids(sort="oldest") == ["b1", "b2", "b3"] and ids(sort="name") == ["b2", "b1", "b3"]
    assert ids(account_id="a1") == ["b2", "b1"] and ids(listing_id="t3") == ["b3"] and ids(listing_types=["GUESTHOUSE"]) == []
    assert ids(statuses=[BookingStatus.PAID]) == ["b2"] and ids(name="alp") == ["b2"]
    assert ids(min_price=100) == ["b3", "b2"] and ids(max_price=100) == ["b3", "b1"]
    assert ids(starts_from=NOW + timedelta(days=4), starts_to=NOW + timedelta(days=6)) == ["b3"]
    assert ids(limit=1, offset=2) == ["b1"]


@pytest.fixture(params=REVIEWS)
def reviews(request):
    return request.param()


def test_reviews_sort_filter_and_ratings(reviews):
    def rev(i, target, rating, sentiment, minutes):
        return Review(id=i, booking_id="b", account_id="a", reviewer_name=L("A"), target_type="SITE", target_id=target, rating=rating, text="text",
                      lang="en", sentiment=sentiment, sentiment_score={"POSITIVE": 0.8, "NEUTRAL": 0.0, "NEGATIVE": -0.8}[sentiment],
                      created_at=NOW + timedelta(minutes=minutes))
    for r in (rev("r1", "s1", 5, "POSITIVE", 1), rev("r2", "s1", 1, "NEGATIVE", 2), rev("r3", "s2", 4, "POSITIVE", 3)):
        reviews.save(r)
    ids = lambda sort="newest", **k: [r.id for r in reviews.list(**{"target_type": None, "target_id": None, "sentiment": None,  # noqa: E731
                                                                    "sort": sort, "limit": 10, "offset": 0, **k})]
    assert ids() == ["r3", "r2", "r1"] and ids("oldest") == ["r1", "r2", "r3"]
    assert ids("positive") == ["r1", "r3", "r2"] and ids("negative") == ["r2", "r3", "r1"]
    assert ids(target_id="s1") == ["r2", "r1"] and ids(sentiment=Sentiment.NEGATIVE) == ["r2"] and ids(limit=1, offset=1) == ["r2"]
    assert reviews.rating_summary(ReviewTarget.SITE, "s1") == (2, 3.0) and reviews.rating_summary(ReviewTarget.SITE, "zz") == (0, None)
    assert [(x.target_id, x.average) for x in reviews.rating_ranking(ReviewTarget.SITE, 10, 0)] == [("s2", 4.0), ("s1", 3.0)]
    reviews.delete("r2")
    assert reviews.get("r2") is None and reviews.rating_summary(ReviewTarget.SITE, "s1") == (1, 5.0)


@pytest.fixture(params=ANALYTICS)
def analytics(request):
    return request.param()


def test_analytics_totals_series_top_distribution_lead_times(analytics):
    def ev(kind, day, value=1, listing="s1", lead=None):
        return AnalyticsEvent(listing_type=ListingType.SITE, listing_id=listing, kind=kind, timestamp=datetime(2026, 1, day, 12, tzinfo=timezone.utc),
                              value=value, lead_time_hours=lead)
    analytics.record([ev(MetricKind.VIEW, 1), ev(MetricKind.VIEW, 2), ev(MetricKind.VIEW, 2, listing="s2"), ev(MetricKind.BOOKING, 5, 2),
                      ev(MetricKind.BOOKING, 6, -1), ev(MetricKind.ATTENDANCE, 7, 2, lead=24), ev(MetricKind.ATTENDANCE, 8, 1, lead=48),
                      AnalyticsEvent(listing_type=ListingType.SITE, listing_id="s1", kind=MetricKind.VIEW, value=5,
                                     timestamp=datetime(2026, 7, 4, 12, tzinfo=timezone.utc))])
    t = analytics.totals(ListingType.SITE, "s1", None, None)
    assert (t["VIEW"], t["BOOKING"], t["ATTENDANCE"], t["REVIEW_POSITIVE"]) == (7, 1, 3, 0)
    assert analytics.totals(ListingType.SITE, "s1", datetime(2026, 1, 1, tzinfo=timezone.utc), datetime(2026, 2, 1, tzinfo=timezone.utc))["VIEW"] == 2
    series = analytics.timeseries(ListingType.SITE, "s1", MetricKind.VIEW, "month", None, None)
    assert [(p.t.month, p.value) for p in series] == [(1, 2), (7, 5)]
    assert [(e.listing_id, e.value) for e in analytics.top(ListingType.SITE, MetricKind.VIEW, None, None, 10, 0)] == [("s1", 7), ("s2", 1)]
    assert analytics.top(ListingType.SITE, MetricKind.REVIEW_POSITIVE, None, None, 10, 0) == []
    month = analytics.distribution(MetricKind.VIEW, "month", None, None, None)
    assert (month["1"], month["7"], month["2"]) == (3, 5, 0) and len(month) == 12
    weekday = analytics.distribution(MetricKind.VIEW, "weekday", ListingType.SITE, None, None)
    assert sum(weekday.values()) == 8 and len(weekday) == 7
    lead = analytics.lead_times(ListingType.SITE, "s1")
    assert (lead.count, lead.mean_hours, lead.min_hours, lead.max_hours) == (2, 36.0, 24.0, 48.0)
    assert analytics.lead_times(ListingType.SITE, "zz").count == 0


@pytest.fixture(params=SEARCH)
def search(request):
    return request.param()


def test_search_by_kind_and_sentiment(search):
    search.index(SearchKind.SITE, "s1", {"en": "Old fortress on a hill", "ar": "قلعة قديمة"})
    search.index(SearchKind.SITE, "s2", {"en": "Quiet beach"})
    search.index(SearchKind.GUESTHOUSE, "g1", {"en": "fortress view rooms"})
    assert search.search(SearchKind.SITE, "fortress", 10, 0) == ["s1"]
    assert search.search(SearchKind.GUESTHOUSE, "fortress", 10, 0) == ["g1"]
    assert search.search(SearchKind.SITE, "قلعة", 10, 0) == ["s1"]
    search.delete(SearchKind.SITE, "s1")
    assert search.search(SearchKind.SITE, "fortress", 10, 0) == []
    assert search.sentiment("Wonderful, beautiful, I loved it") > 0.2
    assert search.sentiment("Terrible, crowded and boring") < -0.2
    assert -1 <= search.sentiment("Wonderful beautiful stunning amazing excellent perfect") <= 1


@pytest.fixture(params=CACHE)
def cache(request):
    return request.param()


def test_cache_set_get_expire_and_prefix_delete(cache):
    cache.set("catalog:a", {"x": 1}, 60)
    cache.set("other:b", 2, 60)
    assert cache.get("catalog:a") == {"x": 1} and cache.get("nope") is None
    cache.delete_prefix("catalog:")
    assert cache.get("catalog:a") is None and cache.get("other:b") == 2


def test_city_and_guesthouse_shapes_round_trip():
    # the entities themselves (what Firestore documents hold) survive a dump and a load
    c = City(id="c1", name=L("C"), location=GEO)
    assert City.model_validate(c.model_dump(mode="json")) == c
    g = GuestHouse(id="g1", name=L("G"), description=L("d"), location=GEO, city=CITY,
                   room_types=[RoomType(id="r", name=L("R"), persons_per_room=2, rooms_total=3, price_per_night=100)])
    assert GuestHouse.model_validate(g.model_dump(mode="json")) == g
