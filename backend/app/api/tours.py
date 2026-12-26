from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, status

from ..models.entities import Account, Tour, TourView
from ..models.enums import ListingType, Role, TourStatus
from .dependencies import Actor, AppServicesDep
from .forms import TourFormData

router = APIRouter()


def seen_by(view: TourView, actor: Account) -> TourView:
    """Who holds a seat is for the tour's guide and the staff only; other visitors see just `seats_left`."""
    if actor.role in (Role.DESK, Role.ADMIN) or actor.id == view.guide.id:
        return view
    return view.model_copy(update={"participants": []})


@router.get(
    "/tours",
    tags=["Tours"],
    response_model=list[TourView],
    summary="Soonest first; filter by one of site_id, guide_id, status; from_date hides earlier tours",
)
def list_tours(
    services: AppServicesDep,
    actor: Actor,
    site_id: str | None = None,
    guide_id: str | None = None,
    status: TourStatus | None = None,
    from_date: datetime | None = None,
):
    tours = services.tours.list_tours(site_id, guide_id, status, from_date)
    return [seen_by(services.tours.view(t), actor) for t in tours]


@router.get("/tours/{id}", tags=["Tours"], response_model=TourView, summary="Detail; counts as a view")
def get_tour(id: str, services: AppServicesDep, actor: Actor):
    view = seen_by(services.tours.view(services.tours.get(id)), actor)
    services.analytics.view(ListingType.TOUR, id)
    return view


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
