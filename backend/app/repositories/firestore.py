"""The Firestore adapter: accounts, sites, guesthouses, tours, bookings, reviews and photos.

One collection per repository, one document per entity: `to_document(entity)` with two changes that make it searchable:
* datetimes at the top level are stored as Firestore timestamps, so they compare as moments in time and not as text;
* tours and guides also get `site_ids`, because Firestore cannot look for an id inside a list of embedded copies.
"""
from __future__ import annotations

import logging
import random
import re
import time
from collections.abc import Callable
from contextlib import contextmanager, suppress
from datetime import datetime
from operator import attrgetter
from typing import Any, Generic, TypeVar

from google.api_core import exceptions as google_errors
from google.api_core.retry import Retry
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from pydantic import TypeAdapter

from ..errors import CapacityExceeded, DuplicateBooking, InvalidTransition, NotFound, RepositoryUnavailable
from ..models.common import Entity, PhotoMeta
from ..models.entities import Account, Booking, Guide, GuestHouse, Review, Room, Site, Tour, account_adapter, to_document
from ..models.enums import BookingStatus, Role
from . import abstract as A

log = logging.getLogger(__name__)

T = TypeVar("T", bound=Entity)
CALL: dict[str, Any] = {"retry": Retry(timeout=10), "timeout": 10}  # seconds; the library's own default keeps a request waiting for up to 5 minutes
POSSIBLE_ID = re.compile(r"(?!\.\.?$|__.*__$)[^/]{1,300}")  # ids come from requests too: Firestore raises on the others instead of finding nothing


@contextmanager
def firestore_errors():
    """Firestore cannot be reached -> RepositoryUnavailable (503). Mistakes such as a missing permission stay as they are."""
    try:
        yield
    except (google_errors.ServiceUnavailable, google_errors.DeadlineExceeded, google_errors.RetryError) as error:
        log.warning("Firestore: %s", error)
        raise RepositoryUnavailable("Firestore is unreachable") from error


