"""Sample data, written through the repositories (so it works on the mock ones and on the real ones alike).

Runs on start when SEED_ON_START=true (the mock repositories forget everything on restart).
Tours dated in the past are COMPLETED, the one at offset 0 is RUNNING, the future ones SCHEDULED.
"""
from __future__ import annotations

import random

from ..container import Container
from ..models.enums import MetricKind
from .bookings import past_stays, save_tours
from .people import save_guides, save_visitors
from .places import index_places, link_nearby, save_guesthouses, save_sites
from .reviews import booking_events, page_views, write_reviews


def seed(c: Container, rng_seed: int = 7) -> dict[str, int]:
    """Writes the shared sample dataset (app/seed/data.py) through the repositories; when it is already there, only the search index is renewed."""
    r = c.ctx.r
    if r.sites.get("site-old-city-jerusalem"):
        index_places(c)
        return {"skipped": 1}
    rng = random.Random(rng_seed)
    now = c.ctx.now()

    # places first: everything else embeds copies of them
    save_sites(r)
    save_guesthouses(r, now)
    link_nearby(r)
    sites = {s.id: s for s in r.sites.list(None, None, 1000, 0)}

    guides = save_guides(r, sites)
    visitors = save_visitors(r)
    tours, bookings = save_tours(r, rng, now, guides, sites, visitors)
    bookings += past_stays(r, rng, now, visitors)
    for b in bookings:
        r.bookings.save(b)

    # reviews and analytics, derived from the bookings, plus synthetic page views over the past year
    events = booking_events(c, bookings)
    reviews, review_events = write_reviews(c, rng, bookings, tours)
    events += review_events + page_views(rng, now, list(sites), tours)
    if any(r.analytics.distribution(MetricKind.VIEW, "month", None, None, None).values()):
        events = []  # InfluxDB kept them from an earlier start while the mock documents were forgotten: do not count everything twice
    c.analytics.record(events)

    # last: search index and the `referenced_at` lists, now that every document is saved
    index_places(c)
    documents = (("sites", r.sites.list(None, None, 1000, 0)), ("guesthouses", r.guesthouses.list(None, None, 1000, 0)),
                 ("accounts", list(guides.values())), ("tours", tours), ("bookings", bookings), ("reviews", reviews))
    for collection, docs in documents:
        for doc in docs:
            c.refs.register(collection, doc)
    return {"sites": len(sites), "tours": len(tours), "bookings": len(bookings), "reviews": len(reviews), "analytics_events": len(events)}
