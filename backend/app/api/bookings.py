from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, Query, status

from ..models.summaries import BookingRef
from ..models.entities import Booking
from ..models.enums import BookingStatus
from .dependencies import Actor, AppServicesDep
from .forms import BookingQuery

router = APIRouter()


@router.post(
    "/bookings",
    tags=["Bookings"],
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
    tags=["Bookings"],
    response_model=list[BookingRef],
    summary="Soonest first. Visitors: their own. Guides: one of their tours. Desk: all, or one of visitor_id, listing_id, status",
)
def list_bookings(
    services: AppServicesDep,
    actor: Actor,
    visitor_id: str | None = None,
    listing_id: str | None = None,
    status: BookingStatus | None = None,
):
    return services.bookings.list_bookings(actor, visitor_id, listing_id, status)


@router.get(
    "/bookings/{id}",
    tags=["Bookings"],
    summary="One booking (its visitor, the tour guide or the desk)",
    response_model=Booking,
)
def get_booking(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.get(id, actor)


@router.post(
    "/bookings/{id}/pay", tags=["Bookings"], response_model=Booking, summary="Simulated payment: the Pay button"
)
def pay(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.pay(id, actor)


@router.post(
    "/bookings/{id}/cancel",
    tags=["Bookings"],
    response_model=Booking,
    summary="Unbook; `refund_amount` follows the 48-hour rule (desk: always full)",
)
def cancel(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.cancel(id, actor)


@router.post(
    "/bookings/{id}/attend",
    tags=["Bookings"],
    response_model=Booking,
    summary="Guide: visitor is present on the tour. Desk: guest arrived",
)
def attend(id: str, services: AppServicesDep, actor: Actor):
    return services.bookings.attend(id, actor)
