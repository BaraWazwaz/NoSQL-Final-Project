"""Contract tests. Every repository implementation must pass these.

Khalid / Ameer: add your factory to the matching list (e.g. FACTORIES gets `lambda: FirestoreAccountRepository(emulator)`)
and run `pytest tests/contract`. The mock one is the reference behaviour. Each factory must return an EMPTY repository.
"""
from __future__ import annotations

import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.errors import CapacityExceeded, DuplicateBooking, InvalidTransition, NotFound
from app.models.common import LocalizedText, PhotoMeta
from app.models.entities import (Admin, Booking, Guide, GuideRef, GuestHouse, ListingRef, NearbyRef, Review, Room, Site, SiteRef, Tour, Visitor,
                                 VisitorRef, account_adapter)
from app.models.enums import BookableType, BookingStatus, ListingType, MetricKind, ReviewTarget, SearchKind, Sentiment, TourStatus
from app.repositories import mock as M
from app.repositories.abstract import AnalyticsEvent

# Add the real implementations here, next to the mock ones.
ACCOUNTS = [M.MockAccountRepository]
SITES = [M.MockSiteRepository]
GUESTHOUSES = [M.MockGuestHouseRepository]
TOURS = [M.MockTourRepository]
BOOKINGS = [M.MockBookingRepository]
REVIEWS = [M.MockReviewRepository]
ANALYTICS = [M.MockAnalyticsRepository]
SEARCH = [M.MockSearchRepository]
CACHE = [M.MockCacheRepository]
PHOTOS = [lambda: M.MockPhotoRepository(tempfile.mkdtemp())]

if os.getenv("FIRESTORE_EMULATOR_HOST"):  # only ever the emulator, never the real project
    from google.cloud.firestore import Client

    from app.repositories import firestore as F

    def empty(repository):
        return lambda: repository(Client(project=f"test-{uuid4().hex[:12]}"))  # the emulator gives every project id its own empty database

    ACCOUNTS.append(empty(F.FirestoreAccountRepository))
    SITES.append(empty(F.FirestoreSiteRepository))
    GUESTHOUSES.append(empty(F.FirestoreGuestHouseRepository))
    TOURS.append(empty(F.FirestoreTourRepository))
    BOOKINGS.append(empty(F.FirestoreBookingRepository))
    REVIEWS.append(empty(F.FirestoreReviewRepository))
    PHOTOS.append(empty(F.FirestorePhotoRepository))

if port := os.getenv("CHROMA_TEST_PORT"):  # a running Chroma server; the tests use collections of their own
    from app.repositories.chroma import ChromaSearchRepository

    SEARCH.append(lambda: ChromaSearchRepository("localhost", int(port), prefix=f"test-{uuid4().hex[:12]}-"))

NOW = datetime(2026, 6, 1, 9, tzinfo=timezone.utc)
GEO = {"lat": 1, "lng": 1}


def L(t: str) -> LocalizedText:
    return LocalizedText(en=t)


def site(i: str, name: str = "S", city: str = "c1", near: tuple[str, ...] = ()) -> Site:
    return Site(id=i, name=L(name), description=L("d"), location=GEO, city=city,  # type: ignore[arg-type]
                nearby_sites=[NearbyRef(id=n, name=L("x")) for n in near])


def night(day: int) -> datetime:
    return datetime(2026, 7, day, tzinfo=timezone.utc)


def house(i: str = "g1") -> GuestHouse:
    rooms = [Room(id="r1", name=L("R1"), description=L("d"), persons_per_room=2, price_per_night=100, available_dates=[night(d) for d in range(1, 6)])]
    return GuestHouse(id=i, name=L("H"), description=L("d"), location=GEO, city="c1", rooms=rooms)  # type: ignore[arg-type]


