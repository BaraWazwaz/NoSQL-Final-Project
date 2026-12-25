from __future__ import annotations

from ..errors import Conflict, Invalid, NotFound
from ..models.common import Lang, Page
from ..models.entities import GuestHouse, GuestHouseIn, GuestHouseView, NearbyRef, RatingSummary
from ..models.enums import ReviewTarget, SearchKind
from .base import Ctx, nearby_refs, new_id, page_of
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

    def _build(self, id: str, data: GuestHouseIn) -> GuestHouse:
        if (city := self.r.cities.get(data.city_id)) is None:
            raise Invalid(f"Unknown city '{data.city_id}'")
        if len({r.id for r in data.room_types}) != len(data.room_types):
            raise Invalid("room_types ids must be unique")
        sites, houses = nearby_refs(self.r, data.nearby_site_ids, data.nearby_guesthouse_ids, id)
        body = data.model_dump(exclude={"city_id", "nearby_site_ids", "nearby_guesthouse_ids"})
        return GuestHouse(**body, id=id, city=city_ref(city), nearby_sites=sites, nearby_guesthouses=houses)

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
        self.get(id)
        g = self._build(id, data)
        self._save(g)
        ref = NearbyRef(id=id, name=g.name, location=g.location)
        for repo in (self.r.sites, self.r.guesthouses):  # copies of this guesthouse inside other places
            for place in repo.with_nearby_guesthouse(id):
                place.nearby_guesthouses = [ref if n.id == id else n for n in place.nearby_guesthouses]
                repo.save(place)
        self.ctx.invalidate()
        return g

    def delete(self, id: str) -> None:
        self.get(id)
        if self.r.bookings.exists_for_listing(id):
            raise Conflict("Guesthouse has bookings")
        for repo in (self.r.sites, self.r.guesthouses):
            for place in repo.with_nearby_guesthouse(id):
                place.nearby_guesthouses = [n for n in place.nearby_guesthouses if n.id != id]
                repo.save(place)
        self.r.search.delete(SearchKind.GUESTHOUSE, id)
        self.r.guesthouses.delete(id)
        self.ctx.invalidate()

    def list(self, city_id: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> Page[GuestHouse]:
        return page_of(lambda n, o: self.r.guesthouses.list(city_id, sort_name_in, n, o), limit, offset)

    def search(self, q: str, limit: int, offset: int) -> Page[GuestHouse]:
        ids = self.r.search.search(SearchKind.GUESTHOUSE, q, limit + 1, offset)
        items = self.r.guesthouses.get_many(ids)
        return Page(items=items[:limit], limit=limit, offset=offset, next_offset=offset + limit if len(ids) > limit else None)
