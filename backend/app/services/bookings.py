"""Booking lifecycle. Rules (details in docs/DESIGN.md):

  create -> PENDING_PAYMENT (20 min) -> pay -> PAID -> attend -> ATTENDED
               |  \\-> EXPIRED (unpaid)      \\-> cancel -> CANCELLED (refund by policy)
               \\-> cancel -> CANCELLED
Bookings are immutable: to change one, cancel it and book again.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import timedelta

from ..controllers.document_store import Filter
from ..errors import BookingExpired, Conflict, Forbidden, Invalid, NotFound
from ..models.common import Page, paginate
from ..models.entities import Account, Booking, BookingIn, GuestHouse, Tour
from ..models.enums import BookableType, BookingStatus, Role, TourStatus
from .accounts import AccountService
from .analytics import AnalyticsService
from .base import Ctx, Repo, has_role, new_id
from .catalog.tours import TourService, status_at

ACTIVE = (BookingStatus.PENDING_PAYMENT.value, BookingStatus.PAID.value)


class BookingService:
    def __init__(self, ctx: Ctx, analytics: AnalyticsService, tour_service: TourService, accounts: AccountService):
        self.ctx, self.analytics, self.tour_service, self.accounts = ctx, analytics, tour_service, accounts
        self.bookings = Repo(ctx, "bookings", Booking)
        self.tours = Repo(ctx, "tours", Tour)
        self.guesthouses = Repo(ctx, "guesthouses", GuestHouse)

    # ----------------------------------------------------------------- create
    def create(self, data: BookingIn, actor: Account, idempotency_key: str) -> tuple[Booking, bool]:
        """Returns (booking, replayed). `replayed` is True when the key was already used with the same request."""
        if actor.role != Role.VISITOR:
            raise Forbidden("Only visitors can book")
        if not 8 <= len(idempotency_key) <= 128:
            raise Invalid("Idempotency-Key must be 8-128 characters")
        now = self.ctx.now()
        start, end, units, guests, capacity, amount, title, room_type_id = self._price(data)
        fingerprint = hashlib.sha256(
            json.dumps(data.model_dump(mode="json"), sort_keys=True).encode()
        ).hexdigest()
        booking = Booking(
            id=new_id("bk"), account_id=actor.id, listing_type=data.listing_type, listing_id=data.listing_id,
            listing_title=title, room_type_id=room_type_id, units=units, guests=guests,
            window_start=start, window_end=end, total_amount=amount,
            status=BookingStatus.PENDING_PAYMENT, idempotency_key=idempotency_key, fingerprint=fingerprint,
            created_at=now,
            expires_at=min(now + timedelta(minutes=self.ctx.settings.pending_payment_ttl_minutes), start),
        )
        stored, replayed = self.ctx.store.reserve_booking(booking.model_dump(mode="python"), capacity=capacity, now=now)
        result = Booking.model_validate(stored)
        if not replayed:
            self.analytics.record_booking(result, self.analytics.site_ids_of(result), +1)
        return result, replayed

    def _price(self, data: BookingIn):
        now = self.ctx.now()
        if data.listing_type == BookableType.TOUR:
            tour = self.tours.get(data.listing_id)
            current = status_at(tour, now)
            if current == TourStatus.CANCELLED:
                raise Conflict("Tour is cancelled")
            if current != TourStatus.SCHEDULED:
                raise Conflict(f"Tour is {current} and can no longer be booked")
            if data.room_type_id or data.arrival or data.departure or data.guests:
                raise Invalid("room_type_id, guests, arrival and departure are for guesthouse bookings")
            if data.units > tour.capacity:
                raise Invalid(f"A tour holds at most {tour.capacity} people")
            return (tour.starts_at, tour.ends_at, data.units, data.units, tour.capacity,
                    data.units * tour.price_per_person, tour.title, None)
        house = self.guesthouses.get(data.listing_id)
        if not (data.room_type_id and data.arrival and data.departure):
            raise Invalid("Guesthouse bookings need room_type_id, arrival and departure")
        if data.arrival <= now:
            raise Invalid("arrival must be in the future")
        if data.departure <= data.arrival:
            raise Invalid("departure must be after arrival")
        room = next((r for r in house.room_types if r.id == data.room_type_id), None)
        if room is None:
            raise Invalid(f"Unknown room type '{data.room_type_id}'")
        if data.units > room.rooms_total:
            raise Invalid(f"This house has only {room.rooms_total} rooms of this type")
        guests = data.guests or data.units * room.persons_per_room
        if guests > data.units * room.persons_per_room:
            raise Invalid(f"{data.units} room(s) hold at most {data.units * room.persons_per_room} guests")
        nights = max(1, math.ceil((data.departure - data.arrival).total_seconds() / 86400))
        return (data.arrival, data.departure, data.units, guests, room.rooms_total,
                data.units * nights * room.price_per_night, house.name, room.id)

    # -------------------------------------------------------------- read side
    def get(self, id: str, actor: Account) -> Booking:
        b = self.bookings.get(id)
        self._can_view(b, actor)
        return b

    def _can_view(self, b: Booking, actor: Account) -> None:
        if b.account_id == actor.id or has_role(actor, Role.DESK):
            return
        if actor.role == Role.GUIDE and b.listing_type == BookableType.TOUR:
            tour = self.tours.find(b.listing_id)
            if tour and tour.guide_id == actor.id:
                return
        raise Forbidden("Not your booking")

    def list(self, actor: Account, listing_id: str | None, status: BookingStatus | None, limit: int, offset: int) -> Page[Booking]:
        filters = []
        if status:
            filters.append(Filter("status", "==", status.value))
        if has_role(actor, Role.DESK):
            if listing_id:
                filters.append(Filter("listing_id", "==", listing_id))
            rows = self.bookings.query(*filters)
        elif actor.role == Role.GUIDE:
            tours = self.tours.query(Filter("guide_id", "==", actor.id))
            ids = {t.id for t in tours if not listing_id or t.id == listing_id}
            rows = [b for tid in ids for b in self.bookings.query(Filter("listing_id", "==", tid), *filters)]
        elif actor.role == Role.VISITOR:
            filters.append(Filter("account_id", "==", actor.id))
            if listing_id:
                filters.append(Filter("listing_id", "==", listing_id))
            rows = self.bookings.query(*filters)
        else:
            raise Forbidden("This role has no bookings")
        rows.sort(key=lambda b: b.created_at, reverse=True)
        return paginate(rows, limit, offset)

    # ------------------------------------------------------------- transitions
    def pay(self, id: str, actor: Account) -> Booking:
        """Simulated payment: the client's 'pay' button calls this. No payment logic."""
        b = self.bookings.get(id)
        if b.account_id != actor.id:
            raise Forbidden("Not your booking")
        now = self.ctx.now()
        if b.status == BookingStatus.PENDING_PAYMENT and b.expires_at <= now:
            self.sweep()
            raise BookingExpired("The 20 minute payment window has passed; book again")
        updated = self.ctx.store.transition_booking(
            id, expected=[BookingStatus.PENDING_PAYMENT.value],
            changes={"status": BookingStatus.PAID.value, "paid_at": now, "expires_at": None},
        )
        return Booking.model_validate(updated)

    def cancel(self, id: str, actor: Account, system: bool = False) -> Booking:
        """'Unbook'. Visitors follow the refund policy; the desk and the system always refund in full."""
        b = self.bookings.get(id)
        by_desk = system or has_role(actor, Role.DESK)
        if b.account_id != actor.id and not by_desk:
            raise Forbidden("Not your booking")
        now = self.ctx.now()
        if b.window_start <= now:
            raise Conflict("The booking has already started and can no longer be cancelled")
        paid = b.status == BookingStatus.PAID
        full_refund_deadline = b.window_start - timedelta(hours=self.ctx.settings.full_refund_hours_before_start)
        refund = b.total_amount if paid and (by_desk or now <= full_refund_deadline) else 0
        updated = self.ctx.store.transition_booking(
            id, expected=ACTIVE,
            changes={"status": BookingStatus.CANCELLED.value, "cancelled_at": now,
                     "cancelled_by": "system" if system else actor.id, "refund_amount": refund,
                     },
        )
        result = Booking.model_validate(updated)
        self.analytics.record_booking(result, self.analytics.site_ids_of(result), -1)
        return result

    def attend(self, id: str, actor: Account) -> Booking:
        """The guide marks a tour visit; the desk reports a guesthouse arrival (or marks any visit)."""
        b = self.bookings.get(id)
        if b.listing_type == BookableType.TOUR:
            tour = self.tours.get(b.listing_id)
            if not (has_role(actor, Role.DESK) or (actor.role == Role.GUIDE and actor.id == tour.guide_id)):
                raise Forbidden("Only the tour's guide or the desk can record attendance")
        elif not has_role(actor, Role.DESK):
            raise Forbidden("Only the desk can report a guesthouse arrival")
        now = self.ctx.now()
        if b.window_start > now:
            raise Conflict("The visit has not started yet")
        updated = self.ctx.store.transition_booking(
            id, expected=[BookingStatus.PAID.value],
            changes={"status": BookingStatus.ATTENDED.value, "attended_at": now},
        )
        result = Booking.model_validate(updated)
        self.analytics.record_attendance(result, self.analytics.site_ids_of(result))
        if (visitor := self.accounts.repo.find(result.account_id)):
            self.accounts.reindex(visitor)  # their taste profile now includes what they attended
        return result

    def cancel_tour(self, tour_id: str, actor: Account) -> int:
        """Cancel a tour and every active booking on it (full refunds). Returns the number of bookings cancelled."""
        tour = self.tours.get(tour_id)
        tour.status = status_at(tour, self.ctx.now())
        self.tour_service.mark_cancelled(tour)  # only a SCHEDULED tour can be cancelled
        n = 0
        for b in self.bookings.query(Filter("listing_id", "==", tour_id)):
            if b.status in ACTIVE:
                try:
                    self.cancel(b.id, actor, system=True)
                    n += 1
                except (Conflict, NotFound):
                    pass
        self.ctx.invalidate()
        return n

    def sweep(self) -> int:
        """Expire unpaid bookings whose time is up (called every few seconds by a background task)."""
        expired = [Booking.model_validate(d) for d in self.ctx.store.expire_due_bookings(self.ctx.now())]
        for b in expired:
            self.analytics.record_booking(b, self.analytics.site_ids_of(b), -1)
        return len(expired)
