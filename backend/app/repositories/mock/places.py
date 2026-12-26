"""Sites and guesthouses in memory."""

from __future__ import annotations

from typing import TypeVar

from ...tracing import traced
from ...errors import CapacityExceeded, NotFound
from ...models.entities import GuestHouse, Site
from .. import abstract
from .store import InMemoryCollection, lock, page


PlaceType = TypeVar("PlaceType", Site, GuestHouse)


@traced
class InMemoryPlaces(InMemoryCollection[PlaceType]):
    """Sites and guesthouses answer the same queries."""

    def list_page(self, city, sort_name_in, limit, offset):
        rows = [r for r in self.all() if not city or city.casefold() in r.city.casefold()]
        if sort_name_in:
            rows.sort(key=lambda r: (r.name.pick(sort_name_in).casefold(), r.id))
        return page(rows, limit, offset)


@traced
class MockSiteRepository(InMemoryPlaces[Site], abstract.SiteRepository):
    pass


@traced
class MockGuestHouseRepository(InMemoryPlaces[GuestHouse], abstract.GuestHouseRepository):
    def room(self, id: str, room_id: str):
        house = self.rows.get(id)
        room = next((r for r in house.rooms if r.id == room_id), None) if house else None
        if room is None:
            raise NotFound("Guesthouse or room not found")
        return room

    def take_dates(self, id, room_id, dates):
        with lock:
            room = self.room(id, room_id)
            if not set(dates) <= set(room.available_dates):
                raise CapacityExceeded("The room is not free on all of these nights")
            room.available_dates = [d for d in room.available_dates if d not in dates]

    def release_dates(self, id, room_id, dates):
        with lock:
            house = self.rows.get(id)
            room = next((r for r in house.rooms if r.id == room_id), None) if house else None
            if room:
                room.available_dates = sorted(set(room.available_dates) | set(dates))
