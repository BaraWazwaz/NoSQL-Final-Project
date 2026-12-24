from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, Response, status

from ..models.common import Page
from ..models.entities import Booking, BookingIn
from ..models.enums import BookingStatus
from .deps import Actor, C, Paging

router = APIRouter(tags=["bookings"])


@router.post("/bookings", response_model=Booking, status_code=status.HTTP_201_CREATED,
             summary="Book a tour or a guesthouse room (creates a PENDING_PAYMENT booking valid for 20 minutes)",
             description="Requires an `Idempotency-Key` header (8-128 chars, e.g. a UUID generated when the form opens). "
                         "Repeating the same request with the same key returns the original booking with 200 and "
                         "`Idempotent-Replayed: true`. Errors: 409 CAPACITY_EXCEEDED, DUPLICATE_BOOKING, IDEMPOTENCY_KEY_REUSED.")
def create_booking(body: BookingIn, response: Response, c: C, actor: Actor,
                   idempotency_key: Annotated[str, Header(alias="Idempotency-Key")]):
    booking, replayed = c.bookings.create(body, actor, idempotency_key)
    if replayed:
        response.status_code = status.HTTP_200_OK
        response.headers["Idempotent-Replayed"] = "true"
    return booking


@router.get("/bookings", response_model=Page[Booking],
            summary="Visitors: their own. Guides: bookings of their tours. Desk/Admin: all.")
def list_bookings(c: C, actor: Actor, page: Paging, listing_id: str | None = None, status: BookingStatus | None = None):
    return c.bookings.list(actor, listing_id, status, page.limit, page.offset)


@router.get("/bookings/{id}", response_model=Booking)
def get_booking(id: str, c: C, actor: Actor):
    return c.bookings.get(id, actor)


@router.post("/bookings/{id}/pay", response_model=Booking, summary="Simulated payment (the client's Pay button). PENDING_PAYMENT -> PAID")
def pay(id: str, c: C, actor: Actor):
    return c.bookings.pay(id, actor)


@router.post("/bookings/{id}/cancel", response_model=Booking,
             summary="Unbook. Visitors: full refund until 48h before the start, none after. Desk: always full refund.")
def cancel(id: str, c: C, actor: Actor):
    return c.bookings.cancel(id, actor)


@router.post("/bookings/{id}/attend", response_model=Booking,
             summary="Record attendance: the tour's guide (tours) or the desk (tours and guesthouse arrivals). PAID -> ATTENDED")
def attend(id: str, c: C, actor: Actor):
    return c.bookings.attend(id, actor)


@router.get("/bookings/{id}/reviewable", summary="What this attended booking can review, and whether it already has")
def reviewable(id: str, c: C, actor: Actor):
    b = c.bookings.get(id, actor)
    if b.status != BookingStatus.ATTENDED:
        return []
    out = []
    for t, tid in sorted(c.reviews.allowed_targets(b)):
        done = c.reviews.reviews.find(f"rev_{b.id}_{t}_{tid}")
        out.append({"target_type": t, "target_id": tid, "review_id": done.id if done else None})
    return out
