from __future__ import annotations

from fastapi import APIRouter, status

from ..models.common import Page
from ..models.entities import City, CityIn, GuestHouse, GuestHouseIn, Site, SiteIn, Tour, TourIn, TourView
from ..models.enums import ListingType, TourStatus
from ..services.base import CATALOG_PREFIX
from .deps import C, Desk, Paging

router = APIRouter(tags=["catalog"])
LIST_TTL = 120


def _cached(c, key: str, factory, ttl: int = LIST_TTL):
    value, _ = c.ctx.cached(CATALOG_PREFIX + key, factory, ttl)
    return value


# ---- cities
@router.get("/cities", response_model=Page[City])
def list_cities(c: C, page: Paging):
    return c.cities.list(page.limit, page.offset)


@router.post("/cities", response_model=City, status_code=status.HTTP_201_CREATED)
def create_city(body: CityIn, c: C, actor: Desk):
    return c.cities.create(body)


@router.put("/cities/{id}", response_model=City, summary="Also refreshes the city copy embedded in sites and guesthouses")
def update_city(id: str, body: CityIn, c: C, actor: Desk):
    return c.cities.update(id, body)


@router.delete("/cities/{id}", status_code=204)
def delete_city(id: str, c: C, actor: Desk):
    c.cities.delete(id)


# ---- sites
@router.get("/sites", response_model=Page[Site], summary="List sites (cached)")
def list_sites(c: C, page: Paging, city_id: str | None = None):
    return _cached(c, f"sites:list:{city_id}:{page.limit}:{page.offset}",
                   lambda: c.sites.list(city_id, page.limit, page.offset).model_dump(mode="json"))


@router.get("/sites/{id}", response_model=Site)
def get_site(id: str, c: C):
    return c.sites.get(id)


@router.get("/sites/{id}/page", summary="Site page: site, nearby places, guides, upcoming tours, top reviews, visit statistics and similar sites in ONE call. Counts as a view.")
def site_page(id: str, c: C) -> dict:
    page = c.discovery.site_page(id)
    c.analytics.view(ListingType.SITE, id, page["site"]["city"]["id"])
    return page


@router.post("/sites", response_model=Site, status_code=status.HTTP_201_CREATED,
             summary="`nearby_site_ids` / `nearby_guesthouse_ids` are picked by hand and embedded into the new site")
def create_site(body: SiteIn, c: C, actor: Desk):
    return c.sites.create(body)


@router.put("/sites/{id}", response_model=Site, summary="Also refreshes the copies of this site embedded in other sites, guesthouses and tours")
def update_site(id: str, body: SiteIn, c: C, actor: Desk):
    return c.sites.update(id, body)


@router.delete("/sites/{id}", status_code=204, summary="Also removes it from every nearby list and from guides' expertise")
def delete_site(id: str, c: C, actor: Desk):
    c.sites.delete(id)


# ---- guesthouses
@router.get("/guesthouses", response_model=Page[GuestHouse])
def list_guesthouses(c: C, page: Paging, city_id: str | None = None):
    return _cached(c, f"guesthouses:list:{city_id}:{page.limit}:{page.offset}",
                   lambda: c.guesthouses.list(city_id, page.limit, page.offset).model_dump(mode="json"))


@router.get("/guesthouses/{id}", response_model=GuestHouse, summary="Counts as a view")
def get_guesthouse(id: str, c: C):
    g = c.guesthouses.get(id)
    c.analytics.view(ListingType.GUESTHOUSE, id, g.city.id)
    return g


@router.post("/guesthouses", response_model=GuestHouse, status_code=status.HTTP_201_CREATED)
def create_guesthouse(body: GuestHouseIn, c: C, actor: Desk):
    return c.guesthouses.create(body)


@router.put("/guesthouses/{id}", response_model=GuestHouse)
def update_guesthouse(id: str, body: GuestHouseIn, c: C, actor: Desk):
    return c.guesthouses.update(id, body)


@router.delete("/guesthouses/{id}", status_code=204)
def delete_guesthouse(id: str, c: C, actor: Desk):
    c.guesthouses.delete(id)


# ---- tours
@router.get("/tours", response_model=Page[TourView],
            summary="List tours with live seats_left. `status` defaults to SCHEDULED (bookable); send RUNNING, COMPLETED or CANCELLED for others.")
def list_tours(c: C, page: Paging, site_id: str | None = None, guide_id: str | None = None,
               status: TourStatus | None = TourStatus.SCHEDULED):
    key = f"tours:list:{site_id}:{guide_id}:{status}:{page.limit}:{page.offset}"
    raw = _cached(c, key, lambda: c.tours.list(site_id=site_id, guide_id=guide_id, status=status,
                                              limit=page.limit, offset=page.offset).model_dump(mode="json"), ttl=60)
    p = Page[Tour].model_validate(raw)
    return Page[TourView](items=[c.tours.view(t) for t in p.items], limit=p.limit, offset=p.offset, next_offset=p.next_offset)


@router.get("/tours/{id}", response_model=TourView, summary="Counts as a view")
def get_tour(id: str, c: C):
    tour = c.tours.get(id)
    c.analytics.view(ListingType.TOUR, id)
    return c.tours.view(tour)


@router.post("/tours", response_model=Tour, status_code=status.HTTP_201_CREATED)
def create_tour(body: TourIn, c: C, actor: Desk):
    return c.tours.create(body)


@router.put("/tours/{id}", response_model=Tour, summary="Only SCHEDULED tours can be edited")
def update_tour(id: str, body: TourIn, c: C, actor: Desk):
    return c.tours.update(id, body)


@router.post("/tours/{id}/cancel", summary="Cancel a SCHEDULED tour and every booking on it, with full refunds")
def cancel_tour(id: str, c: C, actor: Desk):
    return {"cancelled_bookings": c.bookings.cancel_tour(id, actor)}