def tour(i: str, guide: str = "g1", sites: tuple[str, ...] = ("s1",), status: TourStatus = TourStatus.SCHEDULED, day: int = 5, title: str = "Walk",
         capacity: int = 5) -> Tour:
    start = NOW + timedelta(days=day)
    return Tour(id=i, title=L(title), description=L("d"), guide=GuideRef(id=guide, name=L("G")), sites=[SiteRef(id=s, name=L("S")) for s in sites],
                starts_at=start, ends_at=start + timedelta(hours=3), capacity=capacity, price_per_person=10, status=status)


def booking(i: str, visitor: str = "a1", status: BookingStatus = BookingStatus.PENDING_PAYMENT, day: int = 5, listing: str = "t1", price: int = 10,
            title: str = "Walk") -> Booking:
    start = NOW + timedelta(days=day)
    return Booking(id=i, status=status, visitor=VisitorRef(id=visitor, name=L("V")), listing=ListingRef(id=listing, title=L(title), type=BookableType.TOUR),
                   window_start=start, window_end=start + timedelta(hours=3), total_invoice_ils=price, created_at=NOW + timedelta(minutes=int(i[1:]) if i[1:].isdigit() else 0),
                   expires_at=NOW + timedelta(minutes=20))


@pytest.fixture(params=SITES)
def sites(request):
    return request.param()


@pytest.fixture(params=GUESTHOUSES)
def guesthouses(request):
    return request.param()


@pytest.fixture(params=BOOKINGS)
def bookings(request):
    return request.param()


def test_sites_crud_filter_sort_page_and_references(sites):
    sites.save(site("s2", "Beta", near=("s1",)))
    sites.save(site("s1", "Alpha"))
    sites.save(site("s3", "Gamma", city="c2 town"))
    assert sites.get("s1").name.en == "Alpha" and sites.get("nope") is None
    assert [s.id for s in sites.get_many(["s3", "s1", "zzz"])] == ["s3", "s1"]  # the order asked for; unknown ids skipped
    assert [s.id for s in sites.list("c1", "en", 10, 0)] == ["s1", "s2"]  # the city text contains the filter; sorted by name
    assert [s.id for s in sites.list(None, "en", 2, 1)] == ["s2", "s3"]  # offset and limit
    assert len(sites.list(None, None, 100, 0)) == 3
    sites.add_reference("s1", "tours/t1")
    sites.add_reference("s1", "tours/t1")  # a path is stored once
    sites.add_reference("zz", "tours/t1")  # unknown ids are ignored
    assert sites.get("s1").referenced_at == ["tours/t1"]
    sites.delete("s2")
    assert sites.get("s2") is None


def test_guesthouse_room_nights_are_taken_and_given_back_atomically(guesthouses):
    guesthouses.save(house())
    guesthouses.take_dates("g1", "r1", [night(2), night(3)])
    assert [d.day for d in guesthouses.get("g1").rooms[0].available_dates] == [1, 4, 5]
    with pytest.raises(CapacityExceeded):  # one of the nights is gone: nothing is taken
        guesthouses.take_dates("g1", "r1", [night(1), night(3)])
    assert [d.day for d in guesthouses.get("g1").rooms[0].available_dates] == [1, 4, 5]
    guesthouses.release_dates("g1", "r1", [night(3), night(2)])
    assert [d.day for d in guesthouses.get("g1").rooms[0].available_dates] == [1, 2, 3, 4, 5]
    assert [g.id for g in guesthouses.list("c1", None, 10, 0)] == ["g1"]


@pytest.fixture(params=ACCOUNTS)
def accounts(request):
    return request.param()


