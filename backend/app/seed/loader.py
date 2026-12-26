"""Sample data, written through the repositories (so it works on the mock ones and on the real ones alike).

Runs on start when SEED_ON_START=true (the mock repositories forget everything on restart).
Tours dated in the past are COMPLETED, the one at offset 0 is RUNNING, the future ones SCHEDULED.
"""
from __future__ import annotations

import random
from datetime import timedelta

from ..container import Container
from ..models.common import GeoPoint, PhotoMeta
from ..models.entities import Booking, Contact, Guide, GuestHouse, Review, Room, Site, Tour, Visitor
from ..models.enums import BookingStatus, ContactMethod, ListingType, MetricKind, ReviewTarget, SearchKind, TourStatus
from ..repositories.abstract import AnalyticsEvent
from ..services.base import night_range
from ..services.references import guide_ref, listing_ref, nearby_ref, site_ref, visitor_ref
from ..services.reviews import label_of
from ..services.sites import index_text
from . import data as D


LINES = {"Reception": "الاستقبال", "Bookings": "الحجوزات", "WhatsApp": "واتساب"}


def photo(kind: str, id: str) -> PhotoMeta:
    return PhotoMeta(url=f"https://images.example/{kind}/{id}.jpg", width=1600, height=900)


def index_places(c: Container) -> None:
    """Puts every stored place in the search index (again)."""
    r = c.ctx.r
    for s in r.sites.list(None, None, 1000, 0):
        r.search.index(SearchKind.SITE, s.id, index_text(s))
    for g in r.guesthouses.list(None, None, 1000, 0):
        r.search.index(SearchKind.GUESTHOUSE, g.id, index_text(g))


