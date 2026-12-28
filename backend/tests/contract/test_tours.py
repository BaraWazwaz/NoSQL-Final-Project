"""TourRepository: listing with filters, and seats that must never be overbooked."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from app.errors import CapacityExceeded, DuplicateBooking, NotFound
from app.models.entities import VisitorRef
from app.models.enums import TourStatus

from .samples import text, tour


def ids(tours, site_id=None, status=None, from_date=None, to_date=None):
    return [t.id for t in tours.list_tours(site_id, status, from_date, to_date)]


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
    assert ids(tours, status=TourStatus.COMPLETED) == ["t3"]
    assert ids(tours, from_date=tour("x", day=0).starts_at) == ["t1", "t2"]
    assert ids(tours, to_date=tour("x", day=5).starts_at) == ["t3", "t1"]
    assert ids(tours, site_id="s2", from_date=tour("x", day=0).starts_at, to_date=tour("x", day=20).starts_at) == ["t2"]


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


def test_edits_do_not_lose_seats_taken_meanwhile(tours):
    tours.insert_or_replace(tour("t1", capacity=10))

    def rename(n):
        tours.update_atomically("t1", lambda t: t.model_copy(update={"title": text(f"Name {n}")}))

    with ThreadPoolExecutor(20) as pool:
        jobs = [pool.submit(tours.add_participant, "t1", visitor(f"v{n}")) for n in range(10)]
        jobs += [pool.submit(rename, n) for n in range(10)]
        for job in jobs:
            job.result()

    stored = tours.get("t1")
    assert len(stored.participants) == 10
    assert stored.title.en.startswith("Name")
    assert tours.update_atomically("t1", lambda t: None) is None  # None: nothing is stored
    assert tours.get("t1") == stored
    assert tours.update_atomically("nope", lambda t: None) is None
