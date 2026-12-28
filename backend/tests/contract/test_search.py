"""SearchRepository: a text finds the sites or guesthouses it is closest to, and a review text has a sentiment from -1 to +1."""

from app.models.enums import SearchKind

SITE = SearchKind.SITE


def index_sample_places(search):
    search.index(SITE, "s1", {"en": "Old fortress on a hill", "ar": "قلعة قديمة"})
    search.index(SITE, "s2", {"en": "Quiet beach"})
    search.index(SearchKind.GUESTHOUSE, "g1", {"en": "fortress view rooms"})


def test_a_search_finds_places_of_its_kind_in_either_language(search):
    index_sample_places(search)

    assert search.search(SITE, "fortress", 10) == ["s1"]
    assert search.search(SearchKind.GUESTHOUSE, "fortress", 10) == ["g1"]

    assert search.search(SITE, "قلعة", 10) == ["s1"]


def test_search_is_limited_and_a_deleted_place_is_not_found(search):
    index_sample_places(search)
    search.index(SITE, "s3", {"en": "Fortress museum"})

    everything = search.search(SITE, "fortress", 10)

    assert sorted(everything) == ["s1", "s3"]
    assert len(search.search(SITE, "fortress", 1)) == 1

    search.delete(SITE, "s1")
    search.delete(SITE, "s3")

    assert search.search(SITE, "fortress", 10) == []


def test_sentiment_is_positive_for_praise_and_negative_for_complaints(search):
    assert search.sentiment("Wonderful, beautiful, I loved it") > 0.2
    assert search.sentiment("Terrible, crowded and boring") < -0.2
    assert -1 <= search.sentiment("Wonderful beautiful stunning amazing excellent perfect") <= 1


def test_preparing_twice_changes_nothing(search):
    search.prepare()
    search.prepare()
    index_sample_places(search)

    assert search.search(SITE, "fortress", 5)[0] == "s1"
