from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, Query, status

from ..models.summaries import PlaceRef
from ..models.entities import Booking, GuestHouse, GuestHouseView, Site
from ..models.enums import ListingType
from .dependencies import Actor, Admin, AppServicesDep
from .forms import StayQuery, ContactFormData, GuestHouseFormData, RoomFormData, SiteFormData

router = APIRouter()

City = Annotated[
    str | None, Query(max_length=80, description="The start of a word of the city name, Arabic or English")
]
Search = Annotated[str, Query(min_length=1, max_length=200, description="What the visitor typed, Arabic or English")]


# ---------------------------------------------------------------- sites
@router.get("/sites", tags=["Sites"], response_model=list[PlaceRef], summary="All sites; filter by city")
def list_sites(services: AppServicesDep, _: Actor, city: City = None):
    return services.sites.list_by_city(city)


@router.get("/sites/search", tags=["Sites"], response_model=list[PlaceRef], summary="Semantic search")
def search_sites(q: Search, services: AppServicesDep, _: Actor):
    return services.sites.search(q)


@router.get(
    "/sites/recommended",
    tags=["Sites"],
    response_model=list[PlaceRef],
    summary="For the signed-in visitor: sites that match their interests, best first",
)
def recommended_sites(services: AppServicesDep, actor: Actor):
    return services.sites.recommended(actor)


@router.get(
    "/sites/{id}",
    tags=["Sites"],
    summary="One site as stored (for forms); does not count as a view",
    response_model=Site,
)
def get_site(id: str, services: AppServicesDep, _: Actor):
    return services.sites.get(id)


@router.get(
    "/sites/{id}/details",
    tags=["Sites"],
    summary="Everything the site page shows in one call: site, guides, upcoming tours, newest reviews, rating (cached 60 s); counts as a view",
)
def site_details(id: str, services: AppServicesDep, _: Actor):
    page = services.sites.page(id)
    services.analytics.view(ListingType.SITE, id)
    return page


@router.post(
    "/sites",
    tags=["Admin: catalog"],
    summary="Admin: create a site",
    response_model=Site,
    status_code=status.HTTP_201_CREATED,
)
def create_site(body: SiteFormData, services: AppServicesDep, _: Admin):
    return services.sites.create(body.to_in())


@router.put(
    "/sites/{id}",
    tags=["Admin: catalog"],
    response_model=Site,
    summary="Edit; every copy of the site elsewhere is updated",
)
def update_site(id: str, body: SiteFormData, services: AppServicesDep, _: Admin):
    return services.sites.update(id, body.to_in())


