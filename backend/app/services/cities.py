from __future__ import annotations

from ..errors import Conflict, NotFound
from ..models.entities import City, CityIn, CityRef
from .base import Ctx, new_id


def city_ref(c: City) -> CityRef:
    return CityRef(id=c.id, name=c.name, region=c.region)


class CityService:
    def __init__(self, ctx: Ctx):
        self.ctx, self.r = ctx, ctx.r

    def get(self, id: str) -> City:
        if (c := self.r.cities.get(id)) is None:
            raise NotFound(f"City '{id}' not found")
        return c

    def create(self, data: CityIn) -> City:
        city = City(**data.model_dump(), id=new_id("city"))
        self.r.cities.save(city)
        return city

    def update(self, id: str, data: CityIn) -> City:
        self.get(id)
        city = City(**data.model_dump(), id=id)
        self.r.cities.save(city)
        for repo in (self.r.sites, self.r.guesthouses):  # the city is embedded there
            for place in repo.in_city(id):
                place.city = city_ref(city)
                repo.save(place)
        self.ctx.invalidate()
        return city

    def delete(self, id: str) -> None:
        self.get(id)
        if self.r.sites.in_city(id) or self.r.guesthouses.in_city(id):
            raise Conflict("City still has sites or guesthouses")
        self.r.cities.delete(id)
