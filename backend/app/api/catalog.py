from __future__ import annotations

from fastapi import APIRouter, status

from ..models.common import Lang, Page
from ..models.entities import City, GuestHouse, GuestHouseView, Site
from ..models.enums import ListingType
from ..services.base import new_id, page_of
from .deps import Actor, Admin, C, Paging
from .forms import CityFormData, ContactFormData, GuestHouseFormData, RoomTypeFormData, SiteFormData

router = APIRouter(tags=["catalog"])



# ---------------------------------------------------------------- cities: admin only
@router.get("/cities", response_model=Page[City], tags=["cities (admin)"])
def list_cities(c: C, _: Admin, page: Paging):
    return page_of(lambda n, o: c.ctx.r.cities.list(n, o), page.limit, page.offset)


@router.get("/cities/{id}", response_model=City, tags=["cities (admin)"])
def get_city(id: str, c: C, _: Admin):
    return c.cities.get(id)


@router.post("/cities", response_model=City, status_code=status.HTTP_201_CREATED, tags=["cities (admin)"])
def create_city(body: CityFormData, c: C, _: Admin):
    return c.cities.create(body.to_in())


@router.put("/cities/{id}", response_model=City, summary="Also rewrites the city embedded in its sites and guesthouses", tags=["cities (admin)"])
def update_city(id: str, body: CityFormData, c: C, _: Admin):
    return c.cities.update(id, body.to_in())


@router.delete("/cities/{id}", status_code=status.HTTP_204_NO_CONTENT, tags=["cities (admin)"])
def delete_city(id: str, c: C, _: Admin):
    c.cities.delete(id)


# ---------------------------------------------------------------- sites
@router.get("/sites", response_model=Page[Site], summary="All sites; filter by city; sort=name (in `lang`)")
def list_sites(c: C, _: Actor, page: Paging, city: str | None = None, sort: str | None = None, lang: Lang = "ar"):
    return c.sites.list(city, lang if sort == "name" else None, page.limit, page.offset)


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


@router.post("/sites", response_model=Site, status_code=status.HTTP_201_CREATED, tags=["catalog (admin)"])
def create_site(body: SiteFormData, c: C, _: Admin):
    return c.sites.create(body.to_in())


@router.put("/sites/{id}", response_model=Site, summary="Also rewrites the copies embedded in other places and tours", tags=["catalog (admin)"])
def update_site(id: str, body: SiteFormData, c: C, _: Admin):
    return c.sites.update(id, body.to_in())


@router.delete("/sites/{id}", status_code=status.HTTP_204_NO_CONTENT, tags=["catalog (admin)"])
def delete_site(id: str, c: C, _: Admin):
    c.sites.delete(id)


# ---------------------------------------------------------------- guesthouses
@router.get("/guesthouses", response_model=Page[GuestHouse], summary="All guesthouses; filter by city; sort=name (in `lang`)")
def list_guesthouses(c: C, _: Actor, page: Paging, city: str | None = None, sort: str | None = None, lang: Lang = "ar"):
    return c.guesthouses.list(city, lang if sort == "name" else None, page.limit, page.offset)


@router.get("/guesthouses/search", response_model=Page[GuestHouse], summary="Semantic search, Arabic or English")
def search_guesthouses(q: str, c: C, _: Actor, page: Paging):
    return c.guesthouses.search(q, page.limit, page.offset)


@router.get("/guesthouses/{id}", response_model=GuestHouseView, summary="Detail with rating, rooms and nearby places; counts as a view")
def get_guesthouse(id: str, c: C, _: Actor):
    view = c.guesthouses.view(id)
    c.analytics.view(ListingType.GUESTHOUSE, id)
    return view


@router.post("/guesthouses", response_model=GuestHouse, status_code=status.HTTP_201_CREATED, tags=["catalog (admin)"],
             summary="Create a guesthouse; add its room types and contacts with the calls below")
def create_guesthouse(body: GuestHouseFormData, c: C, _: Admin):
    return c.guesthouses.create(body.to_in())


@router.put("/guesthouses/{id}", response_model=GuestHouse, tags=["catalog (admin)"],
            summary="Edit the main details (room types and contacts are kept); also rewrites the copies embedded elsewhere")
def update_guesthouse(id: str, body: GuestHouseFormData, c: C, _: Admin):
    return c.guesthouses.update(id, body.to_in())


@router.delete("/guesthouses/{id}", status_code=status.HTTP_204_NO_CONTENT, tags=["catalog (admin)"])
def delete_guesthouse(id: str, c: C, _: Admin):
    c.guesthouses.delete(id)


@router.post("/guesthouses/{id}/room-types", response_model=GuestHouse, status_code=status.HTTP_201_CREATED, tags=["catalog (admin)"])
def add_room_type(id: str, body: RoomTypeFormData, c: C, _: Admin):
    return c.guesthouses.add_room_type(id, body.to_in(body.id or new_id("room")))


@router.put("/guesthouses/{id}/room-types/{room_id}", response_model=GuestHouse, tags=["catalog (admin)"])
def update_room_type(id: str, room_id: str, body: RoomTypeFormData, c: C, _: Admin):
    return c.guesthouses.update_room_type(id, body.to_in(room_id))


@router.delete("/guesthouses/{id}/room-types/{room_id}", response_model=GuestHouse, tags=["catalog (admin)"])
def delete_room_type(id: str, room_id: str, c: C, _: Admin):
    return c.guesthouses.delete_room_type(id, room_id)


@router.post("/guesthouses/{id}/contacts", response_model=GuestHouse, status_code=status.HTTP_201_CREATED, tags=["catalog (admin)"])
def add_contact(id: str, body: ContactFormData, c: C, _: Admin):
    return c.guesthouses.add_contact(id, body.to_in())


@router.delete("/guesthouses/{id}/contacts/{position}", response_model=GuestHouse, tags=["catalog (admin)"],
               summary="Remove the contact at this position of the `contacts` list (0 is the first)")
def delete_contact(id: str, position: int, c: C, _: Admin):
    return c.guesthouses.delete_contact(id, position)
