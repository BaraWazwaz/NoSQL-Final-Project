from __future__ import annotations

from ...controllers.document_store import Filter
from ...errors import Conflict, Invalid
from ...models.common import Page
from ...models.entities import Site, SiteIn
from ...models.enums import SearchKind
from .. import indexing
from ..accounts import AccountService
from ..base import Ctx, Repo, new_id
from .cities import CityService, city_ref
from .embedded import EmbeddedRefs
from .tours import TourService


class SiteService:
    def __init__(self, ctx: Ctx, cities: CityService, refs: EmbeddedRefs, tours: TourService, accounts: AccountService):
        self.ctx, self.cities, self.refs, self.tours, self.accounts = ctx, cities, refs, tours, accounts
        self.repo = Repo(ctx, "sites", Site)

    def _build(self, id: str, data: SiteIn) -> Site:
        city = self.cities.repo.find(data.city_id)
        if city is None:
            raise Invalid(f"Unknown city '{data.city_id}'")
        sites, houses = self.refs.resolve(data.nearby_site_ids, data.nearby_guesthouse_ids, own_id=id)
        body = data.model_dump(exclude={"city_id", "nearby_site_ids", "nearby_guesthouse_ids"})
        return Site(**body, id=id, city=city_ref(city), nearby_sites=sites, nearby_guesthouses=houses)

    def create(self, data: SiteIn) -> Site:
        site = self.repo.save(self._build(new_id("site"), data))
        self.ctx.index([indexing.site_doc(site)])
        self.ctx.invalidate()
        return site

    def get(self, id: str) -> Site:
        return self.repo.get(id)

    def update(self, id: str, data: SiteIn) -> Site:
        self.repo.get(id)
        site = self.repo.save(self._build(id, data))
        self.refs.site_changed(site)            # other places that list this site as nearby
        self.tours.site_changed(site)           # tours embed the site's name
        self.ctx.index([indexing.site_doc(site)])
        self.ctx.invalidate()
        return site

    def delete(self, id: str) -> None:
        self.repo.get(id)
        if self.tours.repo.query(Filter("site_ids", "array-contains", id), limit=1):
            raise Conflict("Site is used by a tour")
        self.repo.delete(id)
        self.refs.site_deleted(id)
        self.accounts.forget_site(id)           # guides no longer list it as expertise
        self.ctx.unindex(SearchKind.SITE, id)
        self.ctx.invalidate()

    def list(self, city_id: str | None, limit: int, offset: int) -> Page[Site]:
        filters = [Filter("city.id", "==", city_id)] if city_id else []
        return self.repo.page(*filters, limit=limit, offset=offset)
