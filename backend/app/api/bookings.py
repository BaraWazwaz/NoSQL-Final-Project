from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter

from ..models.summaries import BookingRef
from ..models.entities import Booking
from ..models.enums import BookingStatus
from .dependencies import Actor, AppServicesDep

router = APIRouter()


@router.get(
    "/bookings",
    tags=["Bookings"],
    response_model=list[BookingRef],
    summary="Desk and admin: every booking, soonest first; filter by one of visitor_id, listing_id, status; from_date and to_date bound the start",
)
def list_bookings(
    services: AppServicesDep,
    actor: Actor,
    visitor_id: str | None = None,
    listing_id: str | None = None,
    status: BookingStatus | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
):
    return services.bookings.list_all(actor, visitor_id, listing_id, status, from_date, to_date)


@router.get(
    "/bookings/mine",
    tags=["Bookings"],
    response_model=list[BookingRef],
    summary="The signed-in visitor's own bookings, soonest first",
)
def my_bookings(services: AppServicesDep, actor: Actor):
    return services.bookings.mine(actor)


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
