from __future__ import annotations

from ..errors import Conflict, Invalid, NotFound
from ..models.common import Lang, Page
from ..models.entities import Contact, GuestHouse, GuestHouseIn, GuestHouseView, NearbyRef, RatingSummary, RoomType
from ..models.enums import ReviewTarget, SearchKind
from .base import Ctx, nearby_refs, new_id, page_of, place_repos
from .cities import city_ref


class GuestHouseService:
    def __init__(self, ctx: Ctx):
        self.ctx, self.r = ctx, ctx.r

    def get(self, id: str) -> GuestHouse:
        if (g := self.r.guesthouses.get(id)) is None:
            raise NotFound(f"Guesthouse '{id}' not found")
        return g

    def view(self, id: str) -> GuestHouseView:
        g = self.get(id)
        count, avg = self.r.reviews.rating_summary(ReviewTarget.GUESTHOUSE, id)
        return GuestHouseView(**g.model_dump(), rating=RatingSummary(count=count, average=avg))

    def _build(self, id: str, data: GuestHouseIn, old: GuestHouse | None = None) -> GuestHouse:
        if (city := self.r.cities.get(data.city_id)) is None:
            raise Invalid(f"Unknown city '{data.city_id}'")
        sites, houses = nearby_refs(self.r, data.nearby_site_ids, data.nearby_guesthouse_ids, id)
        body = data.model_dump(exclude={"city_id", "nearby_site_ids", "nearby_guesthouse_ids"})
        kept = {"contacts": old.contacts, "room_types": old.room_types} if old else {}  # edited through their own calls
        return GuestHouse(**body, **kept, id=id, city=city_ref(city), nearby_sites=sites, nearby_guesthouses=houses)

    def _save(self, g: GuestHouse) -> None:
        text = {lang: " ".join(filter(None, [getattr(g.name, lang), getattr(g.description, lang)])) for lang in ("ar", "en")}
        self.r.search.index(SearchKind.GUESTHOUSE, g.id, {k: v for k, v in text.items() if v})
        self.r.guesthouses.save(g)

    def create(self, data: GuestHouseIn) -> GuestHouse:
        g = self._build(new_id("gh"), data)
        self._save(g)
        self.ctx.invalidate()
        return g

    def update(self, id: str, data: GuestHouseIn) -> GuestHouse:
        g = self._build(id, data, self.get(id))
        self._save(g)
        ref = NearbyRef(id=id, name=g.name, location=g.location)
        for repo in place_repos(self.r):  # copies of this guesthouse inside other places
            for place in repo.with_nearby_guesthouse(id):
                place.nearby_guesthouses = [ref if n.id == id else n for n in place.nearby_guesthouses]
                repo.save(place)
        self.ctx.invalidate()
        return g

    def delete(self, id: str) -> None:
        self.get(id)
        if self.r.bookings.exists_for_listing(id):
            raise Conflict("Guesthouse has bookings")
        for repo in place_repos(self.r):
            for place in repo.with_nearby_guesthouse(id):
                place.nearby_guesthouses = [n for n in place.nearby_guesthouses if n.id != id]
                repo.save(place)
        self.r.search.delete(SearchKind.GUESTHOUSE, id)
        self.r.guesthouses.delete(id)
        self.ctx.invalidate()

    def list(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> Page[GuestHouse]:
        return page_of(lambda n, o: self.r.guesthouses.list(city, sort_name_in, n, o), limit, offset)

    def search(self, q: str, limit: int, offset: int) -> Page[GuestHouse]:
        ids = self.r.search.search(SearchKind.GUESTHOUSE, q, limit + 1, offset)
        items = self.r.guesthouses.get_many(ids)
        return Page(items=items[:limit], limit=limit, offset=offset, next_offset=offset + limit if len(ids) > limit else None)

    # room types and contacts have their own calls: forms cannot carry lists of objects
    def _change(self, id: str, change) -> GuestHouse:
        g = self.get(id)
        change(g)
        self._save(g)
        self.ctx.invalidate()
        return g

    def add_room_type(self, id: str, room: RoomType) -> GuestHouse:
        def change(g: GuestHouse):
            if any(r.id == room.id for r in g.room_types):
                raise Conflict(f"Room type '{room.id}' exists")
            g.room_types.append(room)
        return self._change(id, change)

    def update_room_type(self, id: str, room: RoomType) -> GuestHouse:
        def change(g: GuestHouse):
            if not any(r.id == room.id for r in g.room_types):
                raise NotFound(f"Room type '{room.id}' not found")
            g.room_types = [room if r.id == room.id else r for r in g.room_types]
        return self._change(id, change)

    def delete_room_type(self, id: str, room_id: str) -> GuestHouse:
        if self.r.bookings.exists_for_listing(id):
            raise Conflict("Guesthouse has bookings")
        return self._change(id, lambda g: setattr(g, "room_types", [r for r in g.room_types if r.id != room_id]))

    def add_contact(self, id: str, contact: Contact) -> GuestHouse:
        return self._change(id, lambda g: g.contacts.append(contact))

    def delete_contact(self, id: str, position: int) -> GuestHouse:
        def change(g: GuestHouse):
            if not 0 <= position < len(g.contacts):
                raise NotFound("No contact at that position")
            del g.contacts[position]
        return self._change(id, change)
