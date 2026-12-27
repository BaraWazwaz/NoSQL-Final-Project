"""PhotoRepository: a stored file comes back byte for byte, in the largest size the API accepts."""

import os

from app.models.common import PhotoMeta


def test_a_stored_photo_comes_back_as_it_was_and_an_unknown_one_is_missing(photos):
    for name, content in (("a.png", b"x"), ("b.png", os.urandom(5 * 1024 * 1024))):
        photo = photos.store_photo(name, content, "acc-1")

        assert isinstance(photo, PhotoMeta)
        assert photo.url.endswith(name)
        assert photos.load_photo(name) == content

    assert photos.load_photo("c.png") is None


def test_the_uploader_is_kept_and_a_deleted_photo_is_gone(photos):
    photos.store_photo("d.png", os.urandom(1_500_000), "acc-7")  # two parts in Firestore

    assert photos.photo_owner("d.png") == "acc-7" and photos.photo_owner("nope.png") is None

    photos.delete_photo("d.png")
    photos.delete_photo("d.png")  # nothing to do the second time

    assert photos.load_photo("d.png") is None and photos.photo_owner("d.png") is None
