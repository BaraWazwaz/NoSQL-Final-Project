"""Booking lifecycle:

  create -> PENDING_PAYMENT (20 min) -> pay -> PAID -> attend -> ATTENDED
              |  \\-> EXPIRED (unpaid)      \\-> cancel -> CANCELLED (refund by policy)
              \\-> cancel -> CANCELLED
One booking is one seat on a tour or one room for a range of nights. Bookings are never edited: cancel and book again.
A tour seat is a visitor in `tour.participants`; a room night is a date removed from `room.available_dates`. Cancelling or
expiring puts them back.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from ..tracing import traced
from ..errors import AppError, BookingExpired, Conflict, DuplicateRequest, Forbidden, Invalid, NotFound
from ..models.entities import Account, Booking, Visitor
from ..models.enums import BookableType, BookingStatus, Role, TourStatus
from ..models.inputs import BookingRequest
from .analytics import AnalyticsService
from .context import ServiceContext
from .helpers import actor_has_role, get_tour_or_raise, new_entity_id, nights_of_stay
from ..models.summaries import BookingRef
from .references import booking_ref, References, listing_ref, visitor_ref

ACTIVE = (BookingStatus.PENDING_PAYMENT, BookingStatus.PAID)
KEY_TTL = 24 * 3600


@traced
class BookingService:
    def __init__(self, context: ServiceContext, analytics: AnalyticsService, references: References):
        self.context, self.repositories, self.analytics, self.references = (
            context,
            context.repositories,
            analytics,
            references,
        )

    # ----------------------------------------------------------------- create
    def reserve_seat(self, tour_id: str, actor: Account, idempotency_key: str) -> Booking:
        """One seat on a tour."""
        return self.create(BookingRequest(listing_type=BookableType.TOUR, listing_id=tour_id), actor, idempotency_key)

    def reserve_room(
        self, house_id: str, room_id: str, arrival: datetime, departure: datetime, actor: Account, idempotency_key: str
    ) -> Booking:
        """One room of a guesthouse for the nights from arrival to departure."""
        data = BookingRequest(
            listing_type=BookableType.GUESTHOUSE,
            listing_id=house_id,
            room_id=room_id,
            arrival=arrival,
            departure=departure,
        )
        return self.create(data, actor, idempotency_key)

    def create(self, data: BookingRequest, actor: Account, idempotency_key: str) -> Booking:
        if not isinstance(actor, Visitor):
            raise Forbidden("Only visitors can book")
        key = f"idem:{actor.id}:{idempotency_key}"
        if not self.repositories.cache.claim(
            key, KEY_TTL
        ):  # when the cache is down nothing is claimed and the request just goes ahead
            raise DuplicateRequest("This Idempotency-Key was already used: the request was ignored")
        try:
            return self._reserve(data, actor)
        except AppError:
            self.repositories.cache.delete(key)  # a refused request must not burn its key
            raise

    def _reserve(self, data: BookingRequest, visitor: Visitor) -> Booking:
        self.expire_due()
        now = self.context.now()
        if data.listing_type == BookableType.TOUR:
            tour = get_tour_or_raise(self.repositories, data.listing_id)
            if tour.status != TourStatus.SCHEDULED:
                raise Conflict(f"Tour is {tour.status} and cannot be booked")
            if data.room_id or data.arrival or data.departure:
                raise Invalid("room_id, arrival and departure are for guesthouse bookings")
            listing, start, end, total = listing_ref(tour), tour.starts_at, tour.ends_at, tour.price_per_person
            self.repositories.tours.add_participant(tour.id, visitor_ref(visitor))  # atomic: the seat
            self.repositories.accounts.add_reference(
                visitor.id, f"tours/{tour.id}"
            )  # the tour holds a copy of the visitor
            undo = lambda: self.repositories.tours.remove_participant(tour.id, visitor.id)  # noqa: E731
        else:
            house = self.repositories.guesthouses.get(data.listing_id)
            if house is None:
                raise NotFound("Guesthouse not found")
            if not (data.room_id and data.arrival and data.departure):
                raise Invalid("Guesthouse bookings need room_id, arrival and departure")
            if data.arrival <= now:
                raise Invalid("arrival must be in the future")
            if not (stay := nights_of_stay(data.arrival, data.departure)):
                raise Invalid("The stay needs at least one night: departure must be on a later date than arrival")
            room = next((x for x in house.rooms if x.id == data.room_id), None)
            if room is None:
                raise Invalid(f"Unknown room '{data.room_id}'")
            listing, start, end, total = (
                listing_ref(house, room.id),
                data.arrival,
                data.departure,
                len(stay) * room.price_per_night,
            )
            self.repositories.guesthouses.take_dates(
                house.id, room.id, stay
            )  # atomic: the nights; CapacityExceeded if one is gone
            undo = lambda: self.repositories.guesthouses.release_dates(house.id, room.id, stay)  # noqa: E731
        booking = Booking(
            id=new_entity_id("bk"),
            status=BookingStatus.PENDING_PAYMENT,
            visitor=visitor_ref(visitor),
            listing=listing,
            window_start=start,
            window_end=end,
            total_invoice_ils=total,
            created_at=now,
            expires_at=min(now + timedelta(minutes=self.context.settings.pending_payment_ttl_minutes), start),
        )
        try:
            self.repositories.bookings.insert_or_replace(booking)
            self.references.register("bookings", booking)  # visitor and listing learn where their copies are
        except Exception:
            undo()
            raise
        self.analytics.record(self.analytics.booking_events(booking, +1, now))
        return booking

    # -------------------------------------------------------------- read side
    def get(self, id: str, actor: Account) -> Booking:
        self.expire_due()
        if (b := self.repositories.bookings.get(id)) is None:
            raise NotFound("Booking not found")
        if b.visitor.id != actor.id and not actor_has_role(actor, Role.DESK) and not self._guide_of(b, actor):
            raise Forbidden("Not your booking")
        return b

    def _guide_of(self, b: Booking, actor: Account) -> bool:
        tour = self.repositories.tours.get(b.listing.id) if b.listing.type == BookableType.TOUR else None
        return actor.role == Role.GUIDE and tour is not None and tour.guide.id == actor.id

    def mine(self, actor: Account) -> list[BookingRef]:
        """A visitor's own bookings, soonest first."""
        self.expire_due()
        if actor.role != Role.VISITOR:
            raise Forbidden("Only visitors have bookings of their own")
        return [booking_ref(b) for b in self.repositories.bookings.list_bookings(actor.id, None, None)]

    def of_tour(self, tour_id: str, actor: Account) -> list[BookingRef]:
        """The bookings of one tour, soonest first: for its guide and the desk (the run-a-tour list)."""
        self.expire_due()
        tour = get_tour_or_raise(self.repositories, tour_id)
        if tour.guide.id != actor.id and not actor_has_role(actor, Role.DESK):
            raise Forbidden("Only the tour's guide and the desk see its bookings")
        return [booking_ref(b) for b in self.repositories.bookings.list_bookings(None, tour_id, None)]

    def list_all(
        self,
        actor: Account,
        visitor_id: str | None,
        listing_id: str | None,
        status: BookingStatus | None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
    ) -> list[BookingRef]:
        """The desk's list, soonest first. One of the three filters at a time (the database keeps one index per filter), and
        optionally the dates the bookings start between."""
        self.expire_due()
        if not actor_has_role(actor, Role.DESK):
            raise Forbidden("Only the desk lists every booking")
        if sum(f is not None for f in (visitor_id, listing_id, status)) > 1:
            raise Invalid("Filter bookings by one of visitor_id, listing_id and status at a time")
        return [
            booking_ref(b)
            for b in self.repositories.bookings.list_bookings(visitor_id, listing_id, status, from_date, to_date)
        ]

    # ------------------------------------------------------------- transitions
    def pay(self, id: str, actor: Account) -> Booking:
        """Simulated payment: the client's Pay button."""
        b = self.get(id, actor)
        if b.visitor.id != actor.id:
            raise Forbidden("Not your booking")
        if b.status == BookingStatus.EXPIRED:
            raise BookingExpired("The payment window has passed; book again")
        return self.repositories.bookings.transition(
            id,
            [BookingStatus.PENDING_PAYMENT],
            {"status": BookingStatus.PAID, "paid_at": self.context.now(), "expires_at": None},
        )

    def cancel(self, id: str, actor: Account) -> Booking:
        """'Unbook'. Visitors follow the refund policy; the desk always refunds in full."""
        b = self.get(id, actor)
        by_desk = actor_has_role(actor, Role.DESK)
        if b.visitor.id != actor.id and not by_desk:
            raise Forbidden("Not your booking")
        now = self.context.now()
        if b.listing.type == BookableType.TOUR:
            if get_tour_or_raise(self.repositories, b.listing.id).status != TourStatus.SCHEDULED:
                raise Conflict("The tour has already started or ended; its bookings can no longer be cancelled")
        elif b.window_start <= now:
            raise Conflict("The stay has already started")
        full_refund_until = b.window_start - timedelta(hours=self.context.settings.full_refund_hours_before_start)
        refund = b.total_invoice_ils if b.status == BookingStatus.PAID and (by_desk or now <= full_refund_until) else 0
        return self._cancel(id, ACTIVE, actor.id, refund, now)

    def _cancel(self, id: str, expected, by: str, refund: int, now: datetime) -> Booking:
        b = self.repositories.bookings.transition(
            id,
            expected,
            {"status": BookingStatus.CANCELLED, "cancelled_at": now, "cancelled_by": by, "refund_amount": refund},
        )
        self._release(b)
        self.analytics.record(self.analytics.booking_events(b, -1, now))
        return b

    def _release(self, b: Booking) -> None:
        """Give the seat or the nights back."""
        if b.listing.type == BookableType.TOUR:
            self.repositories.tours.remove_participant(b.listing.id, b.visitor.id)
        elif b.listing.room_id:
            self.repositories.guesthouses.release_dates(
                b.listing.id, b.listing.room_id, nights_of_stay(b.window_start, b.window_end)
            )

    def cancel_all_for_tour(self, tour_id: str) -> int:
        """The tour was aborted or cancelled: everybody is refunded in full (whatever was paid)."""
        now, count = self.context.now(), 0
        for b in self.repositories.bookings.active_for_listing(tour_id):
            paid = b.status in (BookingStatus.PAID, BookingStatus.ATTENDED)
            self._cancel(b.id, (b.status,), "system", b.total_invoice_ils if paid else 0, now)
            count += 1
        return count

    def attend(self, id: str, actor: Account) -> Booking:
        """Guide: registers a present visitor (tour SCHEDULED or RUNNING). Desk: reports a guesthouse arrival."""
        b = self.get(id, actor)
        if b.listing.type == BookableType.TOUR:
            if not (self._guide_of(b, actor) or actor_has_role(actor, Role.DESK)):
                raise Forbidden("Only the tour's guide or the desk can register attendance")
            if (status := get_tour_or_raise(self.repositories, b.listing.id).status) not in (
                TourStatus.SCHEDULED,
                TourStatus.RUNNING,
            ):
                raise Conflict(f"The tour is {status}")
        else:
            if not actor_has_role(actor, Role.DESK):
                raise Forbidden("Only the desk can report a guesthouse arrival")
            if b.window_start > self.context.now():
                raise Conflict("The stay has not started yet")
        b = self.repositories.bookings.transition(
            id, [BookingStatus.PAID], {"status": BookingStatus.ATTENDED, "attended_at": self.context.now()}
        )
        self.analytics.record(self.analytics.attendance_events(b))
        return b

    def expire_due(self) -> None:
        """Unpaid bookings past their 20 minutes become EXPIRED and give their seat or nights back.
        Runs whenever bookings or availability are read, so no timer is needed."""
        for b in self.repositories.bookings.expire_due(self.context.now()):
            self._release(b)
            self.analytics.record(self.analytics.booking_events(b, -1, self.context.now()))