def test_accounts_are_polymorphic_by_email_role_and_guide_filters(accounts):
    for a in (Guide(id="g1", name=L("Omar"), email="g1@test.example", expertise=[SiteRef(id="s1", name=L("S")), SiteRef(id="s2", name=L("S"))]),
              Guide(id="g2", name=L("Layla"), email="g2@test.example", expertise=[SiteRef(id="s2", name=L("S"))]),
              Visitor(id="v1", name=L("Sara"), email="v1@test.example", interests=["food"]), Admin(id="a1", name=L("Nour"), email="a1@test.example")):
        accounts.save(a)
    assert accounts.get_by_email("v1@test.example").id == "v1"  # exact match; the service lowercases nothing
    assert accounts.get_by_email("none@test.example") is None
    assert isinstance(accounts.get("v1"), Visitor) and isinstance(accounts.get("a1"), Admin) and isinstance(accounts.get("g1"), Guide)
    assert not hasattr(accounts.get("a1"), "expertise") and not hasattr(accounts.get("v1"), "expertise")  # each type has its own fields
    assert [a.id for a in accounts.list("GUIDE", 10, 0)] == ["g1", "g2"]
    assert [a.id for a in accounts.list_guides("s2", None, 10, 0)] == ["g1", "g2"]
    assert [a.id for a in accounts.list_guides(None, "layl", 10, 0)] == ["g2"]
    raw = accounts.get("g1").model_dump(mode="json")  # what a document database stores
    assert isinstance(account_adapter.validate_python(raw), Guide)
    accounts.add_reference("g1", "tours/t1")
    assert accounts.get("g1").referenced_at == ["tours/t1"]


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


def test_tour_seats_are_atomic_and_one_per_visitor(tours):
    tours.save(tour("t1", capacity=2))
    ref = lambda i: VisitorRef(id=i, name=L(i))  # noqa: E731
    tours.add_participant("t1", ref("a"))
    with pytest.raises(DuplicateBooking):
        tours.add_participant("t1", ref("a"))
    tours.add_participant("t1", ref("b"))
    with pytest.raises(CapacityExceeded):
        tours.add_participant("t1", ref("c"))
    with pytest.raises(NotFound):
        tours.add_participant("zz", ref("a"))
    tours.remove_participant("t1", "a")
    tours.remove_participant("t1", "nobody")
    assert [p.id for p in tours.get("t1").participants] == ["b"]
    tours.add_participant("t1", ref("c"))


def test_booking_transitions_and_expiry(bookings):
    bookings.save(booking("b1", "a1"))
    bookings.save(booking("b2", "a2"))
    assert bookings.get("b1").visitor.id == "a1" and bookings.get("nope") is None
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
    bookings.save(booking("b1", "a1", listing="t1", title="Beta", price=50, day=2))
    bookings.save(booking("b2", "a1", listing="t2", title="Alpha", price=300, day=9))
    bookings.save(booking("b3", "a2", listing="t3", title="Gamma", price=100, day=5))
    bookings.transition("b2", [BookingStatus.PENDING_PAYMENT], {"status": BookingStatus.PAID})
    args = {"visitor_id": None, "listing_id": None, "listing_types": None, "statuses": None, "name": None, "min_price": None, "max_price": None,
            "starts_from": None, "starts_to": None, "sort": "newest", "lang": "en", "limit": 10, "offset": 0}
    ids = lambda **k: [b.id for b in bookings.list(**{**args, **k})]  # noqa: E731
    assert ids() == ["b3", "b2", "b1"] and ids(sort="oldest") == ["b1", "b2", "b3"] and ids(sort="name") == ["b2", "b1", "b3"]
    assert ids(visitor_id="a1") == ["b2", "b1"] and ids(listing_id="t3") == ["b3"] and ids(listing_types=["GUESTHOUSE"]) == []
    assert ids(statuses=[BookingStatus.PAID]) == ["b2"] and ids(name="alp") == ["b2"]
    assert ids(min_price=100) == ["b3", "b2"] and ids(max_price=100) == ["b3", "b1"]
    assert ids(starts_from=NOW + timedelta(days=4), starts_to=NOW + timedelta(days=6)) == ["b3"]
    assert ids(limit=1, offset=2) == ["b1"]


@pytest.fixture(params=REVIEWS)
def reviews(request):
    return request.param()


