"""BookingRepository: atomic status changes, expiry of unpaid bookings, and the visitor's list."""

from datetime import timedelta

import pytest

from app.errors import InvalidTransition, NotFound
from app.models.enums import BookingStatus

from .samples import NOW, booking

UNPAID = [BookingStatus.PENDING_PAYMENT]


def ids(bookings, visitor_id=None, listing_id=None, status=None):
    return [b.id for b in bookings.list_bookings(visitor_id, listing_id, status)]


def save_three_bookings(bookings):
    bookings.insert_or_replace(booking("b1", "a1", listing="t1", title="Beta", price=50, day=2))
    bookings.insert_or_replace(booking("b2", "a1", listing="t2", title="Alpha", price=300, day=9))
    bookings.insert_or_replace(booking("b3", "a2", listing="t3", title="Gamma", price=100, day=5))
    bookings.transition("b2", UNPAID, {"status": BookingStatus.PAID})


def test_a_booking_changes_status_only_from_the_expected_one(bookings):
    bookings.insert_or_replace(booking("b1"))

    paid = bookings.transition("b1", UNPAID, {"status": BookingStatus.PAID, "paid_at": NOW})

    assert paid.status == BookingStatus.PAID
    assert bookings.get("b1").paid_at == NOW
    bookings.insert_or_replace(booking("b2", status=BookingStatus.PAID))

    with pytest.raises(InvalidTransition):  # b2 is paid already: nothing changes
        bookings.transition("b2", UNPAID, {"status": BookingStatus.CANCELLED})

    assert bookings.get("b2").status == BookingStatus.PAID
    assert bookings.get("nope") is None
    with pytest.raises(NotFound):
        bookings.transition("zz", UNPAID, {"status": BookingStatus.PAID})


def test_unpaid_bookings_past_their_time_expire_and_expired_ones_are_not_active(bookings):
    bookings.insert_or_replace(booking("b1", status=BookingStatus.PAID))
    bookings.insert_or_replace(booking("b2"))

    assert bookings.expire_due(NOW) == []
    assert [b.id for b in bookings.expire_due(NOW + timedelta(minutes=21))] == ["b2"]

    assert bookings.get("b2").status == BookingStatus.EXPIRED
    assert bookings.get("b1").status == BookingStatus.PAID

    assert [b.id for b in bookings.active_for_listing("t1")] == ["b1"]
    assert bookings.exists_for_listing("t1")
    assert not bookings.exists_for_listing("t9")


def test_bookings_are_listed_soonest_first_with_one_filter(bookings):
    save_three_bookings(bookings)

    assert ids(bookings) == ["b1", "b3", "b2"]  # by the start of the booked window
    assert ids(bookings, visitor_id="a1") == ["b1", "b2"]
    assert ids(bookings, listing_id="t3") == ["b3"]
    assert ids(bookings, status=BookingStatus.PAID) == ["b2"]
