"""The tours (past, running and coming) and the bookings of the sample dataset."""

from __future__ import annotations

import random
from datetime import datetime, timedelta

from ..models.entities import Booking, Guide, Site, Tour, Visitor
from ..models.enums import BookingStatus, TourStatus
from ..repositories.abstract import Repositories
from ..services.references import guide_ref, listing_ref, site_ref, visitor_ref
from . import sample_data
from .images import gallery


def at(now: datetime, days: int, hour: int = 9) -> datetime:
    """`days` from now (negative: ago), at `hour` o'clock."""
    return (now + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)


def final_status(offset: int, i: int, last: int, rng: random.Random) -> BookingStatus:
    """Past tours: attended, or cancelled by the last visitor now and then. The running tour: the first visitor is registered. Coming tours: paid."""
    if offset < 0:
        return BookingStatus.CANCELLED if i == last and rng.random() < 0.6 else BookingStatus.ATTENDED
    if offset == 0:
        return BookingStatus.ATTENDED if i == 0 else BookingStatus.PAID
    return BookingStatus.PAID


def tour_booking(tour: Tour, n: int, visitor: Visitor, status: BookingStatus, created: datetime, price: int) -> Booking:
    """One booking is one seat."""
    booking = Booking(
        id=f"bk-{tour.id}-{n}",
        status=status,
        visitor=visitor_ref(visitor),
        listing=listing_ref(tour),
        window_start=tour.starts_at,
        window_end=tour.ends_at,
        total_invoice_ils=price,
        created_at=created,
        paid_at=created + timedelta(minutes=5),
    )
    if status == BookingStatus.ATTENDED:
        booking.attended_at = tour.starts_at
    if status == BookingStatus.CANCELLED:
        booking.paid_at, booking.cancelled_at, booking.cancelled_by, booking.refund_amount = (
            None,
            created + timedelta(days=1),
            visitor.id,
            0,
        )
    else:
        tour.participants.append(visitor_ref(visitor))
    return booking


def save_tours(
    repositories: Repositories,
    rng: random.Random,
    now: datetime,
    guides: dict[str, Guide],
    sites: dict[str, Site],
    visitors: dict[str, Visitor],
) -> tuple[list[Tour], list[Booking]]:
    """Writes every tour; returns them with the bookings of their visitors (the bookings are not written yet)."""
    tours: list[Tour] = []
    bookings: list[Booking] = []
    for id_, gid, site_ids, title, desc, offsets, hours, cap, price in sample_data.TOURS:
        for n, offset in enumerate(offsets):
            tour_id = f"{id_}-{n + 1}" if len(offsets) > 1 else id_
            start = at(now, offset)
            status = TourStatus.COMPLETED if offset < 0 else TourStatus.RUNNING if offset == 0 else TourStatus.SCHEDULED
            tour = Tour(
                id=tour_id,
                title=title,
                description=desc,
                guide=guide_ref(guides[gid]),
                sites=[site_ref(sites[s]) for s in site_ids],
                starts_at=start,
                ends_at=start + timedelta(hours=hours),
                capacity=cap,
                price_per_person=price,
                status=status,
                photos=gallery(f"tours/{id_}"),
            )
            people = rng.sample(list(visitors), rng.randint(3, min(6, cap, len(visitors))))
            for i, visitor_id in enumerate(people):
                created = start - timedelta(days=rng.randint(2, 30), hours=rng.randint(0, 20))
                status_of_booking = final_status(offset, i, len(people) - 1, rng)
                bookings.append(tour_booking(tour, i + 1, visitors[visitor_id], status_of_booking, created, price))
            tours.append(tour)
            repositories.tours.insert_or_replace(tour)
    return tours, bookings


def past_stays(
    repositories: Repositories, rng: random.Random, now: datetime, visitors: dict[str, Visitor]
) -> list[Booking]:
    """The bookings of stays that are over; their nights are not in the room's available_dates any more."""
    bookings = []
    for id_, house_id, room_kind, _rooms, _guests, visitor_id, offset, nights in sample_data.STAYS:
        house = repositories.guesthouses.get(house_id)
        assert house, house_id
        room = next(x for x in house.rooms if x.id.startswith(f"{house_id}-{room_kind}-"))
        arrival = at(now, offset, 14)
        created = arrival - timedelta(days=rng.randint(3, 40))
        bookings.append(
            Booking(
                id=f"bk-{id_}",
                status=BookingStatus.ATTENDED,
                visitor=visitor_ref(visitors[visitor_id]),
                listing=listing_ref(house, room.id),
                window_start=arrival,
                window_end=arrival + timedelta(days=nights),
                total_invoice_ils=nights * room.price_per_night,
                created_at=created,
                paid_at=created + timedelta(minutes=4),
                attended_at=arrival,
            )
        )
    return bookings
