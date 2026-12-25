from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Header, Query, Response, status

from ..models.common import Lang, Page
from ..models.entities import Booking
from ..models.enums import BookableType, BookingStatus
from .deps import Actor, C, Paging
from .forms import BookingFormData

router = APIRouter(tags=["bookings"])


@router.post("/bookings", response_model=Booking, status_code=status.HTTP_201_CREATED,
             summary="Book a tour or a guesthouse room: PENDING_PAYMENT for 20 minutes",
             description="Needs an `Idempotency-Key` header (8-128 chars). The same request with the same key returns the original "
                         "booking with 200 and `Idempotent-Replayed: true`. 409 codes: CAPACITY_EXCEEDED (no seats or rooms left in "
                         "that range), DUPLICATE_BOOKING, IDEMPOTENCY_KEY_REUSED.")
def create_booking(body: BookingFormData, response: Response, c: C, actor: Actor, idempotency_key: Annotated[str, Header(alias="Idempotency-Key")]):
    booking, replayed = c.bookings.create(body.to_in(), actor, idempotency_key)
    if replayed:
        response.status_code = status.HTTP_200_OK
        response.headers["Idempotent-Replayed"] = "true"
    return booking


@router.get("/bookings", response_model=Page[Booking],
            summary="Visitors: their own. Guides: one of their tours (listing_id). Desk: everything, filter by account_id")
def list_bookings(c: C, actor: Actor, page: Paging, account_id: str | None = None, listing_id: str | None = None,
                  listing_type: Annotated[list[BookableType] | None, Query(description="Repeat to include both tours and guesthouses")] = None,
                  status: Annotated[list[BookingStatus] | None, Query()] = None, name: str | None = None,
                  min_price: int | None = None, max_price: int | None = None,
                  starts_from: datetime | None = None, starts_to: datetime | None = None,
                  sort: Literal["newest", "oldest", "name"] = "newest", lang: Lang = "ar"):
    return c.bookings.list(actor, account_id=account_id, listing_id=listing_id, listing_types=listing_type, statuses=status, name=name,
                           min_price=min_price, max_price=max_price, starts_from=starts_from, starts_to=starts_to,
                           sort=sort, lang=lang, limit=page.limit, offset=page.offset)


@router.get("/bookings/{id}", response_model=Booking)
def get_booking(id: str, c: C, actor: Actor):
    return c.bookings.get(id, actor)


@router.post("/bookings/{id}/pay", response_model=Booking, summary="Simulated payment (the Pay button): PENDING_PAYMENT -> PAID")
def pay(id: str, c: C, actor: Actor):
    return c.bookings.pay(id, actor)


@router.post("/bookings/{id}/cancel", response_model=Booking, summary="Unbook; `refund_amount` follows the 48-hour policy (Desk: always full)")
def cancel(id: str, c: C, actor: Actor):
    return c.bookings.cancel(id, actor)


@router.post("/bookings/{id}/attend", response_model=Booking,
             summary="Guide: mark a visitor present on a tour. Desk: report a guesthouse arrival")
def attend(id: str, c: C, actor: Actor):
    return c.bookings.attend(id, actor)
