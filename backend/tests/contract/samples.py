"""Small builders for the documents the contract tests store. Every argument has a default, so a test names only what it is about."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.common import GeoPoint, LocalizedText
from app.models.date_ranges import to_ranges
from app.models.entities import (
    Booking,
    GuideRef,
    GuestHouse,
    ListingRef,
    NearbyRef,
    Review,
    Room,
    Site,
    SiteRef,
    Tour,
    VisitorRef,
)
from app.models.enums import BookableType, BookingStatus, ReviewTarget, Sentiment, TourStatus

NOW = datetime(2026, 6, 1, 9, tzinfo=timezone.utc)
LOCATION = GeoPoint(lat=1, lng=1)
SCORES = {Sentiment.POSITIVE: 0.8, Sentiment.NEUTRAL: 0.0, Sentiment.NEGATIVE: -0.8}


def text(value: str) -> LocalizedText:
    return LocalizedText(en=value)


def night(day: int) -> datetime:
    """A night in July 2026."""
    return datetime(2026, 7, day, tzinfo=timezone.utc)


def site(id: str, name: str = "Site", city: str = "c1", near: tuple[str, ...] = ()) -> Site:
    return Site(
        id=id,
        name=text(name),
        description=text("d"),
        location=LOCATION,
        city=city,  # type: ignore[arg-type]
        nearby_sites=[NearbyRef(id=n, name=text("x")) for n in near],
    )


def guesthouse(id: str = "g1") -> GuestHouse:
    """One room, free on the nights 1 to 5."""
    room = Room(
        id="r1",
        name=text("R1"),
        description=text("d"),
        persons_per_room=2,
        price_per_night=100,
        available_dates=to_ranges(night(day) for day in range(1, 6)),
    )
    return GuestHouse(id=id, name=text("House"), description=text("d"), location=LOCATION, city="c1", rooms=[room])  # type: ignore[arg-type]


def tour(
    id: str,
    guide: str = "g1",
    sites: tuple[str, ...] = ("s1",),
    status: TourStatus = TourStatus.SCHEDULED,
    day: int = 5,
    title: str = "Walk",
    capacity: int = 5,
) -> Tour:
    """Starts `day` days after NOW and lasts three hours."""
    start = NOW + timedelta(days=day)
    return Tour(
        id=id,
        title=text(title),
        description=text("d"),
        guide=GuideRef(id=guide, name=text("Guide")),
        sites=[SiteRef(id=s, name=text("Site")) for s in sites],
        starts_at=start,
        ends_at=start + timedelta(hours=3),
        capacity=capacity,
        price_per_person=10,
        status=status,
    )


def booking(
    id: str,
    visitor: str = "a1",
    status: BookingStatus = BookingStatus.PENDING_PAYMENT,
    day: int = 5,
    listing: str = "t1",
    price: int = 10,
    title: str = "Walk",
) -> Booking:
    """Created one minute after NOW per number in its id (b3: 3 minutes), and unpaid bookings expire 20 minutes after NOW."""
    start = NOW + timedelta(days=day)
    created = NOW + timedelta(minutes=int(id[1:]) if id[1:].isdigit() else 0)
    return Booking(
        id=id,
        status=status,
        visitor=VisitorRef(id=visitor, name=text("Visitor")),
        listing=ListingRef(id=listing, title=text(title), type=BookableType.TOUR),
        window_start=start,
        window_end=start + timedelta(hours=3),
        total_invoice_ils=price,
        created_at=created,
        expires_at=NOW + timedelta(minutes=20),
    )


def review(
    id: str, target: str, rating: int, sentiment: Sentiment, minutes: int, target_type: ReviewTarget = ReviewTarget.SITE
) -> Review:
    return Review(
        id=id,
        booking_id="b",
        commentor=VisitorRef(id="a", name=text("A")),
        target_type=target_type,
        target_id=target,
        rating=rating,
        text="text",
        lang="en",
        sentiment=sentiment,
        sentiment_score=SCORES[sentiment],
        created_at=NOW + timedelta(minutes=minutes),
    )