class Documents(Generic[T]):
    """What all six collections share."""
    name: str
    adapter: TypeAdapter

    def __init__(self, client: firestore.Client) -> None:
        self.client, self.collection = client, client.collection(self.name)

    def load(self, snapshot) -> T:
        return self.adapter.validate_python(snapshot.to_dict())

    def dump(self, entity: T) -> dict:
        return to_document(entity) | {field: value for field, value in entity if isinstance(value, datetime)}

    # ---------------------------------------------------------------- by id
    def get(self, id: str) -> T | None:
        return next(iter(self.get_many([id])), None)

    @firestore_errors()
    def get_many(self, ids: list[str]) -> list[T]:
        refs = [self.collection.document(i) for i in dict.fromkeys(ids) if POSSIBLE_ID.fullmatch(i)]
        found = {s.id: self.load(s) for s in self.client.get_all(refs, **CALL) if s.exists} if refs else {}
        return [found[i] for i in ids if i in found]

    @firestore_errors()
    def save(self, entity: T, /) -> None:
        self.collection.document(entity.id).set(self.dump(entity), **CALL)

    @firestore_errors()
    def delete(self, id: str) -> None:
        self.collection.document(id).delete(**CALL)

    @firestore_errors()
    def add_reference(self, id: str, path: str) -> None:
        with suppress(google_errors.NotFound):
            self.collection.document(id).update({"referenced_at": firestore.ArrayUnion([path])}, **CALL)

    @firestore_errors()
    def change(self, id: str, edit: Callable[[T | None], T | None]) -> T | None:
        """The write only counts if the document is still the one that was read, otherwise everything is done again on the new one.
        Not a Firestore transaction on purpose: those lock the document, and when many visitors book the same tour at once they block each other."""
        ref = self.collection.document(id)
        for _ in range(100):  # a failed round means that somebody else's write succeeded, so this ends
            snapshot = ref.get(**CALL)
            changed = edit(self.load(snapshot) if snapshot.exists else None)
            if changed is None:
                return None
            try:
                ref.update(self.dump(changed), option=self.client.write_option(last_update_time=snapshot.update_time), **CALL)
                return changed
            except (google_errors.FailedPrecondition, google_errors.NotFound, google_errors.Aborted):  # changed or deleted meanwhile
                time.sleep(random.uniform(0, 0.05))
        raise RepositoryUnavailable("Firestore: too many changes to the same document")

    # -------------------------------------------------------------- queries
    def where(self, *filters: tuple[str, str, Any]):
        """(field, operator, value) triples, ANDed. A value of None means "not asked for"."""
        query = self.collection
        for field, op, value in filters:
            if value is not None:
                query = query.where(filter=FieldFilter(field, op, value))
        return query

    @firestore_errors()
    def find(self, *filters: tuple[str, str, Any], limit: int | None = None, offset: int = 0, sort: str | Callable[[T], Any] | None = None,
             descending: bool = False, keep: Callable[[T], bool] | None = None) -> list[T]:
        """Firestore applies `filters`, and sorts and pages when it can. It cannot when there is
        * `keep`, a condition it does not have ("contains", ignoring case), or `sort` as a function (the name in one language);
        * a filter together with a sort: every such combination needs a composite index made by hand in the Firebase console.
        Then the documents matching `filters` are read, and the rest happens here."""
        if any(op == "in" and value is not None and not value for _, op, value in filters):
            return []  # "one of nothing" matches nothing; Firestore refuses the question
        query = self.where(*filters)
        filtered = any(value is not None for *_, value in filters)
        if keep is None and (sort is None or (isinstance(sort, str) and not filtered)):
            if sort:
                query = query.order_by(sort, direction=firestore.Query.DESCENDING if descending else firestore.Query.ASCENDING)
            query = query.offset(offset) if offset else query
            query = query.limit(limit) if limit is not None else query
            return [self.load(s) for s in query.get(**CALL)]
        rows = [row for row in map(self.load, query.get(**CALL)) if keep is None or keep(row)]  # by document id
        if sort:
            rows.sort(key=attrgetter(sort) if isinstance(sort, str) else sort, reverse=descending)
        return rows[offset:None if limit is None else offset + limit]


class FirestoreAccountRepository(Documents[Account], A.AccountRepository):
    name, adapter = "accounts", account_adapter

    def dump(self, entity):
        return super().dump(entity) | ({"site_ids": [s.id for s in entity.expertise]} if isinstance(entity, Guide) else {})

    def get_by_email(self, email):
        return next(iter(self.find(("email", "==", email), limit=1)), None)

    def list(self, role, limit, offset):
        return self.find(("role", "==", role), limit=limit, offset=offset)

    def list_guides(self, site_id, name, limit, offset):
        return self.find(("role", "==", Role.GUIDE), ("site_ids", "array_contains", site_id or None), limit=limit, offset=offset,
                         keep=(lambda g: g.name.contains(name)) if name else None)


Place_T = TypeVar("Place_T", Site, GuestHouse)


class Places(Documents[Place_T]):
    """Sites and guesthouses answer the same queries."""

    def list(self, city, sort_name_in, limit, offset):
        return self.find(limit=limit, offset=offset, keep=(lambda p: city.casefold() in p.city.casefold()) if city else None,
                         sort=(lambda p: (p.name.pick(sort_name_in).casefold(), p.id)) if sort_name_in else None)


class FirestoreSiteRepository(Places[Site], A.SiteRepository):
    name, adapter = "sites", TypeAdapter(Site)


def room_of(house: GuestHouse | None, room_id: str) -> Room | None:
    return next((r for r in house.rooms if r.id == room_id), None) if house else None


