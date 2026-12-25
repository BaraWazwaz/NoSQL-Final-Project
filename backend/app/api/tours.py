from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, status

from ..models.common import Page
from ..models.entities import Tour, TourView
from ..models.enums import ListingType, TourStatus
from .deps import Actor, C, Paging
from .forms import TourFormData

router = APIRouter(tags=["tours"])


@router.get("/tours", response_model=Page[TourView], summary="Filter by name, site_id, guide_id, status (repeatable); newest first optional")
def list_tours(c: C, _: Actor, page: Paging, name: str | None = None, site_id: str | None = None, guide_id: str | None = None,
               status: Annotated[list[TourStatus] | None, Query()] = None, newest_first: bool = False):
    p = c.tours.list(site_id, guide_id, status, name, newest_first, page.limit, page.offset)
    return {**p.model_dump(), "items": [c.tours.view(t) for t in p.items]}


@router.get("/tours/{id}", response_model=TourView, summary="Detail; counts as a view")
def get_tour(id: str, c: C, _: Actor):
    view = c.tours.view(c.tours.get(id))
    c.analytics.view(ListingType.TOUR, id)
    return view


@router.post("/tours", response_model=Tour, status_code=status.HTTP_201_CREATED, summary="Guide: create a tour (you are its guide)")
def create_tour(body: TourFormData, c: C, actor: Actor):
    return c.tours.create(body.to_in(), actor)


@router.put("/tours/{id}", response_model=Tour, summary="Guide: edit your own SCHEDULED tour")
def update_tour(id: str, body: TourFormData, c: C, actor: Actor):
    return c.tours.update(id, body.to_in(), actor)


@router.post("/tours/{id}/start", response_model=Tour, summary="Guide: SCHEDULED -> RUNNING (register present visitors first)")
def start_tour(id: str, c: C, actor: Actor):
    return c.tours.start(id, actor)


@router.post("/tours/{id}/complete", response_model=Tour, summary="Guide: RUNNING -> COMPLETED")
def complete_tour(id: str, c: C, actor: Actor):
    return c.tours.complete(id, actor)


@router.post("/tours/{id}/cancel", summary="Guide (or Desk): abort a SCHEDULED or RUNNING tour; every booking is refunded in full")
def cancel_tour(id: str, c: C, actor: Actor):
    tour, n = c.tours.cancel(id, actor)
    return {"tour": tour, "bookings_cancelled": n}
