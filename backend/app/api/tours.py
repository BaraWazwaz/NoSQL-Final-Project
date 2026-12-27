from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, status

from ..models.summaries import TourRef
from ..models.entities import Tour, TourDetails, VisitorRef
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