class FirestoreGuestHouseRepository(Places[GuestHouse], A.GuestHouseRepository):
    name, adapter = "guesthouses", TypeAdapter(GuestHouse)

    def take_dates(self, id, room_id, dates):
        def take(house):
            if (room := room_of(house, room_id)) is None:
                raise NotFound("Guesthouse or room not found")
            if not set(dates) <= set(room.available_dates):
                raise CapacityExceeded("The room is not free on all of these nights")
            room.available_dates = [d for d in room.available_dates if d not in dates]
            return house
        self.change(id, take)

    def release_dates(self, id, room_id, dates):
        def release(house):
            if (room := room_of(house, room_id)) is None:
                return None
            room.available_dates = sorted({*room.available_dates, *dates})
            return house
        self.change(id, release)


class FirestoreTourRepository(Documents[Tour], A.TourRepository):
    name, adapter = "tours", TypeAdapter(Tour)

    def dump(self, entity):
        return super().dump(entity) | {"site_ids": [s.id for s in entity.sites]}

    def list(self, site_id, guide_id, statuses, name, newest_first, limit, offset):
        return self.find(("site_ids", "array_contains", site_id or None), ("guide.id", "==", guide_id or None), ("status", "in", statuses),
                         limit=limit, offset=offset, sort="starts_at", descending=newest_first,
                         keep=(lambda t: t.title.contains(name)) if name else None)

    def add_participant(self, id, visitor):
        def add(tour):
            if tour is None:
                raise NotFound("Tour not found")
            if any(p.id == visitor.id for p in tour.participants):
                raise DuplicateBooking("You already have a seat on this tour")
            if len(tour.participants) >= tour.capacity:
                raise CapacityExceeded("The tour is full")
            tour.participants.append(visitor)
            return tour
        self.change(id, add)

    def remove_participant(self, id, visitor_id):
        def remove(tour):
            if tour is None or all(p.id != visitor_id for p in tour.participants):
                return None
            tour.participants = [p for p in tour.participants if p.id != visitor_id]
            return tour
        self.change(id, remove)


class FirestoreBookingRepository(Documents[Booking], A.BookingRepository):
    name, adapter = "bookings", TypeAdapter(Booking)

    def list(self, *, visitor_id, listing_id, listing_types, statuses, name, min_price, max_price, starts_from, starts_to,
             sort, lang, limit, offset):
        def keep(b: Booking) -> bool:
            return ((not name or b.listing.title.contains(name))
                    and (min_price is None or b.total_invoice_ils >= min_price) and (max_price is None or b.total_invoice_ils <= max_price)
                    and (not starts_from or b.window_start >= starts_from) and (not starts_to or b.window_start <= starts_to))
        asked = name or starts_from or starts_to or min_price is not None or max_price is not None
        return self.find(("visitor.id", "==", visitor_id or None), ("listing.id", "==", listing_id or None), ("listing.type", "in", listing_types),
                         ("status", "in", statuses), limit=limit, offset=offset, keep=keep if asked else None, descending=sort == "newest",
                         sort=(lambda b: (b.listing.title.pick(lang).casefold(), b.id)) if sort == "name" else "created_at")

    def active_for_listing(self, listing_id):
        return self.find(("listing.id", "==", listing_id), ("status", "in", [BookingStatus.PENDING_PAYMENT, BookingStatus.PAID, BookingStatus.ATTENDED]))

    def exists_for_listing(self, listing_id):
        return bool(self.find(("listing.id", "==", listing_id), limit=1))

    def transition(self, booking_id, expected, changes):
        def move(booking):
            if booking is None:
                raise NotFound("Booking not found")
            if booking.status not in expected:
                raise InvalidTransition(f"Booking is {booking.status}", status=booking.status)
            return Booking.model_validate({**booking.model_dump(), **changes})
        return self.change(booking_id, move)

    def expire_due(self, now):
        """Booking by booking: of two requests that find the same one, only one expires it and gives its seat back."""
        expired = []
        for b in self.find(("status", "==", BookingStatus.PENDING_PAYMENT)):
            if b.expires_at and b.expires_at <= now:
                with suppress(InvalidTransition):  # paid, cancelled or expired by another request meanwhile
                    expired.append(self.transition(b.id, [BookingStatus.PENDING_PAYMENT], {"status": BookingStatus.EXPIRED, "cancelled_at": now}))
        return expired


