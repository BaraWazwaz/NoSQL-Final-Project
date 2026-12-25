from __future__ import annotations

from fastapi import APIRouter, status

from ..models.common import Lang, Page
from ..models.entities import City, CityIn, GuestHouse, GuestHouseIn, GuestHouseView, Site, SiteIn
from ..models.enums import ListingType
from ..services.base import page_of
from .deps import Actor, C, Desk, Paging

router = APIRouter(tags=["catalog"])


@router.get("/cities", response_model=Page[City])
def list_cities(c: C, _: Actor, page: Paging):
    return page_of(lambda n, o: c.ctx.r.cities.list(n, o), page.limit, page.offset)


@router.post("/cities", response_model=City, status_code=status.HTTP_201_CREATED)
def create_city(body: CityIn, c: C, _: Desk):
    return c.cities.create(body)


@router.put("/cities/{id}", response_model=City, summary="Also rewrites the city embedded in its sites and guesthouses")
def update_city(id: str, body: CityIn, c: C, _: Desk):
    return c.cities.update(id, body)


@router.delete("/cities/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_city(id: str, c: C, _: Desk):
    c.cities.delete(id)


# ---------------------------------------------------------------- sites
@router.get("/sites", response_model=Page[Site], summary="All sites; filter by city_id; sort=name (in `lang`)")
def list_sites(c: C, _: Actor, page: Paging, city_id: str | None = None, sort: str | None = None, lang: Lang = "ar"):
    return c.sites.list(city_id, lang if sort == "name" else None, page.limit, page.offset)


@router.get("/sites/search", response_model=Page[Site], summary="Semantic search, Arabic or English")
def search_sites(q: str, c: C, _: Actor, page: Paging):
    return c.sites.search(q, page.limit, page.offset)


@router.get("/sites/{id}", response_model=Site)
def get_site(id: str, c: C, _: Actor):
    return c.sites.get(id)


@router.get("/sites/{id}/page", summary="Everything the site screen shows in one call (cached); counts as a view")
def site_page(id: str, c: C, _: Actor):
    page = c.sites.page(id)
    c.analytics.view(ListingType.SITE, id)
    return page


@router.post("/sites", response_model=Site, status_code=status.HTTP_201_CREATED)
def create_site(body: SiteIn, c: C, _: Desk):
    return c.sites.create(body)


@router.put("/sites/{id}", response_model=Site, summary="Also rewrites the copies embedded in other places and tours")
def update_site(id: str, body: SiteIn, c: C, _: Desk):
    return c.sites.update(id, body)


@router.delete("/sites/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_site(id: str, c: C, _: Desk):
    c.sites.delete(id)


# ---------------------------------------------------------------- guesthouses
@router.get("/guesthouses", response_model=Page[GuestHouse], summary="All guesthouses; filter by city_id; sort=name (in `lang`)")
def list_guesthouses(c: C, _: Actor, page: Paging, city_id: str | None = None, sort: str | None = None, lang: Lang = "ar"):
    return c.guesthouses.list(city_id, lang if sort == "name" else None, page.limit, page.offset)


@router.get("/guesthouses/search", response_model=Page[GuestHouse], summary="Semantic search, Arabic or English")
def search_guesthouses(q: str, c: C, _: Actor, page: Paging):
    return c.guesthouses.search(q, page.limit, page.offset)


@router.get("/guesthouses/{id}", response_model=GuestHouseView, summary="Detail with rating; counts as a view")
def get_guesthouse(id: str, c: C, _: Actor):
    view = c.guesthouses.view(id)
    c.analytics.view(ListingType.GUESTHOUSE, id)
    return view


@router.post("/guesthouses", response_model=GuestHouse, status_code=status.HTTP_201_CREATED)
def create_guesthouse(body: GuestHouseIn, c: C, _: Desk):
    return c.guesthouses.create(body)


@router.put("/guesthouses/{id}", response_model=GuestHouse, summary="Also rewrites the copies embedded in other places")
def update_guesthouse(id: str, body: GuestHouseIn, c: C, _: Desk):
    return c.guesthouses.update(id, body)


@router.delete("/guesthouses/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_guesthouse(id: str, c: C, _: Desk):
    c.guesthouses.delete(id)