def seed(c: Container, rng_seed: int = 7) -> dict[str, int]:
    """Writes the shared sample dataset (app/seed/data.py) through the repositories; when it is already there, only the search index is renewed."""
    r = c.ctx.r
    if r.sites.get("site-old-city-jerusalem"):
        index_places(c)
        return {"skipped": 1}
    rng = random.Random(rng_seed)
    now = c.ctx.now()
    ts = lambda days, hour=9: (now + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)  # noqa: E731

    # places first: everything else embeds copies of them
    for id_, city, lat, lng, name, desc in D.SITES:
        r.sites.save(Site(id=id_, name=name, description=desc, location=GeoPoint(lat=lat, lng=lng), city=D.CITIES[city], photos=[photo("sites", id_)]))
    free = night_range((now + timedelta(days=1)).date(), (now + timedelta(days=240)).date())  # rooms are free from tomorrow on
    for id_, city, lat, lng, name, desc, services, contacts, kinds in D.GUESTHOUSES:
        rooms = [Room(id=f"{id_}-{k[0]}-{n}", name=L2(k[1], n), description=k[1], persons_per_room=k[2], price_per_night=k[4], available_dates=list(free),
                      photos=[photo("rooms", f"{id_}-{k[0]}")]) for k in kinds for n in range(1, k[3] + 1)]
        r.guesthouses.save(GuestHouse(id=id_, name=name, description=desc, location=GeoPoint(lat=lat, lng=lng), city=D.CITIES[city], services=services,
                                      contacts=[Contact(line_name=D.L(LINES[ln], ln), contact_method=ContactMethod(m.upper()), contact_address=a) for ln, m, a in contacts],
                                      rooms=rooms, photos=[photo("guesthouses", id_)]))
    for id_, (site_ids, house_ids) in D.NEARBY.items():  # second pass: every id exists now
        place = r.sites.get(id_) or r.guesthouses.get(id_)
        assert place, id_
        place.nearby_sites = [nearby_ref(s) for s in r.sites.get_many(site_ids)]
        place.nearby_guesthouses = [nearby_ref(g) for g in r.guesthouses.get_many(house_ids)]
        (r.sites if isinstance(place, Site) else r.guesthouses).save(place)  # type: ignore[arg-type]
    sites = {s.id: s for s in r.sites.list(None, None, 1000, 0)}

    guides: dict[str, Guide] = {}
    for id_, name, email, _langs, expertise, bio in D.GUIDES:
        guides[id_] = Guide(id=id_, name=name, email=email, bio=bio, pfp=photo("people", id_), expertise=[site_ref(sites[s]) for s in expertise])
        r.accounts.save(guides[id_])
    visitors: dict[str, Visitor] = {}
    for id_, name, email, _locale, interests in D.VISITORS:
        visitors[id_] = Visitor(id=id_, name=name, email=email, pfp=photo("people", id_), interests=interests)
        r.accounts.save(visitors[id_])

    tours: list[Tour] = []
    bookings: list[Booking] = []
    for id_, gid, site_ids, title, desc, offsets, hours, cap, price in D.TOURS:
        for n, off in enumerate(offsets):
            tid = f"{id_}-{n + 1}" if len(offsets) > 1 else id_
            start = ts(off)
            status = TourStatus.COMPLETED if off < 0 else TourStatus.RUNNING if off == 0 else TourStatus.SCHEDULED
            tour = Tour(id=tid, title=title, description=desc, guide=guide_ref(guides[gid]), sites=[site_ref(sites[s]) for s in site_ids], starts_at=start,
                        ends_at=start + timedelta(hours=hours), capacity=cap, price_per_person=price, status=status, photos=[photo("tours", id_)])
            people = rng.sample(list(visitors), rng.randint(3, min(6, cap, len(visitors))))
            for i, v in enumerate(people):  # one booking is one seat
                created = start - timedelta(days=rng.randint(2, 30), hours=rng.randint(0, 20))
                if off < 0:
                    final = BookingStatus.CANCELLED if i == len(people) - 1 and rng.random() < 0.6 else BookingStatus.ATTENDED
                elif off == 0:
                    final = BookingStatus.ATTENDED if i == 0 else BookingStatus.PAID  # the guide has registered one visitor so far
                else:
                    final = BookingStatus.PAID
                b = Booking(id=f"bk-{tid}-{i + 1}", status=final, visitor=visitor_ref(visitors[v]), listing=listing_ref(tour), window_start=start,
                            window_end=tour.ends_at, total_invoice_ils=price, created_at=created, paid_at=created + timedelta(minutes=5))
                if final == BookingStatus.ATTENDED:
                    b.attended_at = start
                if final == BookingStatus.CANCELLED:
                    b.paid_at, b.cancelled_at, b.cancelled_by, b.refund_amount = None, created + timedelta(days=1), v, 0
                else:
                    tour.participants.append(visitor_ref(visitors[v]))
                bookings.append(b)
            tours.append(tour)
            r.tours.save(tour)

    for id_, gh, room_kind, _rooms, _guests, v, off, nights in D.STAYS:  # past stays: their nights are not in available_dates any more
        house = r.guesthouses.get(gh)
        assert house, gh
        room = next(x for x in house.rooms if x.id.startswith(f"{gh}-{room_kind}-"))
        arrival = ts(off, 14)
        created = arrival - timedelta(days=rng.randint(3, 40))
        bookings.append(Booking(id=f"bk-{id_}", status=BookingStatus.ATTENDED, visitor=visitor_ref(visitors[v]), listing=listing_ref(house, room.id),
                                window_start=arrival, window_end=arrival + timedelta(days=nights), total_invoice_ils=nights * room.price_per_night,
                                created_at=created, paid_at=created + timedelta(minutes=4), attended_at=arrival))
    for b in bookings:
        r.bookings.save(b)

    # reviews and analytics, derived from the bookings, plus synthetic page views over the past year
    events: list[AnalyticsEvent] = []
    reviews: list[Review] = []
    for b in bookings:
        if b.status != BookingStatus.CANCELLED:
            events += c.analytics.booking_events(b, +1, b.created_at)
        if b.status == BookingStatus.ATTENDED:
            events += c.analytics.attendance_events(b)
    tour_by_id = {t.id: t for t in tours}
    for b in bookings:
        if b.status != BookingStatus.ATTENDED or rng.random() < 0.25:
            continue
        tour = tour_by_id.get(b.listing.id)
        targets = ([(ReviewTarget.TOUR, tour.id), (ReviewTarget.GUIDE, tour.guide.id)] + [(ReviewTarget.SITE, s.id) for s in tour.sites]) if tour else [(ReviewTarget.GUESTHOUSE, b.listing.id)]
        for ttype, target in targets:
            if rng.random() < 0.35:
                continue
            rating = rng.choices([5, 4, 3, 2, 1], [45, 30, 12, 9, 4])[0]
            mood = "POSITIVE" if rating >= 4 else "NEUTRAL" if rating == 3 else "NEGATIVE"
            lang, text = rng.choice(D.REVIEW_TEXT[mood])
            score = r.search.sentiment(text)  # deduced from the text, like a real review
            review = Review(id=f"rev_{b.id}_{ttype}_{target}", booking_id=b.id, commentor=b.visitor, target_type=ttype, target_id=target, rating=rating,
                            text=text, lang=lang, sentiment=label_of(score), sentiment_score=score, created_at=b.window_end + timedelta(days=rng.randint(0, 5)))
            r.reviews.save(review)
            reviews.append(review)
            events += c.analytics.review_events(review, +1, review.created_at)
    listings = [(ListingType.SITE, s) for s in sites] + [(ListingType.TOUR, t.id) for t in tours] + [(ListingType.GUESTHOUSE, g[0]) for g in D.GUESTHOUSES]
    for ltype, lid in listings:
        popularity = rng.randint(2, 12)
        for _ in range(popularity * 6):
            events.append(AnalyticsEvent(listing_type=ltype, listing_id=lid, kind=MetricKind.VIEW,
                                         timestamp=now - timedelta(days=rng.randint(0, 360), hours=rng.randint(0, 23)), value=rng.randint(1, popularity)))
    if any(r.analytics.distribution(MetricKind.VIEW, "month", None, None, None).values()):
        events = []  # InfluxDB kept them from an earlier start while the mock documents were forgotten: do not count everything twice
    c.analytics.record(events)

    # last: search index and the `referenced_at` lists, now that every document is saved
    index_places(c)
    for collection, docs in (("sites", r.sites.list(None, None, 1000, 0)), ("guesthouses", r.guesthouses.list(None, None, 1000, 0)), ("accounts", list(guides.values())),
                             ("tours", tours), ("bookings", bookings), ("reviews", reviews)):
        for doc in docs:
            c.refs.register(collection, doc)
    return {"sites": len(sites), "tours": len(tours), "bookings": len(bookings), "reviews": len(reviews), "analytics_events": len(events)}


def L2(name, n: int):
    """`Double room` + 3 -> `Double room 3`, in both languages."""
    return D.L(f"{name.ar} {n}", f"{name.en} {n}")
