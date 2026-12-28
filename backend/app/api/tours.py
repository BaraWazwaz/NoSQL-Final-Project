from __future__ import annotations

from datetime import datetime

from typing import Annotated

from fastapi import APIRouter, Header, status

from ..models.summaries import BookingRef, TourRef
from ..models.entities import Booking, Tour, TourDetails, VisitorRef
from ..models.enums import ListingType, TourStatus
from .dependencies import Actor, AppServicesDep
from .forms import TourFormData

router = APIRouter()


@router.get(
    "/tours",
    tags=["Tours"],
    response_model=list[TourRef],
    summary="Soonest first; filter by site_id or status (not both); from_date and to_date bound the start",
)
def list_tours(
    services: AppServicesDep,
    actor: Actor,
    site_id: str | None = None,
    status: TourStatus | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
):
    return services.tours.list_tours(site_id, status, from_date, to_date)


@router.get(
    "/tours/{id}",
    tags=["Tours"],
    response_model=Tour,
    summary="The tour as stored, with its participants (for edit forms): its guide, desk and admin; counts nothing",
)
def get_tour(id: str, services: AppServicesDep, actor: Actor):
    return services.tours.record(id, actor)


@router.get(
    "/tours/{id}/details",
    tags=["Tours"],
    response_model=TourDetails,
    summary="The tour page for anybody: seats taken and left, whether you hold one, never who holds the others; counts a view",
)
def tour_details(id: str, services: AppServicesDep, actor: Actor):
    details = services.tours.details(id, actor)
    services.analytics.view(ListingType.TOUR, id)
    return details


@router.get(
    "/tours/{id}/participants",
    tags=["Tours"],
    response_model=list[VisitorRef],
    summary="Who holds a seat: the tour's guide, desk and admin",
)
def tour_participants(id: str, services: AppServicesDep, actor: Actor):
    return services.tours.participants(id, actor)


@router.post(
    "/tours",
    tags=["Tours"],
    response_model=Tour,
    status_code=status.HTTP_201_CREATED,
    summary="Guide: create a tour (you are its guide)",
)
def create_tour(body: TourFormData, services: AppServicesDep, actor: Actor):
    return services.tours.create(body.to_in(), actor)


@router.put("/tours/{id}", tags=["Tours"], response_model=Tour, summary="Guide: edit your own SCHEDULED tour")
def update_tour(id: str, body: TourFormData, services: AppServicesDep, actor: Actor):
    return services.tours.update(id, body.to_in(), actor)


@router.post(
    "/tours/{id}/start",
    tags=["Tours"],
    response_model=Tour,
    summary="Guide: SCHEDULED to RUNNING (mark present visitors first)",
)
def start_tour(id: str, services: AppServicesDep, actor: Actor):
    return services.tours.start(id, actor)


@router.post("/tours/{id}/complete", tags=["Tours"], response_model=Tour, summary="Guide: RUNNING to COMPLETED")
def complete_tour(id: str, services: AppServicesDep, actor: Actor):
    return services.tours.complete(id, actor)


@router.post("/tours/{id}/cancel", tags=["Tours"], summary="Guide or desk: abort a tour; everyone is refunded in full")
def cancel_tour(id: str, services: AppServicesDep, actor: Actor):
    tour, count = services.tours.cancel(id, actor)
    return {"tour": tour, "bookings_cancelled": count}


@router.post(
    "/tours/{id}/bookings",
    tags=["Bookings"],
    response_model=Booking,
    status_code=status.HTTP_201_CREATED,
    summary="Visitor: reserve one seat on a tour for 20 minutes until paid",
    description="Create one `Idempotency-Key` per booking attempt and send the same one again on every retry until a "
    "response arrives; never a new one per send. A key already used answers 409 DUPLICATE_REQUEST. "
    "No seat left: 409 CAPACITY_EXCEEDED.",
)
def reserve_seat(
    id: str,
    services: AppServicesDep,
    actor: Actor,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
):
    return services.bookings.reserve_seat(id, actor, idempotency_key)


@router.get(
    "/tours/{id}/bookings",
    tags=["Bookings"],
    response_model=list[BookingRef],
    summary="The bookings of one tour, soonest first: its guide, desk and admin",
)
def tour_bookings(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.of_tour(id, actor)
