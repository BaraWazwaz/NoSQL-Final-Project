"""The contracts. One abstract repository per collection, plus cache, analytics and search.

Teammates: derive the class you own, implement every method, and put your instance into `Repositories`
(see main.py). `app/repositories/mock.py` is the reference behaviour; `tests/contract/` checks yours against it.

Conventions
* Entities in, entities out (pydantic models from app/models). Datetimes are timezone-aware UTC.
* `limit` / `offset` are always honoured by the database. Without an explicit sort the order must still be
  stable between calls (Firestore: by document id), because pagination relies on it.
* When your database is unreachable raise `app.errors.RepositoryUnavailable("<database name>")`.
* Name matching ("name" filters) is case-insensitive "contains" in either language; if the database can only
  do prefixes, do the best it allows and say so in your class docstring.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from ..models.common import Lang
from ..models.entities import Account, Booking, City, GuestHouse, Review, Site, Tour
from ..models.enums import BookingStatus, ListingType, MetricKind, ReviewTarget, Role, SearchKind, Sentiment, TourStatus

# =============================================================== entity repositories


class AccountRepository(ABC):
    """Firestore: `accounts`."""

    @abstractmethod
    def get(self, id: str) -> Account | None: ...

    @abstractmethod
    def get_by_email(self, email: str) -> Account | None: ...

    @abstractmethod
    def save(self, account: Account, /) -> None:
        """Create or replace."""

    @abstractmethod
    def list(self, role: Role | None, limit: int, offset: int) -> list[Account]: ...

    @abstractmethod
    def list_guides(self, site_id: str | None, name: str | None, limit: int, offset: int) -> list[Account]:
        """Accounts with role GUIDE; `site_id` keeps those whose expertise_site_ids contains it."""

    @abstractmethod
    def remove_site_expertise(self, site_id: str) -> None:
        """A site was deleted: remove it from every guide's expertise_site_ids."""