class FirestoreReviewRepository(Documents[Review], A.ReviewRepository):
    name, adapter = "reviews", TypeAdapter(Review)

    def list(self, target_type, target_id, sentiment, sort, limit, offset):
        return self.find(("target_type", "==", target_type or None), ("target_id", "==", target_id or None), ("sentiment", "==", sentiment or None),
                         limit=limit, offset=offset, descending=sort in ("newest", "positive"),
                         sort="created_at" if sort in ("newest", "oldest") else lambda r: (r.sentiment_score or 0, r.rating, r.created_at))

    @firestore_errors()
    def ratings(self, target_type, target_id=None) -> dict[str, list[int]]:
        """target id -> its ratings. Only these two fields are read. (Averaging inside Firestore would need a composite index.)"""
        query = self.where(("target_type", "==", target_type), ("target_id", "==", target_id)).select(["target_id", "rating"])
        by_target: dict[str, list[int]] = {}
        for snapshot in query.get(**CALL):
            by_target.setdefault(snapshot.get("target_id"), []).append(snapshot.get("rating"))
        return by_target

    def rating_summary(self, target_type, target_id):
        ratings = self.ratings(target_type, target_id).get(target_id, [])
        return len(ratings), (round(sum(ratings) / len(ratings), 2) if ratings else None)

    def rating_ranking(self, target_type, limit, offset):
        rows = [A.RatingRow(target_id=k, count=len(v), average=round(sum(v) / len(v), 2)) for k, v in self.ratings(target_type).items()]
        rows.sort(key=lambda r: (-r.average, -r.count, r.target_id))
        return rows[offset:offset + limit]


class FirestorePhotoRepository(A.PhotoRepository):
    """Files in documents of up to 1 MB, "<filename>.0", "<filename>.1"...: Firebase Storage would be the place, but it needs a billing account."""
    name = "photos"
    PART = 1_000_000  # bytes; Firestore refuses documents over 1 MiB
    UPLOAD: dict[str, Any] = {"retry": Retry(timeout=60), "timeout": 60}

    def __init__(self, client: firestore.Client) -> None:
        self.client, self.collection = client, client.collection(self.name)

    @firestore_errors()
    def save(self, filename, content):
        parts = [content[i:i + self.PART] for i in range(0, len(content), self.PART)] or [b""]
        for n in reversed(range(len(parts))):  # part 0 last: until it is there the photo does not exist
            self.collection.document(f"{filename}.{n}").set({"content": parts[n], "parts": len(parts)}, **self.UPLOAD)
        return PhotoMeta(url=f"/media/{filename}")

    @firestore_errors()
    def load(self, filename):
        first = self.collection.document(f"{filename}.0").get(**CALL)
        if not first.exists:
            return None
        names = [f"{filename}.{n}" for n in range(1, first.get("parts"))]
        rest = {s.id: s.get("content") for s in self.client.get_all([self.collection.document(n) for n in names], **self.UPLOAD)} if names else {}
        return b"".join([first.get("content"), *(rest[n] for n in names)])


def firestore_repositories(project: str) -> dict[str, Any]:
    """The fields of `Repositories` that live in Firestore. The client finds GOOGLE_APPLICATION_CREDENTIALS or FIRESTORE_EMULATOR_HOST by itself."""
    client = firestore.Client(project=project)
    return {repository.name: repository(client) for repository in (
        FirestoreAccountRepository, FirestoreSiteRepository, FirestoreGuestHouseRepository, FirestoreTourRepository,
        FirestoreBookingRepository, FirestoreReviewRepository, FirestorePhotoRepository)}
