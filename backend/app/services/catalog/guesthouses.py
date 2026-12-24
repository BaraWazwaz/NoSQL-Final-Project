from __future__ import annotations

from ...controllers.document_store import Filter
from ...errors import Conflict, Invalid
from ...models.common import Page
from ...models.entities import GuestHouse, GuestHouseIn
from ...models.enums import SearchKind
from .. import indexing
from ..base import Ctx, Repo, new_id
from .cities import CityService, city_ref
from .embedded import EmbeddedRefs


class GuestHouseService:
    def __init__(self, ctx: Ctx, cities: CityService, refs: EmbeddedRefs):
        self.ctx, self.cities, self.refs = ctx, cities, refs
        self.repo = Repo(ctx, "guesthouses", GuestHouse)

    def _build(self, id: str, data: GuestHouseIn) -> GuestHouse:
        city = self.cities.repo.find(data.city_id)
        if city is None:
            raise Invalid(f"Unknown city '{data.city_id}'")
        ids = [r.id for r in data.room_types]
        if len(set(ids)) != len(ids):
            raise Invalid("room_types ids must be unique")
        sites, houses = self.refs.resolve(data.nearby_site_ids, data.nearby_guesthouse_ids, own_id=id)
        body = data.model_dump(exclude={"city_id", "nearby_site_ids", "nearby_guesthouse_ids"})
        return GuestHouse(**body, id=id, city=city_ref(city), nearby_sites=sites, nearby_guesthouses=houses)

    def create(self, data: GuestHouseIn) -> GuestHouse:
        house = self.repo.save(self._build(new_id("gh"), data))
        self.ctx.index([indexing.guesthouse_doc(house)])
        self.ctx.invalidate()
        return house

    def get(self, id: str) -> GuestHouse:
        return self.repo.get(id)

    def update(self, id: str, data: GuestHouseIn) -> GuestHouse:
        self.repo.get(id)
        house = self.repo.save(self._build(id, data))
        self.refs.guesthouse_changed(house)
        self.ctx.index([indexing.guesthouse_doc(house)])
        self.ctx.invalidate()
        return house

    def delete(self, id: str) -> None:
        self.repo.get(id)
        if self.ctx.store.query("bookings", [Filter("listing_id", "==", id)], limit=1):
            raise Conflict("Guesthouse has bookings")
        self.repo.delete(id)
        self.refs.guesthouse_deleted(id)
        self.ctx.unindex(SearchKind.GUESTHOUSE, id)
        self.ctx.invalidate()

    def list(self, city_id: str | None, limit: int, offset: int) -> Page[GuestHouse]:
        filters = [Filter("city.id", "==", city_id)] if city_id else []
        return self.repo.page(*filters, limit=limit, offset=offset)
