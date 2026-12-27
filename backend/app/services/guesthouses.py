from __future__ import annotations

from collections.abc import Callable
from typing import cast

from ..tracing import traced
from ..errors import Conflict, Invalid, NotFound
from ..models.date_ranges import to_ranges
from ..models.entities import Account, Contact, GuestHouse, GuestHouseView, RatingSummary, Room
from ..models.enums import ReviewTarget, SearchKind
from ..models.inputs import GuestHouseIn, RoomIn
from .context import ServiceContext
from .helpers import new_entity_id, nights_between, nights_of_stay, SEARCH_CAP
from .bookings import BookingService
from ..models.summaries import PlaceRef
from .references import References, place_ref
from .sites import index_text, interests_of, nearby_of


@traced
class GuestHouseService:
    def __init__(self, context: ServiceContext, references: References, bookings: BookingService):
        self.context, self.repositories, self.references, self.bookings = (
            context,
            context.repositories,
            references,
            bookings,
        )

    def get(self, id: str) -> GuestHouse:
        if (g := self.repositories.guesthouses.get(id)) is None:
            raise NotFound(f"Guesthouse '{id}' not found")
        return g

    def view(self, id: str) -> GuestHouseView:
        self.bookings.expire_due()  # expired holds give their nights back first
        g = self.get(id)
        count, average = self.repositories.reviews.rating_summary(ReviewTarget.GUESTHOUSE, id)
        return GuestHouseView(**g.model_dump(), rating=RatingSummary(count=count, average=average))

    def store_and_register(self, g: GuestHouse) -> None:
        self.repositories.search.index(SearchKind.GUESTHOUSE, g.id, index_text(g))
        self.repositories.guesthouses.insert_or_replace(g)
        self.references.register("guesthouses", g)

    def edit(self, id: str, change: Callable[[GuestHouse], GuestHouse]) -> GuestHouse:
        """Change the stored guesthouse in one step, so that nights booked at the same moment stay booked."""

        def apply(stored: GuestHouse | None) -> GuestHouse:
            if stored is None:
                raise NotFound(f"Guesthouse '{id}' not found")
            return change(stored)

        edited = cast(GuestHouse, self.repositories.guesthouses.update_atomically(id, apply))
        self.repositories.search.index(SearchKind.GUESTHOUSE, id, index_text(edited))
        self.references.register("guesthouses", edited)
        return edited

    def create(self, data: GuestHouseIn) -> GuestHouse:
        id = new_entity_id("gh")
        nearby_sites, nearby_houses = nearby_of(self.repositories, data, id)
        g = GuestHouse(
            id=id,
            **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}),
            nearby_sites=nearby_sites,
            nearby_guesthouses=nearby_houses,
        )
        self.store_and_register(g)
        return g

    def update(self, id: str, data: GuestHouseIn) -> GuestHouse:
        """Main details only: rooms and contacts keep their own calls."""
        self.get(id)
        nearby_sites, nearby_houses = nearby_of(self.repositories, data, id)
        new = GuestHouse(
            id=id,
            **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}),
            nearby_sites=nearby_sites,
            nearby_guesthouses=nearby_houses,
        )
        g = self.edit(
            id,
            lambda old: new.model_copy(
                update={"contacts": old.contacts, "rooms": old.rooms, "referenced_at": old.referenced_at}
            ),
        )
        self.references.propagate("guesthouses", g)
        return g

    def delete(self, id: str) -> None:
        self.get(id)
        if self.repositories.bookings.exists_for_listing(id):
            raise Conflict("Guesthouse has bookings")
        self.references.forget("guesthouses", id)
        self.repositories.search.delete(SearchKind.GUESTHOUSE, id)
        self.repositories.guesthouses.delete(id)

    def list_by_city(self, city: str | None) -> list[PlaceRef]:
        return [place_ref(p) for p in self.repositories.guesthouses.list_by_city(city)]

    def search(self, q: str) -> list[PlaceRef]:
        ids = self.repositories.search.search(SearchKind.GUESTHOUSE, q, SEARCH_CAP)
        return [place_ref(p) for p in self.repositories.guesthouses.get_many_by_ids(ids)]

    def recommended(self, actor: Account) -> list[PlaceRef]:
        """The closest to the visitor's interests, best first; nothing while the profile has no interests."""
        interests = interests_of(actor)
        return self.search(interests) if interests else []

    def held_nights(self, id: str, room_id: str) -> set:
        """Nights of this room that active bookings hold."""
        return {
            n
            for b in self.repositories.bookings.active_for_listing(id)
            if b.listing.room_id == room_id
            for n in nights_of_stay(b.window_start, b.window_end)
        }

    def room_from(self, data: RoomIn, id: str, held: set = frozenset()) -> Room:  # type: ignore[assignment]
        if data.available_to < data.available_from:
            raise Invalid("available_to is before available_from")
        free = [n for n in nights_between(data.available_from, data.available_to) if n not in held]
        return Room(
            id=id, **data.model_dump(exclude={"available_from", "available_to"}), available_dates=to_ranges(free)
        )

    def add_room(self, id: str, data: RoomIn) -> GuestHouse:
        room = self.room_from(data, new_entity_id("room"))
        return self.edit(id, lambda g: g.model_copy(update={"rooms": [*g.rooms, room]}))

    def update_room(self, id: str, room_id: str, data: RoomIn) -> GuestHouse:
        def change(g: GuestHouse) -> GuestHouse:
            if not any(r.id == room_id for r in g.rooms):
                raise NotFound(f"Room '{room_id}' not found")
            room = self.room_from(data, room_id, self.held_nights(id, room_id))  # booked nights stay taken
            return g.model_copy(update={"rooms": [room if r.id == room_id else r for r in g.rooms]})

        return self.edit(id, change)

    def delete_room(self, id: str, room_id: str) -> GuestHouse:
        def change(g: GuestHouse) -> GuestHouse:
            if self.held_nights(id, room_id):
                raise Conflict("The room has active bookings")
            return g.model_copy(update={"rooms": [r for r in g.rooms if r.id != room_id]})

        return self.edit(id, change)

    def add_contact(self, id: str, contact: Contact) -> GuestHouse:
        return self.edit(id, lambda g: g.model_copy(update={"contacts": [*g.contacts, contact]}))

    def delete_contact(self, id: str, position: int) -> GuestHouse:
        def change(g: GuestHouse) -> GuestHouse:
            if not 0 <= position < len(g.contacts):
                raise NotFound("No contact at that position")
            return g.model_copy(update={"contacts": [c for i, c in enumerate(g.contacts) if i != position]})

        return self.edit(id, change)
