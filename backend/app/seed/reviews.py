"""The reviews and the analytics events of the sample dataset."""

from __future__ import annotations

import random
from datetime import datetime, timedelta

from ..app_services import AppServices
from ..models.entities import Booking, Review, Tour
from ..models.enums import BookingStatus, ListingType, MetricKind, ReviewTarget
from ..repositories.abstract import AnalyticsEvent
from ..services.reviews import label_of
from . import sample_data


def booking_events(services: AppServices, bookings: list[Booking]) -> list[AnalyticsEvent]:
    """The bookings and attendances the analytics must show."""
    events: list[AnalyticsEvent] = []
    for b in bookings:
        if b.status != BookingStatus.CANCELLED:
            events += services.analytics.booking_events(b, +1, b.created_at)
        if b.status == BookingStatus.ATTENDED:
            events += services.analytics.attendance_events(b)
    return events


def review_targets(booking: Booking, tour: Tour | None) -> list[tuple[ReviewTarget, str]]:
    """What a visitor of a tour reviews (the tour, its guide and its sites) and what a guest reviews (the guesthouse)."""
    if tour is None:
        return [(ReviewTarget.GUESTHOUSE, booking.listing.id)]
    return [(ReviewTarget.TOUR, tour.id), (ReviewTarget.GUIDE, tour.guide.id)] + [
        (ReviewTarget.SITE, s.id) for s in tour.sites
    ]


def write_reviews(
    services: AppServices, rng: random.Random, bookings: list[Booking], tours: list[Tour]
) -> tuple[list[Review], list[AnalyticsEvent]]:
    """Most attended bookings get reviews, with a rating, a text in either language and the sentiment deduced from the text."""
    reviews: list[Review] = []
    events: list[AnalyticsEvent] = []
    tour_by_id = {t.id: t for t in tours}
    for b in bookings:
        if b.status != BookingStatus.ATTENDED or rng.random() < 0.25:
            continue
        for target_type, target_id in review_targets(b, tour_by_id.get(b.listing.id)):
            if rng.random() < 0.35:
                continue
            rating = rng.choices([5, 4, 3, 2, 1], [45, 30, 12, 9, 4])[0]
            mood = "POSITIVE" if rating >= 4 else "NEUTRAL" if rating == 3 else "NEGATIVE"
            lang, text = rng.choice(sample_data.REVIEW_TEXT[mood])
            score = services.context.repositories.search.sentiment(text)
            review = Review(
                id=f"rev_{b.id}_{target_type}_{target_id}",
                booking_id=b.id,
                commentor=b.visitor,
                target_type=target_type,
                target_id=target_id,
                rating=rating,
                text=text,
                lang=lang,
                sentiment=label_of(score),
                sentiment_score=score,
                created_at=b.window_end + timedelta(days=rng.randint(0, 5)),
            )
            services.context.repositories.reviews.insert_or_replace(review)
            reviews.append(review)
            events += services.analytics.review_events(review, +1, review.created_at)
    return reviews, events


# events per listing over the past year, and what share of the views the other kinds make up: enough points to see how the time-series database copes
VIEWS_PER_LISTING = (300, 3000)
SHARE = {
    MetricKind.VIEW: 1,
    MetricKind.BOOKING: 1 / 15,
    MetricKind.ATTENDANCE: 1 / 20,
    MetricKind.REVIEW_POSITIVE: 1 / 40,
    MetricKind.REVIEW_NEGATIVE: 1 / 150,
}


def synthetic_activity(
    rng: random.Random, now: datetime, site_ids: list[str], tours: list[Tour]
) -> list[AnalyticsEvent]:
    """Made-up events of every kind over the past year (tens of thousands of points), more for some listings than for others."""
    listings = (
        [(ListingType.SITE, s) for s in site_ids]
        + [(ListingType.TOUR, t.id) for t in tours]
        + [(ListingType.GUESTHOUSE, g[0]) for g in sample_data.GUESTHOUSES]
    )
    events = []
    for listing_type, listing_id in listings:
        views = rng.randint(*VIEWS_PER_LISTING)
        for kind, share in SHARE.items():
            for _ in range(int(views * share)):
                events.append(
                    AnalyticsEvent(
                        listing_type=listing_type,
                        listing_id=listing_id,
                        kind=kind,
                        timestamp=now
                        - timedelta(days=rng.randint(0, 360), hours=rng.randint(0, 23), minutes=rng.randint(0, 59)),
                        lead_time_hours=rng.randint(1, 600) if kind == MetricKind.ATTENDANCE else None,
                    )
                )
    return events
