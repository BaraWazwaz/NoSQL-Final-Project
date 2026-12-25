"""Mock repositories: everything in memory, one lock. They are the reference behaviour, they back the tests,
and main.py uses them until the real ones exist. Data is lost on restart."""
from __future__ import annotations

import statistics
import threading
import time
from datetime import datetime, timezone

from ..errors import CapacityExceeded, DuplicateBooking, IdempotencyKeyReused, InvalidTransition, NotFound
from ..models.entities import Booking
from ..models.enums import BookingStatus, MetricKind, Role, Sentiment
from . import abstract as A

_lock = threading.RLock()


def _page(rows: list, limit: int, offset: int) -> list:
    return [r.model_copy(deep=True) for r in rows[offset:offset + limit]]


class _Store:
    """id -> entity, copied on the way in and out so callers cannot mutate stored data."""

    def __init__(self):
        self.rows: dict[str, object] = {}

    def get(self, id):
        row = self.rows.get(id)
        return row.model_copy(deep=True) if row else None

    def get_many(self, ids):
        return [r.model_copy(deep=True) for i in ids if (r := self.rows.get(i))]

    def save(self, entity):
        with _lock:
            self.rows[entity.id] = entity.model_copy(deep=True)

    def delete(self, id):
        with _lock:
            self.rows.pop(id, None)

    def all(self):
        return sorted(self.rows.values(), key=lambda r: r.id)


class MockAccountRepository(_Store, A.AccountRepository):
    def get_by_email(self, email):
        return next((a.model_copy(deep=True) for a in self.rows.values() if a.email == email), None)

    def list(self, role, limit, offset):
        return _page([a for a in self.all() if role is None or a.role == role], limit, offset)

    def list_guides(self, site_id, name, limit, offset):
        rows = [a for a in self.all() if a.role == Role.GUIDE and (not site_id or site_id in a.expertise_site_ids)
                and (not name or a.name.contains(name))]
        return _page(rows, limit, offset)

    def remove_site_expertise(self, site_id):
        with _lock:
            for a in self.rows.values():
                a.expertise_site_ids = [s for s in a.expertise_site_ids if s != site_id]


class MockCityRepository(_Store, A.CityRepository):
    def list(self, limit, offset):
        return _page(self.all(), limit, offset)


class _Place(_Store):
    """Sites and guesthouses share their queries."""

    def list(self, city_id, sort_name_in, limit, offset):
        rows = [r for r in self.all() if not city_id or r.city.id == city_id]
        if sort_name_in:
            rows.sort(key=lambda r: (r.name.pick(sort_name_in).casefold(), r.id))
        return _page(rows, limit, offset)

    def in_city(self, city_id):
        return [r.model_copy(deep=True) for r in self.all() if r.city.id == city_id]

    def with_nearby_site(self, site_id):
        return [r.model_copy(deep=True) for r in self.all() if any(n.id == site_id for n in r.nearby_sites)]

    def with_nearby_guesthouse(self, guesthouse_id):
        return [r.model_copy(deep=True) for r in self.all() if any(n.id == guesthouse_id for n in r.nearby_guesthouses)]


class MockSiteRepository(_Place, A.SiteRepository):
    pass


class MockGuestHouseRepository(_Place, A.GuestHouseRepository):
    pass


class MockTourRepository(_Store, A.TourRepository):
    def list(self, site_id, guide_id, statuses, name, newest_first, limit, offset):
        rows = [t for t in self.all() if (not site_id or site_id in t.site_ids) and (not guide_id or t.guide_id == guide_id)
                and (statuses is None or t.status in statuses) and (not name or t.title.contains(name))]
        rows.sort(key=lambda t: t.starts_at, reverse=newest_first)
        return _page(rows, limit, offset)

    def with_site(self, site_id):
        return [t.model_copy(deep=True) for t in self.all() if site_id in t.site_ids]


