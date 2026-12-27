"""Sites and guesthouses in Firestore."""

from __future__ import annotations

from typing import TypeVar
from pydantic import TypeAdapter

from ...tracing import traced
from ...errors import CapacityExceeded, NotFound
from ...models.date_ranges import to_nights, to_ranges
from ...models.entities import GuestHouse, Room, Site
from .. import abstract
from ..word_prefix import prefixes_of
from .documents import FirestoreCollection


PlaceType = TypeVar("PlaceType", Site, GuestHouse)


@traced
class FirestorePlaces(FirestoreCollection[PlaceType]):
    """Sites and guesthouses answer the same queries."""

    def to_stored_document(self, entity):
        return super().to_stored_document(entity) | {"city_prefixes": prefixes_of(entity.city)}

    def list_by_city(self, city):
        typed = city.casefold().strip() if city else None
        return self.find_documents(("city_prefixes", "array_contains", typed or None))


@traced
class FirestoreSiteRepository(FirestorePlaces[Site], abstract.SiteRepository):
    name, adapter = "sites", TypeAdapter(Site)


def room_of(house: GuestHouse | None, room_id: str) -> Room | None:
    return next((r for r in house.rooms if r.id == room_id), None) if house else None


@traced
class FirestoreGuestHouseRepository(FirestorePlaces[GuestHouse], abstract.GuestHouseRepository):
    name, adapter = "guesthouses", TypeAdapter(GuestHouse)

    def take_dates(self, id, room_id, dates):
        def take(house):
            if (room := room_of(house, room_id)) is None:
                raise NotFound("Guesthouse or room not found")
            if not set(dates) <= to_nights(room.available_dates):
                raise CapacityExceeded("The room is not free on all of these nights")
            room.available_dates = to_ranges(to_nights(room.available_dates) - set(dates))
            return house

        self.update_atomically(id, take)

    def release_dates(self, id, room_id, dates):
        def release(house):
            if (room := room_of(house, room_id)) is None:
                return None
            room.available_dates = to_ranges(to_nights(room.available_dates) | set(dates))
            return house

        self.update_atomically(id, release)
