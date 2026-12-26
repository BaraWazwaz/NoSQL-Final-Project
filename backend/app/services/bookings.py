"""Booking lifecycle:

  create -> PENDING_PAYMENT (20 min) -> pay -> PAID -> attend -> ATTENDED
              |  \\-> EXPIRED (unpaid)      \\-> cancel -> CANCELLED (refund by policy)
              \\-> cancel -> CANCELLED
One booking is one seat on a tour or one room for a range of nights. Bookings are never edited: cancel and book again.
A tour seat is a visitor in `tour.participants`; a room night is a date removed from `room.available_dates`. Cancelling or
expiring puts them back.
"""
from __future__ import annotations

from collections.abc import Collection
from datetime import datetime, timedelta
from typing import Literal

from ..errors import AppError, BookingExpired, Conflict, DuplicateRequest, Forbidden, Invalid, NotFound
from ..models.common import Lang, Page
from ..models.entities import Account, Booking, Visitor
from ..models.enums import BookableType, BookingStatus, Role, TourStatus
from ..models.inputs import BookingRequest
from .analytics import AnalyticsService
from .base import Ctx, has_role, load_tour, new_id, nights, page_of
from .references import References, listing_ref, visitor_ref

ACTIVE = (BookingStatus.PENDING_PAYMENT, BookingStatus.PAID)
KEY_TTL = 24 * 3600


