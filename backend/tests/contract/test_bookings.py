"""BookingRepository: atomic status changes, expiry of unpaid bookings, and the visitor's list."""

from datetime import timedelta

import pytest

from app.errors import InvalidTransition, NotFound
from app.models.enums import BookingStatus

from .samples import NOW, booking

UNPAID = [BookingStatus.PENDING_PAYMENT]
NO_FILTER = {
    "visitor_id": None,
    "listing_id": None,
    "listing_types": None,
    "statuses": None,
    "name": None,
    "min_price": None,
    "max_price": None,
    "starts_from": None,
    "starts_to": None,
    "sort": "newest",
    "lang": "en",
    "limit": 10,
    "offset": 0,
}


def ids(bookings, **filters):
    return [b.id for b in bookings.list_page(**{**NO_FILTER, **filters})]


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


def test_bookings_are_filtered_by_price_and_dates_and_paged(bookings):
    save_three_bookings(bookings)

    assert ids(bookings, min_price=100) == ["b3", "b2"]
    assert ids(bookings, max_price=100) == ["b3", "b1"]
    assert ids(bookings, starts_from=NOW + timedelta(days=4), starts_to=NOW + timedelta(days=6)) == ["b3"]
    assert ids(bookings, limit=1, offset=2) == ["b1"]


def test_bookings_are_sorted_newest_oldest_or_by_name(bookings):
    save_three_bookings(bookings)

    assert ids(bookings) == ["b3", "b2", "b1"]  # by the start of the booked window
    assert ids(bookings, sort="oldest") == ["b1", "b2", "b3"]
    assert ids(bookings, sort="name") == ["b2", "b1", "b3"]


def test_bookings_are_filtered_by_who_what_and_status(bookings):
    save_three_bookings(bookings)

    assert ids(bookings, visitor_id="a1") == ["b2", "b1"]
    assert ids(bookings, listing_id="t3") == ["b3"]
    assert ids(bookings, listing_types=["GUESTHOUSE"]) == []
    assert ids(bookings, statuses=[BookingStatus.PAID]) == ["b2"]
    assert ids(bookings, name="alp") == ["b2"]
