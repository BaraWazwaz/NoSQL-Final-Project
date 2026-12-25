"""Booking lifecycle (details in the backend README):

  create -> PENDING_PAYMENT (20 min) -> pay -> PAID -> attend -> ATTENDED
              |  \\-> EXPIRED (unpaid)      \\-> cancel -> CANCELLED (refund by policy)
              \\-> cancel -> CANCELLED
Bookings are immutable: to change one, cancel it and book again.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Collection
from datetime import datetime, timedelta
from typing import Literal

from ..errors import BookingExpired, Conflict, Forbidden, Invalid, NotFound
from ..models.common import Lang, Page
from ..models.entities import Account, Booking, BookingIn
from ..models.enums import BookableType, BookingStatus, Role, TourStatus
from .analytics import AnalyticsService
from .base import Ctx, has_role, load_tour, new_id, page_of

ACTIVE = (BookingStatus.PENDING_PAYMENT, BookingStatus.PAID)


class BookingService:
    def __init__(self, ctx: Ctx, analytics: AnalyticsService):
        self.ctx, self.r, self.analytics = ctx, ctx.r, analytics

    # ----------------------------------------------------------------- create
    def create(self, data: BookingIn, actor: Account, idempotency_key: str) -> tuple[Booking, bool]:
        """Returns (booking, replayed): replayed is True when the key was already used with the same request."""
        if actor.role != Role.VISITOR:
            raise Forbidden("Only visitors can book")
        self.expire_due()
        if not 8 <= len(idempotency_key) <= 128:
            raise Invalid("Idempotency-Key must be 8-128 characters")
        now = self.ctx.now()
        start, end, guests, capacity, amount, title, room_type_id = self._price(data, now)
        booking = Booking(
            id=new_id("bk"), account_id=actor.id, listing_type=data.listing_type, listing_id=data.listing_id, listing_title=title,
            room_type_id=room_type_id, units=data.units, guests=guests, window_start=start, window_end=end, total_amount=amount,
            status=BookingStatus.PENDING_PAYMENT, idempotency_key=idempotency_key, created_at=now,
            fingerprint=hashlib.sha256(json.dumps(data.model_dump(mode="json"), sort_keys=True).encode()).hexdigest(),
            expires_at=min(now + timedelta(minutes=self.ctx.settings.pending_payment_ttl_minutes), start),
        )
        stored, replayed = self.r.bookings.reserve(booking, capacity, now)
        if not replayed:
            self.analytics.record(self.analytics.booking_events(stored, +1, now))
        return stored, replayed

    def _price(self, data: BookingIn, now: datetime):
        if data.listing_type == BookableType.TOUR:
            tour = self.r.tours.get(data.listing_id)
            if tour is None:
                raise NotFound("Tour not found")
            if tour.status != TourStatus.SCHEDULED:
                raise Conflict(f"Tour is {tour.status} and cannot be booked")
            if data.room_type_id or data.arrival or data.departure or data.guests:
                raise Invalid("room_type_id, guests, arrival and departure are for guesthouse bookings")
            if data.units > tour.capacity:
                raise Invalid(f"A tour holds at most {tour.capacity} people")
            return tour.starts_at, tour.ends_at, data.units, tour.capacity, data.units * tour.price_per_person, tour.title, None
        house = self.r.guesthouses.get(data.listing_id)
        if house is None:
            raise NotFound("Guesthouse not found")
        if not (data.room_type_id and data.arrival and data.departure):
            raise Invalid("Guesthouse bookings need room_type_id, arrival and departure")
        if data.arrival <= now:
            raise Invalid("arrival must be in the future")
        if data.departure <= data.arrival:
            raise Invalid("departure must be after arrival")
        room = next((x for x in house.room_types if x.id == data.room_type_id), None)
        if room is None:
            raise Invalid(f"Unknown room type '{data.room_type_id}'")
        if data.units > room.rooms_total:
            raise Invalid(f"This house has only {room.rooms_total} rooms of this type")
        guests = data.guests or data.units * room.persons_per_room
        if guests > data.units * room.persons_per_room:
            raise Invalid(f"{data.units} room(s) hold at most {data.units * room.persons_per_room} guests")
        nights = max(1, math.ceil((data.departure - data.arrival).total_seconds() / 86400))
        return data.arrival, data.departure, guests, room.rooms_total, data.units * nights * room.price_per_night, house.name, room.id

    # -------------------------------------------------------------- read side
    def get(self, id: str, actor: Account) -> Booking:
        self.expire_due()
        if (b := self.r.bookings.get(id)) is None:
            raise NotFound("Booking not found")
        if b.account_id != actor.id and not has_role(actor, Role.DESK) and not self._guide_of(b, actor):
            raise Forbidden("Not your booking")
        return b

    def _guide_of(self, b: Booking, actor: Account) -> bool:
        t = self.r.tours.get(b.listing_id) if b.listing_type == BookableType.TOUR else None
        return actor.role == Role.GUIDE and t is not None and t.guide_id == actor.id

    def list(self, actor: Account, *, account_id: str | None, listing_id: str | None, listing_types: Collection[str] | None,
             statuses: Collection[BookingStatus] | None, name: str | None, min_price: int | None, max_price: int | None,
             starts_from: datetime | None, starts_to: datetime | None, sort: Literal["newest", "oldest", "name"], lang: Lang, limit: int, offset: int) -> Page[Booking]:
        """Visitors see their own; guides see the bookings of their own tours (listing_id required); the desk sees all."""
        self.expire_due()
        if actor.role == Role.VISITOR:
            account_id = actor.id
        elif actor.role == Role.GUIDE:
            tour = self.r.tours.get(listing_id) if listing_id else None
            if tour is None or tour.guide_id != actor.id:
                raise Forbidden("Guides list the bookings of one of their own tours: pass its listing_id")
        elif not has_role(actor, Role.DESK):
            raise Forbidden("This role has no bookings")
        return page_of(lambda n, o: self.r.bookings.list(
            account_id=account_id, listing_id=listing_id, listing_types=listing_types, statuses=statuses, name=name,
            min_price=min_price, max_price=max_price, starts_from=starts_from, starts_to=starts_to, sort=sort, lang=lang,
            limit=n, offset=o), limit, offset)

    # ------------------------------------------------------------- transitions
    def pay(self, id: str, actor: Account) -> Booking:
        """Simulated payment: the client's Pay button. No payment logic."""
        b = self.get(id, actor)
        if b.account_id != actor.id:
            raise Forbidden("Not your booking")
        if b.status == BookingStatus.EXPIRED:
            raise BookingExpired("The payment window has passed; book again")
        return self.r.bookings.transition(id, [BookingStatus.PENDING_PAYMENT], {"status": BookingStatus.PAID, "paid_at": self.ctx.now(), "expires_at": None})

    def cancel(self, id: str, actor: Account) -> Booking:
        """'Unbook'. Visitors follow the refund policy; the desk always refunds in full."""
        b = self.get(id, actor)
        by_desk = has_role(actor, Role.DESK)
        if b.account_id != actor.id and not by_desk:
            raise Forbidden("Not your booking")
        now = self.ctx.now()
        if b.listing_type == BookableType.TOUR:
            if load_tour(self.r, b.listing_id).status != TourStatus.SCHEDULED:
                raise Conflict("The tour has already started or ended; its bookings can no longer be cancelled")
        elif b.window_start <= now:
            raise Conflict("The stay has already started")
        full_refund_until = b.window_start - timedelta(hours=self.ctx.settings.full_refund_hours_before_start)
        refund = b.total_amount if b.status == BookingStatus.PAID and (by_desk or now <= full_refund_until) else 0
        return self._cancel(id, ACTIVE, actor.id, refund, now)

    def _cancel(self, id: str, expected, by: str, refund: int, now: datetime) -> Booking:
        b = self.r.bookings.transition(id, expected, {"status": BookingStatus.CANCELLED, "cancelled_at": now, "cancelled_by": by, "refund_amount": refund})
        self.analytics.record(self.analytics.booking_events(b, -1, now))
        return b

    def cancel_all_for_tour(self, tour_id: str) -> int:
        """The tour was aborted or cancelled: everybody is refunded in full (whatever was paid)."""
        now, n = self.ctx.now(), 0
        for b in self.r.bookings.active_for_listing(tour_id):
            paid = b.status in (BookingStatus.PAID, BookingStatus.ATTENDED)
            self._cancel(b.id, (b.status,), "system", b.total_amount if paid else 0, now)
            n += 1
        return n

    def attend(self, id: str, actor: Account) -> Booking:
        """Guide: registers a present visitor (tour SCHEDULED or RUNNING). Desk: reports a guesthouse arrival."""
        b = self.get(id, actor)
        if b.listing_type == BookableType.TOUR:
            if not (self._guide_of(b, actor) or has_role(actor, Role.DESK)):
                raise Forbidden("Only the tour's guide or the desk can register attendance")
            if (status := load_tour(self.r, b.listing_id).status) not in (TourStatus.SCHEDULED, TourStatus.RUNNING):
                raise Conflict(f"The tour is {status}")
        else:
            if not has_role(actor, Role.DESK):
                raise Forbidden("Only the desk can report a guesthouse arrival")
            if b.window_start > self.ctx.now():
                raise Conflict("The stay has not started yet")
        b = self.r.bookings.transition(id, [BookingStatus.PAID], {"status": BookingStatus.ATTENDED, "attended_at": self.ctx.now()})
        self.analytics.record(self.analytics.attendance_events(b))
        return b

    def expire_due(self) -> None:
        """Unpaid bookings past their 20 minutes become EXPIRED. Their seats were already free (an expired hold does not count);
        this only fixes the status, so it runs whenever bookings are read instead of on a timer."""
        for b in self.r.bookings.expire_due(self.ctx.now()):
            self.analytics.record(self.analytics.booking_events(b, -1, self.ctx.now()))
