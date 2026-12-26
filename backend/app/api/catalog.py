from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, status

from ..models.common import Lang, Page
from ..models.entities import GuestHouse, GuestHouseView, Site
from ..models.enums import ListingType
from .deps import Actor, Admin, C, Paging
from .forms import ContactFormData, GuestHouseFormData, RoomFormData, SiteFormData

router = APIRouter(tags=["catalog"])
admin: list = ["catalog (admin)"]

City = Annotated[str | None, Query(max_length=80, description="Part of the city name, Arabic or English")]
Sort = Annotated[str | None, Query(pattern="^name$", description="`name`: sort by name in `lang`")]
Search = Annotated[str, Query(min_length=1, max_length=200, description="What the visitor typed, Arabic or English")]


# ---------------------------------------------------------------- sites
@router.get("/sites", response_model=Page[Site], summary="All sites; filter by city; sort by name")
def list_sites(c: C, _: Actor, page: Paging, city: City = None, sort: Sort = None, lang: Lang = "ar"):
    return c.sites.list(city, lang if sort == "name" else None, page.limit, page.offset)


@router.get("/sites/search", response_model=Page[Site], summary="Semantic search")
def search_sites(q: Search, c: C, _: Actor, page: Paging):
    return c.sites.search(q, page.limit, page.offset)


@router.get("/sites/recommended", response_model=Page[Site], summary="For the signed-in visitor: sites that match their interests, best first")
def recommended_sites(c: C, actor: Actor, page: Paging):
    return c.sites.recommended(actor, page.limit, page.offset)


@router.get("/sites/{id}", response_model=Site)
def get_site(id: str, c: C, _: Actor):
    return c.sites.get(id)


@router.get("/sites/{id}/page", summary="The whole site screen in one call (cached); counts as a view")
def site_page(id: str, c: C, _: Actor):
    page = c.sites.page(id)
    c.analytics.view(ListingType.SITE, id)
    return page


@router.post("/sites", response_model=Site, status_code=status.HTTP_201_CREATED, tags=admin)
def create_site(body: SiteFormData, c: C, _: Admin):
    return c.sites.create(body.to_in())


@router.put("/sites/{id}", response_model=Site, summary="Edit; every copy of the site elsewhere is updated", tags=admin)
def update_site(id: str, body: SiteFormData, c: C, _: Admin):
    return c.sites.update(id, body.to_in())


@router.delete("/sites/{id}", status_code=status.HTTP_204_NO_CONTENT, tags=admin)
def delete_site(id: str, c: C, _: Admin):
    c.sites.delete(id)


# ---------------------------------------------------------------- guesthouses (rooms are read inside the guesthouse)
@router.get("/guesthouses", response_model=Page[GuestHouse], summary="All guesthouses; filter by city; sort by name")
def list_guesthouses(c: C, _: Actor, page: Paging, city: City = None, sort: Sort = None, lang: Lang = "ar"):
    return c.guesthouses.list(city, lang if sort == "name" else None, page.limit, page.offset)


@router.get("/guesthouses/search", response_model=Page[GuestHouse], summary="Semantic search")
def search_guesthouses(q: Search, c: C, _: Actor, page: Paging):
    return c.guesthouses.search(q, page.limit, page.offset)


@router.get("/guesthouses/recommended", response_model=Page[GuestHouse], summary="For the signed-in visitor: guesthouses that match their interests, best first")
def recommended_guesthouses(c: C, actor: Actor, page: Paging):
    return c.guesthouses.recommended(actor, page.limit, page.offset)


@router.get("/guesthouses/{id}", response_model=GuestHouseView, summary="Detail with rooms, contacts and rating; counts as a view")
def get_guesthouse(id: str, c: C, _: Actor):
    view = c.guesthouses.view(id)
    c.analytics.view(ListingType.GUESTHOUSE, id)
    return view


@router.post("/guesthouses", response_model=GuestHouse, status_code=status.HTTP_201_CREATED, tags=admin, summary="Create; add rooms and contacts afterwards")
def create_guesthouse(body: GuestHouseFormData, c: C, _: Admin):
    return c.guesthouses.create(body.to_in())


@router.put("/guesthouses/{id}", response_model=GuestHouse, tags=admin, summary="Edit the main details (rooms and contacts stay)")
def update_guesthouse(id: str, body: GuestHouseFormData, c: C, _: Admin):
    return c.guesthouses.update(id, body.to_in())


@router.delete("/guesthouses/{id}", status_code=status.HTTP_204_NO_CONTENT, tags=admin)
def delete_guesthouse(id: str, c: C, _: Admin):
    c.guesthouses.delete(id)


@router.post("/guesthouses/{id}/rooms", response_model=GuestHouse, status_code=status.HTTP_201_CREATED, tags=admin)
def add_room(id: str, body: RoomFormData, c: C, _: Admin):
    return c.guesthouses.add_room(id, body.to_in())


@router.put("/guesthouses/{id}/rooms/{room_id}", response_model=GuestHouse, tags=admin, summary="Edit a room; nights already booked stay taken")
def update_room(id: str, room_id: str, body: RoomFormData, c: C, _: Admin):
    return c.guesthouses.update_room(id, room_id, body.to_in())


@router.delete("/guesthouses/{id}/rooms/{room_id}", response_model=GuestHouse, tags=admin, summary="Delete a room without active bookings")
def delete_room(id: str, room_id: str, c: C, _: Admin):
    return c.guesthouses.delete_room(id, room_id)


@router.post("/guesthouses/{id}/contacts", response_model=GuestHouse, status_code=status.HTTP_201_CREATED, tags=admin)
def add_contact(id: str, body: ContactFormData, c: C, _: Admin):
    return c.guesthouses.add_contact(id, body.to_in())


@router.delete("/guesthouses/{id}/contacts/{position}", response_model=GuestHouse, tags=admin, summary="Remove the contact at this position (0 is the first)")
def delete_contact(id: str, position: int, c: C, _: Admin):
    return c.guesthouses.delete_contact(id, position)