class MockBookingRepository(_Store, A.BookingRepository):
    def list(self, *, account_id, listing_id, listing_types, statuses, name, min_price, max_price, starts_from, starts_to,
             sort, lang, limit, offset):
        rows = [b for b in self.all()
                if (not account_id or b.account_id == account_id) and (not listing_id or b.listing_id == listing_id)
                and (listing_types is None or b.listing_type in listing_types) and (statuses is None or b.status in statuses)
                and (not name or b.listing_title.contains(name))
                and (min_price is None or b.total_amount >= min_price) and (max_price is None or b.total_amount <= max_price)
                and (not starts_from or b.window_start >= starts_from) and (not starts_to or b.window_start <= starts_to)]
        if sort == "name":
            rows.sort(key=lambda b: (b.listing_title.pick(lang).casefold(), b.id))
        else:
            rows.sort(key=lambda b: b.created_at, reverse=sort == "newest")
        return _page(rows, limit, offset)

    def active_for_listing(self, listing_id):
        return [b.model_copy(deep=True) for b in self.all() if b.listing_id == listing_id and b.status in
                (BookingStatus.PENDING_PAYMENT, BookingStatus.PAID, BookingStatus.ATTENDED)]

    def exists_for_listing(self, listing_id):
        return any(b.listing_id == listing_id for b in self.rows.values())

    @staticmethod
    def _same(a, b):
        return (a.listing_type, a.listing_id, a.room_type_id) == (b.listing_type, b.listing_id, b.room_type_id)

    def _occupied(self, probe, now):
        return sum(o.units for o in self.rows.values() if self._same(probe, o) and A.holds_capacity(o, now)
                   and A.overlaps(probe.window_start, probe.window_end, o.window_start, o.window_end))

    def reserve(self, booking, capacity, now):
        with _lock:
            for o in self.rows.values():
                if o.account_id == booking.account_id and o.idempotency_key == booking.idempotency_key:
                    if o.fingerprint == booking.fingerprint:
                        return o.model_copy(deep=True), True
                    raise IdempotencyKeyReused("This Idempotency-Key was already used with a different request")
            for o in self.rows.values():
                if (o.account_id == booking.account_id and self._same(booking, o) and A.holds_capacity(o, now)
                        and A.overlaps(booking.window_start, booking.window_end, o.window_start, o.window_end)):
                    raise DuplicateBooking("You already have an active booking for this listing", booking_id=o.id)
            left = max(capacity - self._occupied(booking, now), 0)
            if booking.units > left:
                raise CapacityExceeded(f"Only {left} left", available=left)
            self.rows[booking.id] = booking.model_copy(deep=True)
            return booking.model_copy(deep=True), False

    def transition(self, booking_id, expected, changes):
        with _lock:
            b = self.rows.get(booking_id)
            if b is None:
                raise NotFound("Booking not found")
            if b.status not in expected:
                raise InvalidTransition(f"Booking is {b.status}", status=b.status)
            self.rows[booking_id] = Booking.model_validate({**b.model_dump(), **changes})
            return self.rows[booking_id].model_copy(deep=True)

    def expire_due(self, now):
        with _lock:
            changed = []
            for b in self.rows.values():
                if b.status == BookingStatus.PENDING_PAYMENT and b.expires_at <= now:
                    b.status, b.cancelled_at = BookingStatus.EXPIRED, now
                    changed.append(b.model_copy(deep=True))
            return changed

    def occupied_units(self, listing_type, listing_id, room_type_id, start, end, now):
        probe = Booking.model_construct(listing_type=listing_type, listing_id=listing_id, room_type_id=room_type_id,
                                        window_start=start, window_end=end)
        with _lock:
            return self._occupied(probe, now)


class MockReviewRepository(_Store, A.ReviewRepository):
    def list(self, target_type, target_id, sentiment, sort, limit, offset):
        rows = [r for r in self.all() if (not target_type or r.target_type == target_type) and (not target_id or r.target_id == target_id)
                and (not sentiment or r.sentiment == sentiment)]
        if sort in ("positive", "negative"):
            rows.sort(key=lambda r: (r.sentiment_score, r.rating, r.created_at), reverse=sort == "positive")
        else:
            rows.sort(key=lambda r: r.created_at, reverse=sort == "newest")
        return _page(rows, limit, offset)

    def rating_summary(self, target_type, target_id):
        xs = [r.rating for r in self.rows.values() if r.target_type == target_type and r.target_id == target_id]
        return len(xs), (round(sum(xs) / len(xs), 2) if xs else None)

    def rating_ranking(self, target_type, limit, offset):
        groups: dict[str, list[int]] = {}
        for r in self.rows.values():
            if r.target_type == target_type:
                groups.setdefault(r.target_id, []).append(r.rating)
        rows = [A.RatingRow(target_id=k, count=len(v), average=round(sum(v) / len(v), 2)) for k, v in groups.items()]
        rows.sort(key=lambda r: (-r.average, -r.count, r.target_id))
        return rows[offset:offset + limit]


class MockCacheRepository(A.CacheRepository):
    def __init__(self):
        self.data: dict[str, tuple[object, float]] = {}

    def get(self, key):
        item = self.data.get(key)
        if item and item[1] > time.monotonic():
            return item[0]
        self.data.pop(key, None)
        return None

    def set(self, key, value, ttl_seconds):
        self.data[key] = (value, time.monotonic() + ttl_seconds)

    def delete_prefix(self, prefix):
        for k in [k for k in self.data if k.startswith(prefix)]:
            del self.data[k]


def _bucket(t: datetime, bucket: str) -> datetime:
    t = t.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    return t if bucket == "day" else t.replace(day=1)


