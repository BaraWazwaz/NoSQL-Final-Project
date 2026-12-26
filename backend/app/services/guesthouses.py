from __future__ import annotations

from ..tracing import traced
from ..errors import Conflict, Invalid, NotFound
from ..models.common import Lang, Page
from ..models.entities import Account, Contact, GuestHouse, GuestHouseView, RatingSummary, Room
from ..models.enums import ReviewTarget, SearchKind
from ..models.inputs import GuestHouseIn, RoomIn
from .context import ServiceContext
from .helpers import new_entity_id, nights_between, nights_of_stay, paged
from .bookings import BookingService
from .references import References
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
        old = self.get(id)
        nearby_sites, nearby_houses = nearby_of(self.repositories, data, id)
        g = GuestHouse(
            id=id,
            **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}),
            contacts=old.contacts,
            rooms=old.rooms,
            nearby_sites=nearby_sites,
            nearby_guesthouses=nearby_houses,
            referenced_at=old.referenced_at,
        )
        self.store_and_register(g)
        self.references.propagate("guesthouses", g)
        return g

    def delete(self, id: str) -> None:
        self.get(id)
        if self.repositories.bookings.exists_for_listing(id):
            raise Conflict("Guesthouse has bookings")
        self.references.forget("guesthouses", id)
        self.repositories.search.delete(SearchKind.GUESTHOUSE, id)
        self.repositories.guesthouses.delete(id)

    def list_page(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> Page[GuestHouse]:
        return paged(lambda n, o: self.repositories.guesthouses.list_page(city, sort_name_in, n, o), limit, offset)

    def search(self, q: str, limit: int, offset: int) -> Page[GuestHouse]:
        ids = self.repositories.search.search(SearchKind.GUESTHOUSE, q, limit + 1, offset)
        return Page(
            items=self.repositories.guesthouses.get_many_by_ids(ids[:limit]),
            limit=limit,
            offset=offset,
            next_offset=offset + limit if len(ids) > limit else None,
        )

    def recommended(self, actor: Account, limit: int, offset: int) -> Page[GuestHouse]:
        """Same as the recommended sites."""
        interests = interests_of(actor)
        return (
            self.search(interests, limit, offset)
            if interests
            else Page(items=[], limit=limit, offset=offset, next_offset=None)
        )

    # ---- rooms and contacts (admin)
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
        return Room(id=id, **data.model_dump(exclude={"available_from", "available_to"}), available_dates=free)

    def add_room(self, id: str, data: RoomIn) -> GuestHouse:
        g = self.get(id)
        g.rooms.append(self.room_from(data, new_entity_id("room")))
        self.store_and_register(g)
        return g

    def update_room(self, id: str, room_id: str, data: RoomIn) -> GuestHouse:
        g = self.get(id)
        if not any(r.id == room_id for r in g.rooms):
            raise NotFound(f"Room '{room_id}' not found")
        room = self.room_from(data, room_id, self.held_nights(id, room_id))  # booked nights stay taken
        g.rooms = [room if r.id == room_id else r for r in g.rooms]
        self.store_and_register(g)
        return g

    def delete_room(self, id: str, room_id: str) -> GuestHouse:
        g = self.get(id)
        if self.held_nights(id, room_id):
            raise Conflict("The room has active bookings")
        g.rooms = [r for r in g.rooms if r.id != room_id]
        self.store_and_register(g)
        return g

    def add_contact(self, id: str, contact: Contact) -> GuestHouse:
        g = self.get(id)
        g.contacts.append(contact)
        self.store_and_register(g)
        return g

    def delete_contact(self, id: str, position: int) -> GuestHouse:
        g = self.get(id)
        if not 0 <= position < len(g.contacts):
            raise NotFound("No contact at that position")
        del g.contacts[position]
        self.store_and_register(g)
        return g
