"""Loads realistic bilingual sample data into every configured database:
document store (everything), search index (sites, tours, guesthouses, guides, reviews, visitors) and analytics
(rebuilt from the bookings/reviews plus synthetic page views).

Run:  python -m app.seed           (from backend/)   Safe to run twice: it skips if already seeded.
      python -m app.seed --reset   wipes the document store first.
With the in-memory implementations use SEED_ON_START=true instead (a separate process would seed its own, forgotten, memory).
"""
from __future__ import annotations

import random
import sys
from datetime import timedelta

from ..container import Container, build_container
from ..controllers.analytics import AnalyticsEvent
from ..models.common import GeoPoint, LocalizedText
from ..models.entities import Account, Booking, City, Contact, GuestHouse, Review, RoomType, Site, Tour, TourSiteRef
from ..models.enums import BookingStatus, ListingType, MetricKind
from ..services import indexing
from ..services.base import CATALOG_PREFIX
from ..services.catalog.cities import city_ref
from ..services.catalog.tours import status_at
from . import data as D

COLLECTIONS = ["accounts", "cities", "sites", "guesthouses", "tours", "bookings", "reviews"]


def reset(c: Container) -> None:
    for col in COLLECTIONS:
        for doc in c.ctx.store.query(col):
            c.ctx.store.delete(col, doc["id"])
    c.ctx.cache.delete_prefix("")


