"""TourRepository: listing with filters, and seats that must never be overbooked."""

import pytest

from app.errors import CapacityExceeded, DuplicateBooking, NotFound
from app.models.entities import VisitorRef
from app.models.enums import TourStatus

from .samples import text, tour


def ids(tours, site_id=None, guide_id=None, status=None, starting_after=None):
    return [t.id for t in tours.list_tours(site_id, guide_id, status, starting_after)]


def visitor(id):
    return VisitorRef(id=id, name=text(id))


def save_three_tours(tours):
    tours.insert_or_replace(tour("t1", day=3))
    tours.insert_or_replace(tour("t2", guide="g2", sites=("s1", "s2"), day=9, title="Hike"))
    tours.insert_or_replace(tour("t3", status=TourStatus.COMPLETED, day=-4))


def test_tours_are_listed_soonest_first_with_one_filter(tours):
    save_three_tours(tours)

    assert ids(tours) == ["t3", "t1", "t2"]
    assert ids(tours, site_id="s2") == ["t2"]
    assert ids(tours, guide_id="g2") == ["t2"]
    assert ids(tours, status=TourStatus.COMPLETED) == ["t3"]
    assert ids(tours, starting_after=tour("x", day=0).starts_at) == ["t1", "t2"]


def test_seats_are_one_per_visitor_never_more_than_the_capacity_and_given_back(tours):
    tours.insert_or_replace(tour("t1", capacity=2))
    tours.add_participant("t1", visitor("a"))
    with pytest.raises(DuplicateBooking):
        tours.add_participant("t1", visitor("a"))

    tours.add_participant("t1", visitor("b"))
    with pytest.raises(CapacityExceeded):
        tours.add_participant("t1", visitor("c"))

    tours.remove_participant("t1", "a")
    tours.remove_participant("t1", "nobody")  # not a participant: nothing happens
    tours.add_participant("t1", visitor("c"))
    assert [p.id for p in tours.get("t1").participants] == ["b", "c"]

    with pytest.raises(NotFound):
        tours.add_participant("unknown-tour", visitor("a"))