@router.delete(
    "/sites/{id}",
    tags=["Admin: catalog"],
    summary="Admin: delete a site that no tour uses",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_site(id: str, services: AppServicesDep, _: Admin):
    services.sites.delete(id)


# ---------------------------------------------------------------- guesthouses (rooms are read inside the guesthouse)
@router.get(
    "/guesthouses", tags=["Guesthouses"], response_model=list[PlaceRef], summary="All guesthouses; filter by city"
)
def list_guesthouses(services: AppServicesDep, _: Actor, city: City = None):
    return services.guesthouses.list_by_city(city)


@router.get("/guesthouses/search", tags=["Guesthouses"], response_model=list[PlaceRef], summary="Semantic search")
def search_guesthouses(q: Search, services: AppServicesDep, _: Actor):
    return services.guesthouses.search(q)


@router.get(
    "/guesthouses/recommended",
    tags=["Guesthouses"],
    response_model=list[PlaceRef],
    summary="For the signed-in visitor: guesthouses that match their interests, best first",
)
def recommended_guesthouses(services: AppServicesDep, actor: Actor):
    return services.guesthouses.recommended(actor)


@router.get(
    "/guesthouses/{id}",
    tags=["Guesthouses"],
    response_model=GuestHouse,
    summary="One guesthouse as stored (for forms); does not count as a view",
)
def get_guesthouse(id: str, services: AppServicesDep, _: Actor):
    return services.guesthouses.get(id)


@router.get(
    "/guesthouses/{id}/details",
    tags=["Guesthouses"],
    response_model=GuestHouseView,
    summary="Everything the guesthouse page shows: rooms, contacts, nearby places, rating; counts as a view",
)
def guesthouse_details(id: str, services: AppServicesDep, _: Actor):
    view = services.guesthouses.view(id)
    services.analytics.view(ListingType.GUESTHOUSE, id)
    return view


@router.post(
    "/guesthouses",
    tags=["Admin: catalog"],
    response_model=GuestHouse,
    status_code=status.HTTP_201_CREATED,
    summary="Create; add rooms and contacts afterwards",
)
def create_guesthouse(body: GuestHouseFormData, services: AppServicesDep, _: Admin):
    return services.guesthouses.create(body.to_in())


@router.put(
    "/guesthouses/{id}",
    tags=["Admin: catalog"],
    response_model=GuestHouse,
    summary="Edit the main details (rooms and contacts stay)",
)
def update_guesthouse(id: str, body: GuestHouseFormData, services: AppServicesDep, _: Admin):
    return services.guesthouses.update(id, body.to_in())


@router.delete(
    "/guesthouses/{id}",
    tags=["Admin: catalog"],
    summary="Admin: delete a guesthouse",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_guesthouse(id: str, services: AppServicesDep, _: Admin):
    services.guesthouses.delete(id)


@router.post(
    "/guesthouses/{id}/rooms",
    summary="Admin: add a room",
    tags=["Admin: catalog"],
    response_model=GuestHouse,
    status_code=status.HTTP_201_CREATED,
)
def add_room(id: str, body: RoomFormData, services: AppServicesDep, _: Admin):
    return services.guesthouses.add_room(id, body.to_in())


@router.put(
    "/guesthouses/{id}/rooms/{room_id}",
    tags=["Admin: catalog"],
    response_model=GuestHouse,
    summary="Edit a room; nights already booked stay taken",
)
def update_room(id: str, room_id: str, body: RoomFormData, services: AppServicesDep, _: Admin):
    return services.guesthouses.update_room(id, room_id, body.to_in())


@router.delete(
    "/guesthouses/{id}/rooms/{room_id}",
    tags=["Admin: catalog"],
    response_model=GuestHouse,
    summary="Delete a room without active bookings",
)
def delete_room(id: str, room_id: str, services: AppServicesDep, _: Admin):
    return services.guesthouses.delete_room(id, room_id)


@router.post(
    "/guesthouses/{id}/contacts",
    summary="Admin: add a contact line",
    tags=["Admin: catalog"],
    response_model=GuestHouse,
    status_code=status.HTTP_201_CREATED,
)
def add_contact(id: str, body: ContactFormData, services: AppServicesDep, _: Admin):
    return services.guesthouses.add_contact(id, body.to_in())


@router.delete(
    "/guesthouses/{id}/contacts/{position}",
    tags=["Admin: catalog"],
    response_model=GuestHouse,
    summary="Remove the contact at this position (0 is the first)",
)
def delete_contact(id: str, position: int, services: AppServicesDep, _: Admin):
    return services.guesthouses.delete_contact(id, position)


@router.post(
    "/guesthouses/{id}/rooms/{room_id}/bookings",
    tags=["Bookings"],
    response_model=Booking,
    status_code=status.HTTP_201_CREATED,
    summary="Visitor: reserve one room for the nights from arrival to departure for 20 minutes until paid",
    description="Create one `Idempotency-Key` per booking attempt and send the same one again on every retry until a "
    "response arrives; never a new one per send. A key already used answers 409 DUPLICATE_REQUEST. "
    "A night already taken: 409 CAPACITY_EXCEEDED.",
)
def reserve_room(
    id: str,
    room_id: str,
    query: Annotated[StayQuery, Query()],
    services: AppServicesDep,
    actor: Actor,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
):
    return services.bookings.reserve_room(id, room_id, query.arrival, query.departure, actor, idempotency_key)
