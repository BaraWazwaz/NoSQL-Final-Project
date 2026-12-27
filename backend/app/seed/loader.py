"""Sample data, written through the repositories (so it works on the mock ones and on the real ones alike).

Runs on start when SEED_ON_START=true (the mock repositories forget everything on restart).
Tours dated in the past are COMPLETED, the one at offset 0 is RUNNING, the future ones SCHEDULED.
"""

from __future__ import annotations

import random

from ..app_services import AppServices
from ..models.enums import MetricKind
from .images import store_images
from .bookings import past_stays, save_tours
from .people import save_guides, save_visitors
from .places import index_places, link_nearby, save_guesthouses, save_sites
from .reviews import booking_events, synthetic_activity, write_reviews


def seed(services: AppServices, rng_seed: int = 7) -> dict[str, int]:
    """Writes the shared sample dataset (app/seed/data.py) through the repositories; when it is already there, only the search index is renewed."""
    repositories = services.context.repositories
    if repositories.sites.get("site-old-city-jerusalem"):
        index_places(services)
        return {"skipped": 1}
    rng = random.Random(rng_seed)
    now = services.context.now()

    store_images(repositories.photos)
    # places first: everything else embeds copies of them
    save_sites(repositories)
    save_guesthouses(repositories, now)
    link_nearby(repositories)
    sites = {s.id: s for s in repositories.sites.list_by_city(None)}

    guides = save_guides(repositories, sites)
    visitors = save_visitors(repositories)
    tours, bookings = save_tours(repositories, rng, now, guides, sites, visitors)
    bookings += past_stays(repositories, rng, now, visitors)
    for b in bookings:
        repositories.bookings.insert_or_replace(b)

    # reviews and analytics, derived from the bookings, plus tens of thousands of synthetic events over the past year
    events = booking_events(services, bookings)
    reviews, review_events = write_reviews(services, rng, bookings, tours)
    events += review_events + synthetic_activity(rng, now, list(sites), tours)
    if any(repositories.analytics.distribution(MetricKind.VIEW, "month", None, None, None).values()):
        events = []  # InfluxDB kept them from an earlier start while the mock documents were forgotten: do not count everything twice
    services.analytics.record(events)

    # last: search index and the `referenced_at` lists, now that every document is saved
    index_places(services)
    documents = (
        ("sites", repositories.sites.list_by_city(None)),
        ("guesthouses", repositories.guesthouses.list_by_city(None)),
        ("accounts", list(guides.values())),
        ("tours", tours),
        ("bookings", bookings),
        ("reviews", reviews),
    )
    for collection, docs in documents:
        for doc in docs:
            services.references.register(collection, doc)
    return {
        "sites": len(sites),
        "tours": len(tours),
        "bookings": len(bookings),
        "reviews": len(reviews),
        "analytics_events": len(events),
    }
