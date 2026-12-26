"""The contracts. One abstract repository per collection, plus cache, analytics, search and photo storage.

Teammates: derive the class you own, implement every method, and put your instance into `Repositories`
(see factory.py). `mock.py` is the reference behaviour; `tests/contract/` checks yours against it.

* Entities in, entities out (pydantic models from app/models). Datetimes are timezone-aware UTC.
* `limit` / `offset` are always honoured by the database. Lists need a stable order (Firestore: by document id).
* When your database is unreachable raise `RepositoryUnavailable("<database name>")`.
* "name" filters are case-insensitive "contains" in either language.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from ..models.common import Lang
from ..models.entities import Account, Booking, Guide, GuestHouse, Review, Site, Tour, VisitorRef
from ..models.common import PhotoMeta
from ..models.enums import BookingStatus, ListingType, MetricKind, ReviewTarget, Role, SearchKind, Sentiment, TourStatus

# =============================================================== Firestore


class Referable(ABC):
    """Documents that other documents embed a copy of carry `referenced_at` (see services/references.py)."""

    @abstractmethod
    def add_reference(self, id: str, path: str) -> None:
        """ATOMIC array-union: add `path` ("tours/tour_1") to the document's `referenced_at` if missing. Quietly do nothing for an unknown id."""


class AccountRepository(Referable):
    """Firestore: `accounts`, one polymorphic collection (the `role` field tells the shape; see `account_adapter`)."""

    @abstractmethod
    def get(self, id: str) -> Account | None: ...

    @abstractmethod
    def get_by_email(self, email: str) -> Account | None:
        """Exact match."""

    @abstractmethod
    def save(self, account: Account, /) -> None:
        """Insert or replace."""

    @abstractmethod
    def list(self, role: Role | None, limit: int, offset: int) -> list[Account]: ...

    @abstractmethod
    def list_guides(self, site_id: str | None, name: str | None, limit: int, offset: int) -> list[Guide]:
        """Guides whose `expertise` contains this site and whose name contains `name`."""


class SiteRepository(Referable):
    """Firestore: `sites`."""

    @abstractmethod
    def get(self, id: str) -> Site | None: ...

    @abstractmethod
    def get_many(self, ids: list[str]) -> list[Site]:
        """In the order asked; unknown ids are skipped."""

    @abstractmethod
    def save(self, site: Site, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> list[Site]:
        """`city` is a case-insensitive "contains" on the city text. `sort_name_in` sorts by the name in that language; None: by id."""


class GuestHouseRepository(Referable):
    """Firestore: `guesthouses`, rooms embedded."""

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
    def take_dates(self, id: str, room_id: str, dates: list[datetime]) -> None:
        """ATOMIC (one transaction): remove `dates` from the room's `available_dates`.
        Raise CapacityExceeded if any of them is no longer there, NotFound for an unknown guesthouse or room."""

    @abstractmethod
    def release_dates(self, id: str, room_id: str, dates: list[datetime]) -> None:
        """ATOMIC: add `dates` back (no duplicates). Quietly do nothing if the room is gone."""


class TourRepository(Referable):
    """Firestore: `tours`, participants embedded."""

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
        """Filters are ANDed; `site_id` matches tours whose `sites` contain it. Sorted by starts_at."""

    @abstractmethod
    def add_participant(self, id: str, visitor: VisitorRef) -> None:
        """ATOMIC: append to `participants`. CapacityExceeded when `capacity` people are already in,
        DuplicateBooking when this visitor is already in, NotFound for an unknown tour."""

    @abstractmethod
    def remove_participant(self, id: str, visitor_id: str) -> None:
        """ATOMIC. Quietly do nothing if absent."""


class BookingRepository(ABC):
    """Firestore: `bookings`."""

    @abstractmethod
    def get(self, id: str) -> Booking | None: ...

    @abstractmethod
    def save(self, booking: Booking, /) -> None:
        """Insert or replace."""

    @abstractmethod
    def list(
        self,
        *,
        visitor_id: str | None,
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
        """Filters are ANDed. `name` matches listing.title; the prices bound total_invoice_ils; `starts_*` bound window_start;
        "newest" is by created_at; "name" sorts listing.title in `lang`."""

    @abstractmethod
    def active_for_listing(self, listing_id: str) -> list[Booking]:
        """PENDING_PAYMENT, PAID and ATTENDED bookings of one tour or guesthouse (not paginated)."""

    @abstractmethod
    def exists_for_listing(self, listing_id: str) -> bool: ...

    @abstractmethod
    def transition(self, booking_id: str, expected: Collection[BookingStatus], changes: dict) -> Booking:
        """ATOMIC compare-and-set: if the status is in `expected` apply `changes` (a partial dict including the new "status")
        and return the booking; NotFound if missing, InvalidTransition if the status is not expected."""

    @abstractmethod
    def expire_due(self, now: datetime) -> list[Booking]:
        """ATOMIC: PENDING_PAYMENT with expires_at <= now become EXPIRED (cancelled_at = now). Return those that changed."""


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
    """A short-lived copy of answers that are slow to build (Redis). It only stores and returns what it is given: the service
    asks it first, and on a miss reads the real database and stores the result (cache-aside). It never refreshes anything itself.
    The backend wraps it in CircuitBreakerCache, so connection errors may simply propagate."""

    @abstractmethod
    def get(self, key: str) -> object | None:
        """The value stored under `key`, or None when there is none or it has expired. Used before every read of a cached answer."""

    @abstractmethod
    def set(self, key: str, value: object, ttl_seconds: int) -> None:
        """Store a JSON-compatible value for `ttl_seconds`. Used right after a miss, with the answer read from the real database."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Remove one key (nothing happens if it is missing). Used after a write, so the next read rebuilds the answer."""

    @abstractmethod
    def claim(self, key: str, ttl_seconds: int) -> bool:
        """Take `key` if nobody holds it (Redis: SET NX EX). True if it is now yours, False if it was already taken.
        Used by idempotency keys, to refuse a request that was already received."""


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


class PhotoRepository(ABC):
    """Object storage (Firestore storage). The mock keeps files in the gitignored `media/` folder."""

    @abstractmethod
    def save(self, filename: str, content: bytes) -> PhotoMeta:
        """Store the file and return its metadata (`url` is what clients put in <img src>)."""


@dataclass
class Repositories:
    accounts: AccountRepository
    sites: SiteRepository
    guesthouses: GuestHouseRepository
    tours: TourRepository
    bookings: BookingRepository
    reviews: ReviewRepository
    cache: CacheRepository
    analytics: AnalyticsRepository
    search: SearchRepository
    photos: PhotoRepository

    def collection(self, name: str):
        """The repository behind a path like "tours/tour_1" (accounts, sites, guesthouses, tours, bookings, reviews)."""
        return getattr(self, name)
