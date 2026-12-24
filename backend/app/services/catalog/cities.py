from __future__ import annotations

from ...controllers.document_store import Filter
from ...errors import Conflict
from ...models.common import Page
from ...models.entities import City, CityIn, CityRef, GuestHouse, Site
from ..base import Ctx, Repo, new_id


def city_ref(c: City) -> CityRef:
    return CityRef(id=c.id, name=c.name, region=c.region)


class CityService:
    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        self.repo = Repo(ctx, "cities", City)
        self._sites = Repo(ctx, "sites", Site)
        self._guesthouses = Repo(ctx, "guesthouses", GuestHouse)

    def create(self, data: CityIn) -> City:
        return self.repo.save(City(**data.model_dump(), id=new_id("city")))

    def get(self, id: str) -> City:
        return self.repo.get(id)

    def list(self, limit: int, offset: int) -> Page[City]:
        return self.repo.page(limit=limit, offset=offset)

    def update(self, id: str, data: CityIn) -> City:
        self.repo.get(id)
        city = self.repo.save(City(**data.model_dump(), id=id))
        ref = city_ref(city)
        for repo in (self._sites, self._guesthouses):  # the city is embedded in these: refresh every copy
            for entity in repo.query(Filter("city.id", "==", id)):
                entity.city = ref
                repo.save(entity)
        self.ctx.invalidate()
        return city

    def delete(self, id: str) -> None:
        self.repo.get(id)
        if self._sites.query(Filter("city.id", "==", id), limit=1) or self._guesthouses.query(Filter("city.id", "==", id), limit=1):
            raise Conflict("City still has sites or guesthouses")
        self.repo.delete(id)
