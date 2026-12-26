"""Sites and guesthouses in Firestore."""

from __future__ import annotations

from typing import TypeVar
from pydantic import TypeAdapter

from ...tracing import traced
from ...errors import CapacityExceeded, NotFound
from ...models.entities import GuestHouse, Room, Site
from .. import abstract
from ..paging import slice_page
from .documents import FirestoreCollection


PlaceType = TypeVar("PlaceType", Site, GuestHouse)


@traced
class FirestorePlaces(FirestoreCollection[PlaceType]):
    """Sites and guesthouses answer the same queries."""

    def list_page(self, city, sort_name_in, limit, offset):
        places = self.find_documents()
        if city:
            places = [place for place in places if city.casefold() in place.city.casefold()]
        if sort_name_in:
            places.sort(key=lambda place: (place.name.pick(sort_name_in).casefold(), place.id))
        return slice_page(places, limit, offset)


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
            if not set(dates) <= set(room.available_dates):
                raise CapacityExceeded("The room is not free on all of these nights")
            room.available_dates = [d for d in room.available_dates if d not in dates]
            return house

        self.update_atomically(id, take)

    def release_dates(self, id, room_id, dates):
        def release(house):
            if (room := room_of(house, room_id)) is None:
                return None
            room.available_dates = sorted({*room.available_dates, *dates})
            return house

        self.update_atomically(id, release)
