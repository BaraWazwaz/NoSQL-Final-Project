"""Sites and guesthouses in Firestore."""
from __future__ import annotations

from typing import TypeVar
from pydantic import TypeAdapter

from ...errors import CapacityExceeded, NotFound
from ...models.entities import GuestHouse, Room, Site
from .. import abstract as A
from .documents import Documents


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