def seed(c: Container, do_reset: bool = False, rng_seed: int = 7) -> dict[str, int]:
    if do_reset:
        reset(c)
    if c.ctx.store.get("cities", "city-jerusalem"):
        return {"skipped": 1}
    rng = random.Random(rng_seed)
    now = c.ctx.now()
    ts = lambda days, hour=9: (now + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)  # noqa: E731
    store = c.ctx.store
    put = lambda col, e: store.put(col, e.id, e.model_dump(mode="python"))  # noqa: E731

    # --- accounts
    for id_, role, name, email in D.ADMINS:
        put("accounts", Account(id=id_, role=role, name=name, email=email, languages=["ar", "en"]))
    for id_, name, email, langs, sites, bio in D.GUIDES:
        put("accounts", Account(id=id_, role="GUIDE", name=name, email=email, languages=langs, expertise_site_ids=sites, bio=bio,
                                services=[LocalizedText(ar="جولات مشي", en="Walking tours")],
                                photos=[{"url": f"https://images.example/guides/{id_}.jpg", "width": 800, "height": 800}]))
    for id_, name, email, locale, interests in D.VISITORS:
        put("accounts", Account(id=id_, role="VISITOR", name=name, email=email, languages=[locale], preferred_locale=locale, interests=interests))

    # --- catalogue (nearby places are embedded in a second pass, once every id exists)
    cities = {}
    for id_, name, region, lat, lng in D.CITIES:
        cities[id_] = City(id=id_, name=name, region=region, location=GeoPoint(lat=lat, lng=lng))
        put("cities", cities[id_])
    for id_, cid, lat, lng, name, desc in D.SITES:
        put("sites", Site(id=id_, name=name, description=desc, location=GeoPoint(lat=lat, lng=lng), city=city_ref(cities[cid]),
                          photos=[{"url": f"https://images.example/sites/{id_}.jpg", "width": 1600, "height": 900}]))
    for id_, cid, lat, lng, name, desc, services, contacts, rooms in D.GUESTHOUSES:
        put("guesthouses", GuestHouse(
            id=id_, name=name, description=desc, location=GeoPoint(lat=lat, lng=lng), city=city_ref(cities[cid]),
            services=services, contacts=[Contact(line_name=a, contact_method=b, contact_address=cc) for a, b, cc in contacts],
            room_types=[RoomType(id=r[0], name=r[1], persons_per_room=r[2], rooms_total=r[3], price_per_night=r[4]) for r in rooms],
            photos=[{"url": f"https://images.example/guesthouses/{id_}.jpg", "width": 1600, "height": 900}]))
    for id_, (site_ids, house_ids) in D.NEARBY.items():
        repo = c.sites.repo if id_.startswith("site-") else c.guesthouses.repo
        entity = repo.get(id_)
        entity.nearby_sites, entity.nearby_guesthouses = c.sites.refs.resolve(site_ids, house_ids, own_id=id_)
        repo.save(entity)
    sites = {s.id: s for s in c.sites.repo.query()}
    guides = {a["id"]: a for a in store.query("accounts") if a["role"] == "GUIDE"}

    # --- tours, bookings (attended / cancelled / paid), reviews
    visitors = [v[0] for v in D.VISITORS]
    vname = {v[0]: LocalizedText(**v[1]) for v in D.VISITORS}
    tours: list[Tour] = []
    bookings: list[Booking] = []
    for id_, gid, site_ids, title, desc, offsets, hours, cap, price in D.TOURS:
        for n, off in enumerate(offsets):
            tid = f"{id_}-{n + 1}" if len(offsets) > 1 else id_
            start = ts(off)
            tour = Tour(id=tid, title=title, description=desc, guide_id=gid, site_ids=site_ids, starts_at=start,
                        ends_at=start + timedelta(hours=hours), capacity=cap, price_per_person=price,
                        guide_name=guides[gid]["name"], sites=[TourSiteRef(id=s, name=sites[s].name) for s in site_ids],
                        photos=[{"url": f"https://images.example/tours/{id_}.jpg", "width": 1600, "height": 900}])
            tour.status = status_at(tour, now)
            tours.append(tour)
            put("tours", tour)
            people = rng.sample(visitors, rng.randint(3, min(6, len(visitors))))
            remaining = cap
            for i, v in enumerate(people):
                units = min(rng.randint(1, 3), remaining)  # never overbook the sample data
                if units <= 0:
                    break
                remaining -= units
                created = start - timedelta(days=rng.randint(2, 30), hours=rng.randint(0, 20))
                if off < 0:
                    status = BookingStatus.CANCELLED if i == len(people) - 1 and rng.random() < 0.6 else BookingStatus.ATTENDED
                    # keep the newest past tours with one paid-but-unmarked booking so the guide can mark attendance in a demo
                    if off >= -8 and i == 0:
                        status = BookingStatus.PAID
                else:
                    status = BookingStatus.PAID
                bookings.append(Booking(
                    id=f"bk-{tid}-{i + 1}", account_id=v, listing_type="TOUR", listing_id=tid, listing_title=title, units=units, guests=units,
                    window_start=start, window_end=tour.ends_at, total_amount=units * price, status=status,
                    idempotency_key=f"seed-{tid}-{i + 1}", fingerprint="seed", created_at=created,
                    paid_at=created + timedelta(minutes=5) if status != BookingStatus.CANCELLED else None,
                    attended_at=start if status == BookingStatus.ATTENDED else None,
                    cancelled_at=created + timedelta(days=1) if status == BookingStatus.CANCELLED else None,
                    cancelled_by=v if status == BookingStatus.CANCELLED else None,
                    refund_amount=units * price if status == BookingStatus.CANCELLED else None))
    for id_, gh, room, rooms, guests, v, off, nights in D.STAYS:
        house = c.guesthouses.repo.get(gh)
        price = next(r.price_per_night for r in house.room_types if r.id == room)
        arrival = ts(off, 14)
        created = arrival - timedelta(days=rng.randint(3, 40))
        bookings.append(Booking(
            id=f"bk-{id_}", account_id=v, listing_type="GUESTHOUSE", listing_id=gh, listing_title=house.name, room_type_id=room,
            units=rooms, guests=guests, window_start=arrival, window_end=arrival + timedelta(days=nights),
            total_amount=rooms * nights * price, status=BookingStatus.ATTENDED, idempotency_key=f"seed-{id_}", fingerprint="seed",
            created_at=created, paid_at=created + timedelta(minutes=4), attended_at=arrival))
    for b in bookings:
        put("bookings", b)

    reviews: list[Review] = []
    for b in bookings:
        if b.status != BookingStatus.ATTENDED or rng.random() < 0.25:
            continue
        if b.listing_type == "TOUR":
            tour = next(t for t in tours if t.id == b.listing_id)
            targets = [("TOUR", tour.id), ("GUIDE", tour.guide_id)] + [("SITE", s) for s in tour.site_ids]
        else:
            targets = [("GUESTHOUSE", b.listing_id)]
        for ttype, tid in targets:
            if rng.random() < 0.35:
                continue
            rating = rng.choices([5, 4, 3, 2, 1], [45, 30, 12, 9, 4])[0]
            mood = "POSITIVE" if rating >= 4 else "NEUTRAL" if rating == 3 else "NEGATIVE"
            lang, text = rng.choice(D.REVIEW_TEXT[mood])
            reviews.append(Review(id=f"rev_{b.id}_{ttype}_{tid}", booking_id=b.id, account_id=b.account_id,
                                  reviewer_name=vname[b.account_id], target_type=ttype, target_id=tid, rating=rating,
                                  sentiment=c.ctx.sentiment(text),  # deduced from the text, like a real review
                                  text=text, lang=lang, created_at=b.window_end + timedelta(days=rng.randint(0, 5))))
    for r in reviews:
        put("reviews", r)

    # --- search index
    c.ctx.index(
        [indexing.site_doc(s) for s in sites.values()] + [indexing.tour_doc(t) for t in tours]
        + [indexing.guesthouse_doc(g) for g in c.guesthouses.repo.query()]
        + [indexing.guide_doc(Account.model_validate(a)) for a in guides.values()]
        + [indexing.review_doc(r) for r in reviews]
    )
    for v in visitors:
        c.accounts.reindex(c.accounts.get(v))

    # --- analytics (derived data + synthetic page views over the past year)
    n_events = rebuild_analytics(c)
    views = []
    targets = [(ListingType.SITE, s) for s in sites] + [(ListingType.TOUR, t.id) for t in tours] + [(ListingType.GUESTHOUSE, g[0]) for g in D.GUESTHOUSES]
    for ltype, lid in targets:
        popularity = rng.randint(2, 12)
        for _ in range(popularity * 6):
            views.append(AnalyticsEvent(listing_type=ltype, listing_id=lid, kind=MetricKind.VIEW,
                                        timestamp=now - timedelta(days=rng.randint(0, 360), hours=rng.randint(0, 23)),
                                        value=rng.randint(1, popularity)))
    c.ctx.analytics.record(views)
    c.ctx.cache.delete_prefix(CATALOG_PREFIX)
    return {"cities": len(cities), "sites": len(sites), "guesthouses": len(D.GUESTHOUSES), "accounts": len(D.ADMINS) + len(D.GUIDES) + len(D.VISITORS),
            "tours": len(tours), "bookings": len(bookings), "reviews": len(reviews), "analytics_events": n_events + len(views)}


def rebuild_analytics(c: Container) -> int:
    """Re-derive booking/attendance/review events from the document store. Also the repair tool if the
    analytics database ever misses writes. (Page views cannot be rebuilt; they only exist in analytics.)"""
    events: list[AnalyticsEvent] = []
    svc = c.analytics
    for doc in c.ctx.store.query("bookings"):
        b = Booking.model_validate(doc)
        site_ids = svc.site_ids_of(b)
        if b.status in (BookingStatus.PENDING_PAYMENT, BookingStatus.PAID, BookingStatus.ATTENDED):
            events += svc.booking_events(b, site_ids, +1, b.created_at)
        if b.status == BookingStatus.ATTENDED:
            events += svc.attendance_events(b, site_ids)
    for doc in c.ctx.store.query("reviews"):
        r = Review.model_validate(doc)
        events += svc.review_events(r, +1, r.created_at)
    c.ctx.analytics.record(events)
    return len(events)


if __name__ == "__main__":
    container = build_container()
    print(seed(container, do_reset="--reset" in sys.argv))
