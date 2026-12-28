"""Sites and guesthouses in memory."""

from __future__ import annotations

from typing import TypeVar

from ...tracing import traced
from ...errors import CapacityExceeded, NotFound
from ...models.date_ranges import to_nights, to_ranges
from ...models.entities import GuestHouse, Site
from .. import abstract
from ..word_prefix import some_word_starts_with
from .store import InMemoryCollection, copies, lock


PlaceType = TypeVar("PlaceType", Site, GuestHouse)


@traced
class InMemoryPlaces(InMemoryCollection[PlaceType]):
    """Sites and guesthouses answer the same queries."""

    def list_by_city(self, city):
        rows = self.all()
        if city:
            rows = [row for row in rows if some_word_starts_with(row.city, city)]
        return copies(rows)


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
            if not set(dates) <= to_nights(room.available_dates):
                raise CapacityExceeded("The room is not free on all of these nights")
            room.available_dates = to_ranges(to_nights(room.available_dates) - set(dates))

    def release_dates(self, id, room_id, dates):
        with lock:
            house = self.rows.get(id)
            room = next((r for r in house.rooms if r.id == room_id), None) if house else None
            if room:
                room.available_dates = to_ranges(to_nights(room.available_dates) | set(dates))
