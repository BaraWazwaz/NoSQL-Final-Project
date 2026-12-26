"""SiteRepository and GuestHouseRepository: places that visitors browse; guesthouses also hold rooms with free nights."""

import pytest

from app.errors import CapacityExceeded

from .samples import guesthouse, night, site


def free_days(guesthouses):
    return [d.day for d in guesthouses.get("g1").rooms[0].available_dates]


def test_sites_are_read_by_id_and_listed_by_city_sorted_by_name_and_paged(sites):
    sites.insert_or_replace(site("s2", "Beta"))
    sites.insert_or_replace(site("s1", "Alpha"))
    sites.insert_or_replace(site("s3", "Gamma", city="c2 town"))

    assert sites.get("s1").name.en == "Alpha"
    assert sites.get("nope") is None
    assert [s.id for s in sites.get_many_by_ids(["s3", "s1", "zzz"])] == [
        "s3",
        "s1",
    ]  # the order asked for; unknown ids are skipped
    assert [s.id for s in sites.list_page("c1", "en", 10, 0)] == ["s1", "s2"]  # the city text contains the filter
    assert [s.id for s in sites.list_page(None, "en", 2, 1)] == ["s2", "s3"]  # offset and limit
    assert len(sites.list_page(None, None, 100, 0)) == 3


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

    assert [g.id for g in guesthouses.list_page("c1", None, 10, 0)] == ["g1"]
    assert guesthouses.list_page("elsewhere", None, 10, 0) == []
