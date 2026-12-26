from __future__ import annotations

from collections.abc import Callable

from ..errors import Conflict, Invalid, NotFound
from ..models.common import Lang, Page
from ..models.entities import Account, Contact, GuestHouse, GuestHouseView, RatingSummary, Room
from ..models.enums import ReviewTarget, SearchKind
from ..models.inputs import GuestHouseIn, RoomIn
from .base import Ctx, new_id, night_range, nights, page_of
from .bookings import BookingService
from .references import References
from .sites import index_text, interests_of, nearby_of


class GuestHouseService:
    def __init__(self, ctx: Ctx, refs: References, bookings: BookingService):
        self.ctx, self.r, self.refs, self.bookings = ctx, ctx.r, refs, bookings

    def get(self, id: str) -> GuestHouse:
        if (g := self.r.guesthouses.get(id)) is None:
            raise NotFound(f"Guesthouse '{id}' not found")
        return g

    def view(self, id: str) -> GuestHouseView:
        self.bookings.expire_due()  # expired holds give their nights back first
        g = self.get(id)
        count, average = self.r.reviews.rating_summary(ReviewTarget.GUESTHOUSE, id)
        return GuestHouseView(**g.model_dump(), rating=RatingSummary(count=count, average=average))

    def save(self, g: GuestHouse) -> None:
        self.r.search.index(SearchKind.GUESTHOUSE, g.id, index_text(g))
        self.r.guesthouses.save(g)
        self.refs.register("guesthouses", g)
        self.ctx.invalidate()

    def edit(self, id: str, change: Callable[[GuestHouse], GuestHouse]) -> GuestHouse:
        """Change the stored guesthouse in one step, so that nights booked at the same moment stay booked."""
        def edit(g: GuestHouse | None) -> GuestHouse:
            if g is None:
                raise NotFound(f"Guesthouse '{id}' not found")
            return change(g)
        edited = self.r.guesthouses.change(id, edit)
        self.ctx.invalidate()
        return edited

    def create(self, data: GuestHouseIn) -> GuestHouse:
        id = new_id("gh")
        nearby_sites, nearby_houses = nearby_of(self.r, data, id)
        g = GuestHouse(id=id, **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}), nearby_sites=nearby_sites, nearby_guesthouses=nearby_houses)
        self.save(g)
        return g

    def update(self, id: str, data: GuestHouseIn) -> GuestHouse:
        """Main details only: rooms and contacts keep their own calls."""
        self.get(id)
        nearby_sites, nearby_houses = nearby_of(self.r, data, id)
        new = GuestHouse(id=id, **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}), nearby_sites=nearby_sites, nearby_guesthouses=nearby_houses)
        self.r.search.index(SearchKind.GUESTHOUSE, id, index_text(new))
        g = self.edit(id, lambda old: new.model_copy(update={"contacts": old.contacts, "rooms": old.rooms, "referenced_at": old.referenced_at}))
        self.refs.register("guesthouses", g)
        self.refs.propagate("guesthouses", g)
        return g

    def delete(self, id: str) -> None:
        self.get(id)
        if self.r.bookings.exists_for_listing(id):
            raise Conflict("Guesthouse has bookings")
        self.refs.forget("guesthouses", id)
        self.r.search.delete(SearchKind.GUESTHOUSE, id)
        self.r.guesthouses.delete(id)
        self.ctx.invalidate()

    def list(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> Page[GuestHouse]:
        return page_of(lambda n, o: self.r.guesthouses.list(city, sort_name_in, n, o), limit, offset)

    def search(self, q: str, limit: int, offset: int) -> Page[GuestHouse]:
        ids = self.r.search.search(SearchKind.GUESTHOUSE, q, limit + 1, offset)
        return Page(items=self.r.guesthouses.get_many(ids[:limit]), limit=limit, offset=offset, next_offset=offset + limit if len(ids) > limit else None)

    def recommended(self, actor: Account, limit: int, offset: int) -> Page[GuestHouse]:
        """Same as the recommended sites."""
        interests = interests_of(actor)
        return self.search(interests, limit, offset) if interests else Page(items=[], limit=limit, offset=offset, next_offset=None)

    # ---- rooms and contacts (admin)
    def held_nights(self, id: str, room_id: str) -> set:
        """Nights of this room that active bookings hold."""
        return {n for b in self.r.bookings.active_for_listing(id) if b.listing.room_id == room_id for n in nights(b.window_start, b.window_end)}

    def room_from(self, data: RoomIn, id: str, held: set = frozenset()) -> Room:  # type: ignore[assignment]
        if data.available_to < data.available_from:
            raise Invalid("available_to is before available_from")
        free = [n for n in night_range(data.available_from, data.available_to) if n not in held]
        return Room(id=id, **data.model_dump(exclude={"available_from", "available_to"}), available_dates=free)

    def add_room(self, id: str, data: RoomIn) -> GuestHouse:
        room = self.room_from(data, new_id("room"))
        return self.edit(id, lambda g: g.model_copy(update={"rooms": [*g.rooms, room]}))

    def update_room(self, id: str, room_id: str, data: RoomIn) -> GuestHouse:
        def edit(g: GuestHouse) -> GuestHouse:
            if not any(r.id == room_id for r in g.rooms):
                raise NotFound(f"Room '{room_id}' not found")
            room = self.room_from(data, room_id, self.held_nights(id, room_id))  # booked nights stay taken
            return g.model_copy(update={"rooms": [room if r.id == room_id else r for r in g.rooms]})
        return self.edit(id, edit)

    def delete_room(self, id: str, room_id: str) -> GuestHouse:
        def edit(g: GuestHouse) -> GuestHouse:
            if self.held_nights(id, room_id):
                raise Conflict("The room has active bookings")
            return g.model_copy(update={"rooms": [r for r in g.rooms if r.id != room_id]})
        return self.edit(id, edit)

    def add_contact(self, id: str, contact: Contact) -> GuestHouse:
        return self.edit(id, lambda g: g.model_copy(update={"contacts": [*g.contacts, contact]}))

    def delete_contact(self, id: str, position: int) -> GuestHouse:
        def edit(g: GuestHouse) -> GuestHouse:
            if not 0 <= position < len(g.contacts):
                raise NotFound("No contact at that position")
            return g.model_copy(update={"contacts": [c for i, c in enumerate(g.contacts) if i != position]})
        return self.edit(id, edit)
