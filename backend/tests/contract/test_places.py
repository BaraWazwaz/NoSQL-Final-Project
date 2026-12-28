"""SiteRepository and GuestHouseRepository: places that visitors browse; guesthouses also hold rooms with free nights."""

import pytest

from app.errors import CapacityExceeded
from app.models.date_ranges import to_nights

from .samples import guesthouse, night, site


def free_days(guesthouses):
    return sorted(d.day for d in to_nights(guesthouses.get("g1").rooms[0].available_dates))


def test_sites_are_read_by_id_and_listed_by_the_start_of_a_city_word(sites):
    sites.insert_or_replace(site("s2", "Beta"))
    sites.insert_or_replace(site("s1", "Alpha"))
    sites.insert_or_replace(site("s3", "Gamma", city="c2 town"))

    assert sites.get("s1").name.en == "Alpha"
    assert sites.get("nope") is None
    assert [s.id for s in sites.get_many_by_ids(["s3", "s1", "zzz"])] == [
        "s3",
        "s1",
    ]  # the order asked for; unknown ids are skipped
    assert [s.id for s in sites.list_by_city(None)] == ["s1", "s2", "s3"]  # in id order
    assert [s.id for s in sites.list_by_city("c1")] == ["s1", "s2"]
    assert [s.id for s in sites.list_by_city("C")] == ["s1", "s2", "s3"]  # the start of a word, in any case
    assert [s.id for s in sites.list_by_city("town")] == ["s3"]  # any word of the city, not only the first
    assert sites.list_by_city("1") == []  # the middle of a word is not enough


def test_a_site_keeps_its_nearby_places_a_reference_once_and_can_be_deleted(sites):
    sites.insert_or_replace(site("s2", "Beta", near=("s1",)))
    sites.insert_or_replace(site("s1", "Alpha"))

    sites.add_reference("s1", "tours/t1")
    sites.add_reference("s1", "tours/t1")
    sites.add_reference("zz", "tours/t1")  # an unknown id is ignored

    assert [n.id for n in sites.get("s2").nearby_sites] == ["s1"]
    assert sites.get("s1").referenced_at == ["tours/t1"]
    sites.delete("s1")
    assert sites.get("s1") is None


def test_the_nights_of_a_room_are_taken_and_given_back_all_or_none(guesthouses):
    guesthouses.insert_or_replace(guesthouse())

    guesthouses.take_dates("g1", "r1", [night(2), night(3)])
    assert free_days(guesthouses) == [1, 4, 5]

    with pytest.raises(CapacityExceeded):  # night 3 is gone: night 1 is not taken either
        guesthouses.take_dates("g1", "r1", [night(1), night(3)])
    assert free_days(guesthouses) == [1, 4, 5]

    guesthouses.release_dates("g1", "r1", [night(3), night(2)])
    assert free_days(guesthouses) == [1, 2, 3, 4, 5]


def test_guesthouses_are_listed_by_city(guesthouses):
    guesthouses.insert_or_replace(guesthouse("g1"))

    assert [g.id for g in guesthouses.list_by_city("c1")] == ["g1"]
    assert guesthouses.list_by_city("elsewhere") == []


def test_free_nights_are_packed_into_ranges():
    from app.models.date_ranges import to_nights, to_ranges

    nights = [night(1), night(2), night(3), night(5), night(7), night(8)]
    ranges = to_ranges(reversed(nights))
    assert [(r.start.day, r.end.day) for r in ranges] == [(1, 3), (5, 5), (7, 8)]
    assert to_nights(ranges) == set(nights)


def test_a_room_saved_with_one_date_per_night_still_loads():
    from app.models.entities import Room

    old = {
        "id": "r",
        "name": {"en": "R"},
        "description": {"en": "d"},
        "persons_per_room": 2,
        "price_per_night": 1,
        "available_dates": ["2027-05-27T00:00:00Z", "2027-05-28T00:00:00Z", "2027-06-01T00:00:00Z"],
    }
    ranges = Room(**old).available_dates

    assert [(r.start.day, r.end.day) for r in ranges] == [(27, 28), (1, 1)]