class BookingService:
    def __init__(self, ctx: Ctx, analytics: AnalyticsService, refs: References):
        self.ctx, self.r, self.analytics, self.refs = ctx, ctx.r, analytics, refs

    # ----------------------------------------------------------------- create
    def create(self, data: BookingRequest, actor: Account, idempotency_key: str) -> Booking:
        if not isinstance(actor, Visitor):
            raise Forbidden("Only visitors can book")
        key = f"idem:{actor.id}:{idempotency_key}"
        if not self.r.cache.claim(key, KEY_TTL):  # when the cache is down nothing is claimed and the request just goes ahead
            raise DuplicateRequest("This Idempotency-Key was already used: the request was ignored")
        try:
            return self._reserve(data, actor)
        except AppError:
            self.r.cache.delete_prefix(key)  # a refused request must not burn its key
            raise

    def _reserve(self, data: BookingRequest, visitor: Visitor) -> Booking:
        self.expire_due()
        now = self.ctx.now()
        if data.listing_type == BookableType.TOUR:
            tour = load_tour(self.r, data.listing_id)
            if tour.status != TourStatus.SCHEDULED:
                raise Conflict(f"Tour is {tour.status} and cannot be booked")
            if data.room_id or data.arrival or data.departure:
                raise Invalid("room_id, arrival and departure are for guesthouse bookings")
            listing, start, end, total = listing_ref(tour), tour.starts_at, tour.ends_at, tour.price_per_person
            self.r.tours.add_participant(tour.id, visitor_ref(visitor))  # atomic: the seat
            self.r.accounts.add_reference(visitor.id, f"tours/{tour.id}")  # the tour holds a copy of the visitor
            undo = lambda: self.r.tours.remove_participant(tour.id, visitor.id)  # noqa: E731
        else:
            house = self.r.guesthouses.get(data.listing_id)
            if house is None:
                raise NotFound("Guesthouse not found")
            if not (data.room_id and data.arrival and data.departure):
                raise Invalid("Guesthouse bookings need room_id, arrival and departure")
            if data.arrival <= now:
                raise Invalid("arrival must be in the future")
            if not (stay := nights(data.arrival, data.departure)):
                raise Invalid("The stay needs at least one night: departure must be on a later date than arrival")
            room = next((x for x in house.rooms if x.id == data.room_id), None)
            if room is None:
                raise Invalid(f"Unknown room '{data.room_id}'")
            listing, start, end, total = listing_ref(house, room.id), data.arrival, data.departure, len(stay) * room.price_per_night
            self.r.guesthouses.take_dates(house.id, room.id, stay)  # atomic: the nights; CapacityExceeded if one is gone
            undo = lambda: self.r.guesthouses.release_dates(house.id, room.id, stay)  # noqa: E731
        booking = Booking(id=new_id("bk"), status=BookingStatus.PENDING_PAYMENT, visitor=visitor_ref(visitor), listing=listing, window_start=start,
                          window_end=end, total_invoice_ils=total, created_at=now,
                          expires_at=min(now + timedelta(minutes=self.ctx.settings.pending_payment_ttl_minutes), start))
        try:
            self.r.bookings.save(booking)
            self.refs.register("bookings", booking)  # visitor and listing learn where their copies are
        except Exception:
            undo()
            raise
        finally:
            if data.listing_type == BookableType.TOUR:
                self.ctx.invalidate_tours()  # seats_left changed
        self.analytics.record(self.analytics.booking_events(booking, +1, now))
        return booking

    # -------------------------------------------------------------- read side
    def get(self, id: str, actor: Account) -> Booking:
        self.expire_due()
        if (b := self.r.bookings.get(id)) is None:
            raise NotFound("Booking not found")
        if b.visitor.id != actor.id and not has_role(actor, Role.DESK) and not self._guide_of(b, actor):
            raise Forbidden("Not your booking")
        return b

    def _guide_of(self, b: Booking, actor: Account) -> bool:
        tour = self.r.tours.get(b.listing.id) if b.listing.type == BookableType.TOUR else None
        return actor.role == Role.GUIDE and tour is not None and tour.guide.id == actor.id

    def list(self, actor: Account, *, visitor_id: str | None, listing_id: str | None, listing_types: Collection[str] | None,
             statuses: Collection[BookingStatus] | None, name: str | None, min_price: int | None, max_price: int | None,
             starts_from: datetime | None, starts_to: datetime | None, sort: Literal["newest", "oldest", "name"], lang: Lang,
             limit: int, offset: int) -> Page[Booking]:
        """Visitors see their own; guides the bookings of one of their tours (listing_id); the desk everything."""
        self.expire_due()
        if actor.role == Role.VISITOR:
            visitor_id = actor.id
        elif actor.role == Role.GUIDE:
            tour = self.r.tours.get(listing_id) if listing_id else None
            if tour is None or tour.guide.id != actor.id:
                raise Forbidden("Guides list the bookings of one of their own tours: pass its listing_id")
        elif not has_role(actor, Role.DESK):
            raise Forbidden("This role has no bookings")
        return page_of(lambda n, o: self.r.bookings.list(
            visitor_id=visitor_id, listing_id=listing_id, listing_types=listing_types, statuses=statuses, name=name,
            min_price=min_price, max_price=max_price, starts_from=starts_from, starts_to=starts_to, sort=sort, lang=lang,
            limit=n, offset=o), limit, offset)

    # ------------------------------------------------------------- transitions
    def pay(self, id: str, actor: Account) -> Booking:
        """Simulated payment: the client's Pay button."""
        b = self.get(id, actor)
        if b.visitor.id != actor.id:
            raise Forbidden("Not your booking")
        if b.status == BookingStatus.EXPIRED:
            raise BookingExpired("The payment window has passed; book again")
        return self.r.bookings.transition(id, [BookingStatus.PENDING_PAYMENT], {"status": BookingStatus.PAID, "paid_at": self.ctx.now(), "expires_at": None})

    def cancel(self, id: str, actor: Account) -> Booking:
        """'Unbook'. Visitors follow the refund policy; the desk always refunds in full."""
        b = self.get(id, actor)
        by_desk = has_role(actor, Role.DESK)
        if b.visitor.id != actor.id and not by_desk:
            raise Forbidden("Not your booking")
        now = self.ctx.now()
        if b.listing.type == BookableType.TOUR:
            if load_tour(self.r, b.listing.id).status != TourStatus.SCHEDULED:
                raise Conflict("The tour has already started or ended; its bookings can no longer be cancelled")
        elif b.window_start <= now:
            raise Conflict("The stay has already started")
        full_refund_until = b.window_start - timedelta(hours=self.ctx.settings.full_refund_hours_before_start)
        refund = b.total_invoice_ils if b.status == BookingStatus.PAID and (by_desk or now <= full_refund_until) else 0
        return self._cancel(id, ACTIVE, actor.id, refund, now)

    def _cancel(self, id: str, expected, by: str, refund: int, now: datetime) -> Booking:
        b = self.r.bookings.transition(id, expected, {"status": BookingStatus.CANCELLED, "cancelled_at": now, "cancelled_by": by, "refund_amount": refund})
        self._release(b)
        self.analytics.record(self.analytics.booking_events(b, -1, now))
        return b

    def _release(self, b: Booking) -> None:
        """Give the seat or the nights back."""
        if b.listing.type == BookableType.TOUR:
            self.r.tours.remove_participant(b.listing.id, b.visitor.id)
            self.ctx.invalidate_tours()
        elif b.listing.room_id:
            self.r.guesthouses.release_dates(b.listing.id, b.listing.room_id, nights(b.window_start, b.window_end))

    def cancel_all_for_tour(self, tour_id: str) -> int:
        """The tour was aborted or cancelled: everybody is refunded in full (whatever was paid)."""
        now, count = self.ctx.now(), 0
        for b in self.r.bookings.active_for_listing(tour_id):
            paid = b.status in (BookingStatus.PAID, BookingStatus.ATTENDED)
            self._cancel(b.id, (b.status,), "system", b.total_invoice_ils if paid else 0, now)
            count += 1
        return count

    def attend(self, id: str, actor: Account) -> Booking:
        """Guide: registers a present visitor (tour SCHEDULED or RUNNING). Desk: reports a guesthouse arrival."""
        b = self.get(id, actor)
        if b.listing.type == BookableType.TOUR:
            if not (self._guide_of(b, actor) or has_role(actor, Role.DESK)):
                raise Forbidden("Only the tour's guide or the desk can register attendance")
            if (status := load_tour(self.r, b.listing.id).status) not in (TourStatus.SCHEDULED, TourStatus.RUNNING):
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
        """Unpaid bookings past their 20 minutes become EXPIRED and give their seat or nights back.
        Runs whenever bookings or availability are read, so no timer is needed."""
        for b in self.r.bookings.expire_due(self.ctx.now()):
            self._release(b)
            self.analytics.record(self.analytics.booking_events(b, -1, self.ctx.now()))
