from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Header, Query, status

from ..models.common import Lang, Page
from ..models.entities import Booking
from ..models.enums import BookableType, BookingStatus
from .dependencies import Actor, AppServicesDep, Paging
from .forms import BookingQuery

router = APIRouter(tags=["bookings"])


@router.post(
    "/bookings",
    response_model=Booking,
    status_code=status.HTTP_201_CREATED,
    summary="Reserve a tour seat or a guesthouse room (all details in the query)",
    description="Holds the seat or nights for 20 minutes until paid. Send a fresh `Idempotency-Key` per attempt: "
    "a key already used answers 409 DUPLICATE_REQUEST. Nothing free: 409 CAPACITY_EXCEEDED.",
)
def reserve(
    query: Annotated[BookingQuery, Query()],
    services: AppServicesDep,
    actor: Actor,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
):
    return services.bookings.create(query.to_in(), actor, idempotency_key)


@router.get(
    "/bookings",
    response_model=Page[Booking],
    summary="Visitors: their own. Guides: one of their tours. Desk: all, filter by visitor_id",
)
def list_bookings(
    services: AppServicesDep,
    actor: Actor,
    page: Paging,
    visitor_id: str | None = None,
    listing_id: str | None = None,
    listing_type: Annotated[
        list[BookableType] | None, Query(description="Repeat to include tours and guesthouses")
    ] = None,
    status: Annotated[list[BookingStatus] | None, Query()] = None,
    name: Annotated[str | None, Query(max_length=100)] = None,
    min_price: Annotated[int | None, Query(ge=0)] = None,
    max_price: Annotated[int | None, Query(ge=0)] = None,
    starts_from: datetime | None = None,
    starts_to: datetime | None = None,
    sort: Literal["newest", "oldest", "name"] = "newest",
    lang: Lang = "ar",
):
    return services.bookings.list_page(
        actor,
        visitor_id=visitor_id,
        listing_id=listing_id,
        listing_types=listing_type,
        statuses=status,
        name=name,
        min_price=min_price,
        max_price=max_price,
        starts_from=starts_from,
        starts_to=starts_to,
        sort=sort,
        lang=lang,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/bookings/{id}", response_model=Booking)
def get_booking(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.get(id, actor)


@router.post("/bookings/{id}/pay", response_model=Booking, summary="Simulated payment: the Pay button")
def pay(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.pay(id, actor)


@router.post(
    "/bookings/{id}/cancel",
    response_model=Booking,
    summary="Unbook; `refund_amount` follows the 48-hour rule (desk: always full)",
)
def cancel(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.cancel(id, actor)


@router.post(
    "/bookings/{id}/attend",
    response_model=Booking,
    summary="Guide: visitor is present on the tour. Desk: guest arrived",
)
def attend(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.attend(id, actor)