class CityRepository(ABC):
    """Firestore: `cities`."""

    @abstractmethod
    def get(self, id: str) -> City | None: ...

    @abstractmethod
    def save(self, city: City, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list(self, limit: int, offset: int) -> list[City]: ...


class SiteRepository(ABC):
    """Firestore: `sites`. Sites embed their city and two arrays of nearby places."""

    @abstractmethod
    def get(self, id: str) -> Site | None: ...

    @abstractmethod
    def get_many(self, ids: list[str]) -> list[Site]:
        """In the order of `ids`; unknown ids are skipped."""

    @abstractmethod
    def save(self, site: Site, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> list[Site]:
        """`city` matches the embedded city's name (either language, case-insensitive "contains").
        `sort_name_in="en"` sorts by the English name ascending, "ar" by the Arabic one; None: by id."""

    @abstractmethod
    def in_city(self, city_id: str) -> list[Site]:
        """All sites embedding this city (not paginated: used to keep the embedded copy in sync)."""

    @abstractmethod
    def with_nearby_site(self, site_id: str) -> list[Site]:
        """All sites whose `nearby_sites` embeds this site."""

    @abstractmethod
    def with_nearby_guesthouse(self, guesthouse_id: str) -> list[Site]:
        """All sites whose `nearby_guesthouses` embeds this guesthouse."""


class GuestHouseRepository(ABC):
    """Firestore: `guesthouses`. Same embedding as sites."""

    @abstractmethod
    def get(self, id: str) -> GuestHouse | None: ...

    @abstractmethod
    def get_many(self, ids: list[str]) -> list[GuestHouse]: ...

    @abstractmethod
    def save(self, guesthouse: GuestHouse, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> list[GuestHouse]:
        """Same as the site list."""

    @abstractmethod
    def in_city(self, city_id: str) -> list[GuestHouse]: ...

    @abstractmethod
    def with_nearby_site(self, site_id: str) -> list[GuestHouse]: ...

    @abstractmethod
    def with_nearby_guesthouse(self, guesthouse_id: str) -> list[GuestHouse]: ...


class TourRepository(ABC):
    """Firestore: `tours`."""

    @abstractmethod
    def get(self, id: str) -> Tour | None: ...

    @abstractmethod
    def save(self, tour: Tour, /) -> None: ...

    @abstractmethod
    def list(
        self,
        site_id: str | None,
        guide_id: str | None,
        statuses: Collection[TourStatus] | None,
        name: str | None,
        newest_first: bool,
        limit: int,
        offset: int,
    ) -> list[Tour]:
        """Filters are ANDed; `site_id` matches tours whose site_ids contains it. Sorted by starts_at."""

    @abstractmethod
    def with_site(self, site_id: str) -> list[Tour]:
        """All tours featuring this site (not paginated)."""


class BookingRepository(ABC):
    """Firestore: `bookings`. The last four methods are the reason this is more than CRUD: they must be atomic."""

    @abstractmethod
    def get(self, id: str) -> Booking | None: ...

    @abstractmethod
    def list(
        self,
        *,
        account_id: str | None,
        listing_id: str | None,
        listing_types: Collection[str] | None,
        statuses: Collection[BookingStatus] | None,
        name: str | None,
        min_price: int | None,
        max_price: int | None,
        starts_from: datetime | None,
        starts_to: datetime | None,
        sort: Literal["newest", "oldest", "name"],
        lang: Lang,
        limit: int,
        offset: int,
    ) -> list[Booking]:
        """Filters are ANDed. `name` matches listing_title; `min_price`/`max_price` bound total_amount;
        `starts_from/to` bound window_start; "newest" is by created_at; "name" sorts listing_title in `lang`."""

    @abstractmethod
    def active_for_listing(self, listing_id: str) -> list[Booking]:
        """PENDING_PAYMENT, PAID and ATTENDED bookings of one listing (not paginated)."""

    @abstractmethod
    def exists_for_listing(self, listing_id: str) -> bool: ...

    @abstractmethod
    def reserve(self, booking: Booking, capacity: int, now: datetime) -> tuple[Booking, bool]:
        """Insert `booking`, atomically (one transaction), or refuse. In order:
        1. IDEMPOTENCY: a booking with the same (account_id, idempotency_key) exists: same `fingerprint`
           -> return (existing, True); different -> raise IdempotencyKeyReused.
        2. DUPLICATE: the same account already has a capacity-holding booking on the same
           (listing_type, listing_id, room_type_id) whose window overlaps -> raise DuplicateBooking.
        3. CAPACITY: sum of `units` of capacity-holding, overlapping bookings on the same
           (listing_type, listing_id, room_type_id) + booking.units > capacity -> raise CapacityExceeded(available=...).
        4. Insert; return (booking, False).
        "Capacity-holding" = PAID or ATTENDED, or PENDING_PAYMENT with expires_at > now.
        "Overlap" = a.start < b.end and b.start < a.end. Use `holds_capacity` and `overlaps` below."""

    @abstractmethod
    def transition(self, booking_id: str, expected: Collection[BookingStatus], changes: dict) -> Booking:
        """Compare-and-set: if the status is in `expected` apply `changes` (a partial dict that includes the new
        "status") and return the booking; NotFound if missing, InvalidTransition if the status is not expected."""

    @abstractmethod
    def expire_due(self, now: datetime) -> list[Booking]:
        """PENDING_PAYMENT with expires_at <= now become EXPIRED (cancelled_at = now). Return those that changed."""

    @abstractmethod
    def occupied_units(
        self, listing_type: str, listing_id: str, room_type_id: str | None, start: datetime, end: datetime, now: datetime
    ) -> int:
        """Sum of `units` of capacity-holding bookings overlapping [start, end) (read only)."""


def holds_capacity(b: Booking, now: datetime) -> bool:
    return b.status in (BookingStatus.PAID, BookingStatus.ATTENDED) or (
        b.status == BookingStatus.PENDING_PAYMENT and b.expires_at is not None and b.expires_at > now
    )


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


class RatingRow(BaseModel):
    target_id: str
    count: int
    average: float


class ReviewRepository(ABC):
    """Firestore: `reviews`."""

    @abstractmethod
    def get(self, id: str) -> Review | None: ...

    @abstractmethod
    def save(self, review: Review, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list(
        self,
        target_type: ReviewTarget | None,
        target_id: str | None,
        sentiment: Sentiment | None,
        sort: Literal["newest", "oldest", "positive", "negative"],
        limit: int,
        offset: int,
    ) -> list[Review]:
        """"newest/oldest" by created_at; "positive" by sentiment_score descending then rating descending, "negative" the reverse."""

    @abstractmethod
    def rating_summary(self, target_type: ReviewTarget, target_id: str) -> tuple[int, float | None]:
        """(number of reviews, average rating or None)."""

    @abstractmethod
    def rating_ranking(self, target_type: ReviewTarget, limit: int, offset: int) -> list[RatingRow]:
        """Average rating per target of one type, best first (ties: more reviews first, then id)."""


# ================================================================= other databases


class CacheRepository(ABC):
    """Redis. Values are JSON-compatible; a miss returns None. The backend wraps this in CircuitBreakerCache, so
    you may simply let connection errors propagate."""

    @abstractmethod
    def get(self, key: str) -> object | None: ...

    @abstractmethod
    def set(self, key: str, value: object, ttl_seconds: int) -> None: ...

    @abstractmethod
    def delete_prefix(self, prefix: str) -> None:
        """Redis: SCAN + DEL, never KEYS."""


class AnalyticsEvent(BaseModel):
    """One InfluxDB point: measurement `listing_event`, tags listing_type / listing_id / kind, fields value and lead_time_hours."""
    listing_type: ListingType
    listing_id: str
    kind: MetricKind
    timestamp: datetime
    value: int = Field(default=1, description="Signed delta: -1 undoes a booking or review. Attendance counts people.")
    lead_time_hours: float | None = Field(default=None, description="ATTENDANCE only: hours from booking to visit")


class SeriesPoint(BaseModel):
    t: datetime
    value: int


class TopEntry(BaseModel):
    listing_id: str
    value: int


class LeadTimeStats(BaseModel):
    count: int = 0
    mean_hours: float | None = None
    median_hours: float | None = None
    min_hours: float | None = None
    max_hours: float | None = None


class AnalyticsRepository(ABC):
    """InfluxDB. All sums are over `value` (signed), in UTC."""

    @abstractmethod
    def record(self, events: list[AnalyticsEvent]) -> None:
        """Must be readable immediately afterwards."""

    @abstractmethod
    def totals(self, listing_type: ListingType, listing_id: str, start: datetime | None, end: datetime | None) -> dict[str, int]:
        """Sum per MetricKind; every kind present, 0 when empty."""

    @abstractmethod
    def timeseries(
        self, listing_type: ListingType, listing_id: str, kind: MetricKind, bucket: Literal["day", "month"],
        start: datetime | None, end: datetime | None,
    ) -> list[SeriesPoint]:
        """Ascending; `t` is the bucket start; empty buckets may be omitted."""

    @abstractmethod
    def top(self, listing_type: ListingType, kind: MetricKind, start: datetime | None, end: datetime | None,
            limit: int, offset: int) -> list[TopEntry]:
        """Listings by summed value, highest first (ties by id); entries <= 0 are left out."""

    @abstractmethod
    def distribution(self, kind: MetricKind, by: Literal["month", "weekday"], listing_type: ListingType | None,
                     start: datetime | None, end: datetime | None) -> dict[str, int]:
        """Sum per UTC month ("1".."12") or weekday ("0"=Monday..."6"); every key present."""

    @abstractmethod
    def lead_times(self, listing_type: ListingType, listing_id: str | None) -> LeadTimeStats:
        """Over the lead_time_hours of ATTENDANCE events."""


class SearchRepository(ABC):
    """ChromaDB + embeddings: one collection for sites, one for guesthouses; the text is the bilingual name and description."""

    @abstractmethod
    def index(self, kind: SearchKind, id: str, text: dict[str, str]) -> None:
        """Upsert. `text` maps "ar"/"en" to text."""

    @abstractmethod
    def delete(self, kind: SearchKind, id: str) -> None: ...

    @abstractmethod
    def search(self, kind: SearchKind, query: str, limit: int, offset: int) -> list[str]:
        """Ids of the closest documents of one kind, best first; Arabic and English queries must both work."""

    @abstractmethod
    def sentiment(self, text: str) -> float:
        """Score a review's content from -1 (very negative) to +1 (very positive) with embeddings, e.g. similarity to
        positive minus similarity to negative anchor sentences. The service turns the score into a label."""


@dataclass
class Repositories:
    accounts: AccountRepository
    cities: CityRepository
    sites: SiteRepository
    guesthouses: GuestHouseRepository
    tours: TourRepository
    bookings: BookingRepository
    reviews: ReviewRepository
    cache: CacheRepository
    analytics: AnalyticsRepository
    search: SearchRepository