class MockAnalyticsRepository(A.AnalyticsRepository):
    def __init__(self):
        self.events: list[A.AnalyticsEvent] = []

    def record(self, events):
        self.events.extend(events)

    def _select(self, listing_type=None, listing_id=None, kind=None, start=None, end=None):
        return [e for e in self.events if (not listing_type or e.listing_type == listing_type) and (not listing_id or e.listing_id == listing_id)
                and (not kind or e.kind == kind) and (not start or e.timestamp >= start) and (not end or e.timestamp < end)]

    def totals(self, listing_type, listing_id, start, end):
        out = {k.value: 0 for k in MetricKind}
        for e in self._select(listing_type, listing_id, None, start, end):
            out[e.kind] += e.value
        return out

    def timeseries(self, listing_type, listing_id, kind, bucket, start, end):
        sums: dict[datetime, int] = {}
        for e in self._select(listing_type, listing_id, kind, start, end):
            sums[_bucket(e.timestamp, bucket)] = sums.get(_bucket(e.timestamp, bucket), 0) + e.value
        return [A.SeriesPoint(t=t, value=v) for t, v in sorted(sums.items())]

    def top(self, listing_type, kind, start, end, limit, offset):
        sums: dict[str, int] = {}
        for e in self._select(listing_type, None, kind, start, end):
            sums[e.listing_id] = sums.get(e.listing_id, 0) + e.value
        ranked = sorted(((i, v) for i, v in sums.items() if v > 0), key=lambda x: (-x[1], x[0]))
        return [A.TopEntry(listing_id=i, value=v) for i, v in ranked[offset:offset + limit]]

    def distribution(self, kind, by, listing_type, start, end):
        out = {str(k): 0 for k in (range(1, 13) if by == "month" else range(7))}
        for e in self._select(listing_type, None, kind, start, end):
            t = e.timestamp.astimezone(timezone.utc)
            out[str(t.month if by == "month" else t.weekday())] += e.value
        return out

    def lead_times(self, listing_type, listing_id):
        xs = [e.lead_time_hours for e in self._select(listing_type, listing_id, MetricKind.ATTENDANCE) if e.lead_time_hours is not None]
        if not xs:
            return A.LeadTimeStats()
        return A.LeadTimeStats(count=len(xs), mean_hours=round(statistics.fmean(xs), 2), median_hours=round(statistics.median(xs), 2),
                               min_hours=round(min(xs), 2), max_hours=round(max(xs), 2))


_POSITIVE = {"wonderful", "beautiful", "loved", "worth", "stunning", "warm", "great", "amazing", "good", "excellent", "rich",
             "recommend", "perfect", "lovely", "ممتاز", "رائعة", "رائع", "أجمل", "أنصح", "شغف", "بشغف", "ساحر", "جميل", "جيد", "مميز", "عظيم"}
_NEGATIVE = {"terrible", "awful", "worst", "crowded", "late", "thin", "rushed", "bad", "dirty", "rude", "boring", "disappointing", "poor", "expensive",
             "مزدحم", "مزدحما", "تأخر", "سيئ", "قصيرا", "مخيب", "غالي", "كافية"}
_NEGATIONS = {"not", "never", "no", "لم", "ليس", "غير"}


class MockSearchRepository(A.SearchRepository):
    """Word overlap instead of embeddings; sentiment from a small word list."""

    def __init__(self):
        self.docs: dict[tuple[str, str], set[str]] = {}

    @staticmethod
    def _words(text: str) -> list[str]:
        import re
        return [w.lower() for w in re.findall(r"\w+", text)]

    def index(self, kind, id, text):
        self.docs[(kind, id)] = {w for w in self._words(" ".join(text.values())) if len(w) > 1}

    def delete(self, kind, id):
        self.docs.pop((kind, id), None)

    def search(self, kind, query, limit, offset):
        q = {w for w in self._words(query) if len(w) > 1}
        scored = [(len(q & words) / (len(q | words) ** 0.5 * len(q) ** 0.5), id) for (k, id), words in self.docs.items()
                  if k == kind and q & words]
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [id for _, id in scored[offset:offset + limit]]

    def sentiment(self, text):
        words, score = self._words(text), 0
        for i, w in enumerate(words):
            sign = 1 if w in _POSITIVE else -1 if w in _NEGATIVE else 0
            score += -sign if sign and i and words[i - 1] in _NEGATIONS else sign
        return Sentiment.POSITIVE if score > 0 else Sentiment.NEGATIVE if score < 0 else Sentiment.NEUTRAL


def mock_repositories() -> A.Repositories:
    return A.Repositories(
        accounts=MockAccountRepository(), cities=MockCityRepository(), sites=MockSiteRepository(),
        guesthouses=MockGuestHouseRepository(), tours=MockTourRepository(), bookings=MockBookingRepository(),
        reviews=MockReviewRepository(), cache=MockCacheRepository(), analytics=MockAnalyticsRepository(),
        search=MockSearchRepository(),
    )
