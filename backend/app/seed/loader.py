"""Sample data, written through the repositories (so it works on the mock ones and on the real ones alike).

Runs on start when SEED_ON_START=true (the mock repositories forget everything on restart).
Tours dated in the past are COMPLETED, the one at offset 0 is RUNNING, the future ones SCHEDULED.
"""
from __future__ import annotations

import random
from datetime import timedelta

from ..container import Container
from ..models.common import GeoPoint, LocalizedText, PhotoMeta
from ..models.entities import Account, Booking, City, Contact, GuestHouse, Review, RoomType, Site, TourSiteRef, Tour
from ..models.enums import BookableType, BookingStatus, ListingType, MetricKind, ReviewTarget, Role, TourStatus
from ..repositories.abstract import AnalyticsEvent
from ..services.base import nearby_refs
from ..services.cities import city_ref
from ..services.reviews import label_of
from . import data as D


def seed(c: Container, rng_seed: int = 7) -> dict[str, int]:
    """Writes the shared sample dataset (app/seed/data.py) through the repositories; skipped when it is already there."""
    r = c.ctx.r
    if r.cities.get("city-jerusalem"):
        return {"skipped": 1}
    rng = random.Random(rng_seed)
    now = c.ctx.now()
    ts = lambda days, hour=9: (now + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)  # noqa: E731

    for id_, name, email, langs, sites_, bio in D.GUIDES:
        r.accounts.save(Account(id=id_, role=Role.GUIDE, name=name, email=email, languages=langs, expertise_site_ids=sites_, bio=bio,
                                services=[LocalizedText(ar="جولات مشي", en="Walking tours")]))
    for id_, name, email, locale, interests in D.VISITORS:
        r.accounts.save(Account(id=id_, role=Role.VISITOR, name=name, email=email, languages=[locale], interests=interests))

    cities = {}
    for id_, name, region, lat, lng in D.CITIES:
        cities[id_] = City(id=id_, name=name, region=region, location=GeoPoint(lat=lat, lng=lng))
        r.cities.save(cities[id_])
    for id_, cid, lat, lng, name, desc in D.SITES:
        c.sites._save(Site(id=id_, name=name, description=desc, location=GeoPoint(lat=lat, lng=lng), city=city_ref(cities[cid]),
                           photos=[PhotoMeta(url=f"https://images.example/sites/{id_}.jpg", width=1600, height=900)]))
    for id_, cid, lat, lng, name, desc, services, contacts, rooms in D.GUESTHOUSES:
        c.guesthouses._save(GuestHouse(
            id=id_, name=name, description=desc, location=GeoPoint(lat=lat, lng=lng), city=city_ref(cities[cid]),
            services=services, contacts=[Contact(line_name=a, contact_method=b, contact_address=x) for a, b, x in contacts],
            room_types=[RoomType(id=q[0], name=q[1], persons_per_room=q[2], rooms_total=q[3], price_per_night=q[4]) for q in rooms],
            photos=[PhotoMeta(url=f"https://images.example/guesthouses/{id_}.jpg", width=1600, height=900)]))
    for id_, (site_ids, house_ids) in D.NEARBY.items():  # second pass: every id exists now
        nearby = nearby_refs(r, site_ids, house_ids, id_)
        if site := r.sites.get(id_):
            site.nearby_sites, site.nearby_guesthouses = nearby
            c.sites._save(site)
        elif house := r.guesthouses.get(id_):
            house.nearby_sites, house.nearby_guesthouses = nearby
            c.guesthouses._save(house)
    sites = {s.id: s for s in r.sites.get_many([d[0] for d in D.SITES])}

    visitors = [v[0] for v in D.VISITORS]
    vname = {v[0]: v[1] for v in D.VISITORS}
    guides = {g[0]: g for g in D.GUIDES}
    tours: list[Tour] = []
    bookings: list[Booking] = []

    def book(b: Booking, capacity: int, final: BookingStatus, **changes) -> None:
        """Insert as pending (so capacity is checked), then move to the final state."""
        b.expires_at = now + timedelta(days=1)
        r.bookings.reserve(b, capacity, now)
        changes = {"status": final, "expires_at": None, **changes}
        bookings.append(r.bookings.transition(b.id, [BookingStatus.PENDING_PAYMENT], changes))

    for id_, gid, site_ids, title, desc, offsets, hours, cap, price in D.TOURS:
        for n, off in enumerate(offsets):
            tid = f"{id_}-{n + 1}" if len(offsets) > 1 else id_
            start = ts(off)
            status = TourStatus.COMPLETED if off < 0 else TourStatus.RUNNING if off == 0 else TourStatus.SCHEDULED
            tour = Tour(id=tid, title=title, description=desc, guide_id=gid, guide_name=guides[gid][1], site_ids=site_ids,
                        sites=[TourSiteRef(id=s, name=sites[s].name) for s in site_ids], starts_at=start,
                        ends_at=start + timedelta(hours=hours), capacity=cap, price_per_person=price, status=status,
                        photos=[PhotoMeta(url=f"https://images.example/tours/{id_}.jpg", width=1600, height=900)])
            tours.append(tour)
            r.tours.save(tour)
            people = rng.sample(visitors, rng.randint(3, min(6, len(visitors))))
            remaining = cap
            for i, v in enumerate(people):
                units = min(rng.randint(1, 3), remaining)
                if units <= 0:
                    break
                remaining -= units
                created = start - timedelta(days=rng.randint(2, 30), hours=rng.randint(0, 20))
                if off < 0:
                    final = BookingStatus.CANCELLED if i == len(people) - 1 and rng.random() < 0.6 else BookingStatus.ATTENDED
                elif off == 0:
                    final = BookingStatus.ATTENDED if i == 0 else BookingStatus.PAID  # the guide has registered one visitor so far
                else:
                    final = BookingStatus.PAID
                b = Booking(
                    id=f"bk-{tid}-{i + 1}", account_id=v, listing_type=BookableType.TOUR, listing_id=tid, listing_title=title, units=units, guests=units,
                    window_start=start, window_end=tour.ends_at, total_amount=units * price, status=BookingStatus.PENDING_PAYMENT,
                    idempotency_key=f"seed-{tid}-{i + 1}", fingerprint="seed", created_at=created)
                changes: dict = {"paid_at": created + timedelta(minutes=5)}
                if final == BookingStatus.ATTENDED:
                    changes["attended_at"] = start
                if final == BookingStatus.CANCELLED:
                    changes.update(paid_at=None, cancelled_at=created + timedelta(days=1), cancelled_by=v, refund_amount=0)
                book(b, cap, final, **changes)

    for id_, gh, room, rooms, guests, v, off, nights in D.STAYS:
        house = r.guesthouses.get(gh)
        assert house, gh
        rt = next(x for x in house.room_types if x.id == room)
        arrival = ts(off, 14)
        created = arrival - timedelta(days=rng.randint(3, 40))
        b = Booking(id=f"bk-{id_}", account_id=v, listing_type=BookableType.GUESTHOUSE, listing_id=gh, listing_title=house.name, room_type_id=room,
                    units=rooms, guests=guests, window_start=arrival, window_end=arrival + timedelta(days=nights),
                    total_amount=rooms * nights * rt.price_per_night, status=BookingStatus.PENDING_PAYMENT,
                    idempotency_key=f"seed-{id_}", fingerprint="seed", created_at=created)
        book(b, rt.rooms_total, BookingStatus.ATTENDED, paid_at=created + timedelta(minutes=4), attended_at=arrival)

    # analytics: derived from the bookings and reviews, plus synthetic page views over the past year
    events: list[AnalyticsEvent] = []
    for b in bookings:
        if b.status != BookingStatus.CANCELLED:
            events += c.analytics.booking_events(b, +1, b.created_at)
        if b.status == BookingStatus.ATTENDED:
            events += c.analytics.attendance_events(b)
    tour_by_id = {t.id: t for t in tours}
    for b in bookings:
        if b.status != BookingStatus.ATTENDED or rng.random() < 0.25:
            continue
        tour = tour_by_id.get(b.listing_id)
        targets = ([(ReviewTarget.TOUR, tour.id), (ReviewTarget.GUIDE, tour.guide_id)] + [(ReviewTarget.SITE, s) for s in tour.site_ids]) if tour else [(ReviewTarget.GUESTHOUSE, b.listing_id)]
        for ttype, tid in targets:
            if rng.random() < 0.35:
                continue
            rating = rng.choices([5, 4, 3, 2, 1], [45, 30, 12, 9, 4])[0]
            mood = "POSITIVE" if rating >= 4 else "NEUTRAL" if rating == 3 else "NEGATIVE"
            lang, text = rng.choice(D.REVIEW_TEXT[mood])
            score = r.search.sentiment(text)  # deduced from the text, like a real review
            review = Review(id=f"rev_{b.id}_{ttype}_{tid}", booking_id=b.id, account_id=b.account_id, reviewer_name=vname[b.account_id],
                            target_type=ttype, target_id=tid, rating=rating, text=text, lang=lang, sentiment=label_of(score),
                            sentiment_score=score, created_at=b.window_end + timedelta(days=rng.randint(0, 5)))
            r.reviews.save(review)
            events += c.analytics.review_events(review, +1, review.created_at)
    targets = [(ListingType.SITE, s) for s in sites] + [(ListingType.TOUR, t.id) for t in tours] + [(ListingType.GUESTHOUSE, g[0]) for g in D.GUESTHOUSES]
    for ltype, lid in targets:
        popularity = rng.randint(2, 12)
        for _ in range(popularity * 6):
            events.append(AnalyticsEvent(listing_type=ltype, listing_id=lid, kind=MetricKind.VIEW,
                                         timestamp=now - timedelta(days=rng.randint(0, 360), hours=rng.randint(0, 23)), value=rng.randint(1, popularity)))
    r.analytics.record(events)
    c.ctx.invalidate()
    return {"cities": len(cities), "sites": len(sites), "tours": len(tours), "bookings": len(bookings), "analytics_events": len(events)}
