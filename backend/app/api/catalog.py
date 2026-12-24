from __future__ import annotations

from typing import Any

from fastapi import APIRouter, status

from ..models.entities import City, CityIn, GuestHouse, GuestHouseIn, Site, SiteIn, Tour, TourIn, TourView
from ..models.enums import ListingType, SiteCategory, TourStatus
from ..services.base import CATALOG_PREFIX
from .deps import C, Desk

router = APIRouter(tags=["catalog"])
LIST_TTL = 120


def _cached(c, key: str, factory, ttl: int = LIST_TTL):
    value, _ = c.ctx.cached(CATALOG_PREFIX + key, factory, ttl)
    return value


# ---- cities
@router.get("/cities", response_model=list[City])
def list_cities(c: C):
    return c.catalog.cities.query()


@router.post("/cities", response_model=City, status_code=status.HTTP_201_CREATED)
def create_city(body: CityIn, c: C, actor: Desk):
    return c.catalog.create_city(body, actor)


@router.put("/cities/{id}", response_model=City, summary="Also refreshes the city copy embedded in sites and guesthouses")
def update_city(id: str, body: CityIn, c: C, actor: Desk):
    return c.catalog.update_city(id, body)


@router.delete("/cities/{id}", status_code=204)
def delete_city(id: str, c: C, actor: Desk):
    c.catalog.delete_city(id)


# ---- sites
@router.get("/sites", response_model=list[Site], summary="List sites (cached)")
def list_sites(c: C, city_id: str | None = None, category: SiteCategory | None = None, limit: int = 100):
    key = f"sites:list:{city_id}:{category}:{limit}"
    rows = _cached(c, key, lambda: [s.model_dump(mode="json") for s in c.catalog.list_sites(city_id, category, limit)])
    return rows


@router.get("/sites/{id}", response_model=Site)
def get_site(id: str, c: C):
    return c.catalog.sites.get(id)


@router.get("/sites/{id}/page", summary="Site page: site, nearby places, guides, upcoming tours, top reviews, visit statistics and similar sites in ONE call. Counts as a view.")
def site_page(id: str, c: C) -> dict[str, Any]:
    page = c.discovery.site_page(id)
    c.analytics.view(ListingType.SITE, id, page["site"]["city"]["id"])
    return page


@router.post("/sites", response_model=Site, status_code=status.HTTP_201_CREATED)
def create_site(body: SiteIn, c: C, actor: Desk):
    return c.catalog.create_site(body, actor)


@router.put("/sites/{id}", response_model=Site)
def update_site(id: str, body: SiteIn, c: C, actor: Desk):
    return c.catalog.update_site(id, body)


@router.delete("/sites/{id}", status_code=204)
def delete_site(id: str, c: C, actor: Desk):
    c.catalog.delete_site(id)


# ---- guesthouses
@router.get("/guesthouses", response_model=list[GuestHouse])
def list_guesthouses(c: C, city_id: str | None = None, limit: int = 100):
    return _cached(c, f"guesthouses:list:{city_id}:{limit}",
                   lambda: [g.model_dump(mode="json") for g in c.catalog.list_guesthouses(city_id, limit)])


@router.get("/guesthouses/{id}", response_model=GuestHouse, summary="Counts as a view")
def get_guesthouse(id: str, c: C):
    g = c.catalog.guesthouses.get(id)
    c.analytics.view(ListingType.GUESTHOUSE, id, g.city.id)
    return g


@router.post("/guesthouses", response_model=GuestHouse, status_code=status.HTTP_201_CREATED)
def create_guesthouse(body: GuestHouseIn, c: C, actor: Desk):
    return c.catalog.create_guesthouse(body, actor)


@router.put("/guesthouses/{id}", response_model=GuestHouse)
def update_guesthouse(id: str, body: GuestHouseIn, c: C, actor: Desk):
    return c.catalog.update_guesthouse(id, body)


@router.delete("/guesthouses/{id}", status_code=204)
def delete_guesthouse(id: str, c: C, actor: Desk):
    c.catalog.delete_guesthouse(id)


# ---- tours
@router.get("/tours", response_model=list[TourView], summary="List tours with live seats_left (the tour list itself is cached)")
def list_tours(c: C, site_id: str | None = None, guide_id: str | None = None, upcoming: bool = True,
               status: TourStatus | None = None, limit: int = 100):
    key = f"tours:list:{site_id}:{guide_id}:{upcoming}:{status}:{limit}"
    rows = _cached(c, key, lambda: [t.model_dump(mode="json") for t in c.catalog.list_tours(site_id, guide_id, upcoming, status, limit)], ttl=60)
    return [c.catalog.view(Tour.model_validate(r)) for r in rows]


@router.get("/tours/{id}", response_model=TourView, summary="Counts as a view")
def get_tour(id: str, c: C):
    tour = c.catalog.tours.get(id)
    c.analytics.view(ListingType.TOUR, id)
    return c.catalog.view(tour)


@router.post("/tours", response_model=Tour, status_code=status.HTTP_201_CREATED)
def create_tour(body: TourIn, c: C, actor: Desk):
    return c.catalog.create_tour(body, actor)


@router.put("/tours/{id}", response_model=Tour)
def update_tour(id: str, body: TourIn, c: C, actor: Desk):
    return c.catalog.update_tour(id, body)


@router.post("/tours/{id}/cancel", summary="Cancel the tour and every booking on it, with full refunds")
def cancel_tour(id: str, c: C, actor: Desk):
    return {"cancelled_bookings": c.bookings.cancel_tour(id, actor)}