def test_reviews_sort_filter_and_ratings(reviews):
    def rev(i: str, target: str, rating: int, sentiment: Sentiment, minutes: int) -> Review:
        return Review(id=i, booking_id="b", commentor=VisitorRef(id="a", name=L("A")), target_type=ReviewTarget.SITE, target_id=target, rating=rating,
                      text="text", lang="en", sentiment=sentiment, sentiment_score={"POSITIVE": 0.8, "NEUTRAL": 0.0, "NEGATIVE": -0.8}[sentiment],
                      created_at=NOW + timedelta(minutes=minutes))
    for r in (rev("r1", "s1", 5, Sentiment.POSITIVE, 1), rev("r2", "s1", 1, Sentiment.NEGATIVE, 2), rev("r3", "s2", 4, Sentiment.POSITIVE, 3)):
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
    search.index(SearchKind.SITE, "s3", {"en": "Fortress museum"})
    both = search.search(SearchKind.SITE, "fortress", 10, 0)
    assert sorted(both) == ["s1", "s3"]
    assert [search.search(SearchKind.SITE, "fortress", 1, n) for n in range(3)] == [[both[0]], [both[1]], []]  # pages follow the same order
    search.delete(SearchKind.SITE, "s3")
    search.delete(SearchKind.SITE, "s1")
    assert search.search(SearchKind.SITE, "fortress", 10, 0) == []
    assert search.sentiment("Wonderful, beautiful, I loved it") > 0.2
    assert search.sentiment("Terrible, crowded and boring") < -0.2
    assert -1 <= search.sentiment("Wonderful beautiful stunning amazing excellent perfect") <= 1


@pytest.fixture(params=CACHE)
def cache(request):
    return request.param()


def test_cache_set_get_and_prefix_delete(cache):
    cache.set("catalog:a", {"x": 1}, 60)
    cache.set("other:b", 2, 60)
    assert cache.get("catalog:a") == {"x": 1} and cache.get("nope") is None
    cache.delete_prefix("catalog:")
    assert cache.get("catalog:a") is None and cache.get("other:b") == 2


def test_cache_claim_is_set_if_absent(cache):
    assert cache.claim("idem:a", 60) is True
    assert cache.claim("idem:a", 60) is False
    assert cache.claim("idem:b", 60) is True
    cache.delete_prefix("idem:a")
    assert cache.claim("idem:a", 60) is True  # a released key can be used again


def test_documents_survive_a_dump_and_a_load():
    # what Firestore documents hold: the entity as JSON
    g = house()
    assert GuestHouse.model_validate(g.model_dump(mode="json")) == g
    t = tour("t1")
    assert Tour.model_validate(t.model_dump(mode="json")) == t


@pytest.mark.parametrize("make", PHOTOS)
def test_photos_come_back_as_they_were_stored(make):
    photos = make()
    for name, content in (("a.png", b"x"), ("b.png", os.urandom(5 * 1024 * 1024))):  # the largest upload the API accepts
        photo = photos.save(name, content)
        assert isinstance(photo, PhotoMeta) and photo.url.endswith(name)
        assert photos.load(name) == content
    assert photos.load("c.png") is None


@pytest.mark.parametrize("make", TOURS)
def test_edits_do_not_lose_seats_taken_meanwhile(make):
    tours = make()
    tours.save(tour("t1").model_copy(update={"capacity": 10, "participants": []}))

    def rename(n: int) -> None:
        tours.change("t1", lambda t: t.model_copy(update={"title": L(f"Name {n}")}))
    with ThreadPoolExecutor(20) as pool:
        jobs = [pool.submit(tours.add_participant, "t1", VisitorRef(id=f"v{n}", name=L("V"))) for n in range(10)] + [pool.submit(rename, n) for n in range(10)]
        for job in jobs:
            job.result()
    stored = tours.get("t1")
    assert len(stored.participants) == 10 and stored.title.en.startswith("Name")
    assert tours.change("t1", lambda t: None) is None and tours.get("t1") == stored  # None: nothing is stored
    assert tours.change("nope", lambda t: t) is None
