"""PhotoRepository: a stored file comes back byte for byte, in the largest size the API accepts."""

import os

from app.models.common import PhotoMeta


def test_a_stored_photo_comes_back_as_it_was_and_an_unknown_one_is_missing(photos):
    for name, content in (("a.png", b"x"), ("b.png", os.urandom(5 * 1024 * 1024))):
        photo = photos.store_photo(name, content)

        assert isinstance(photo, PhotoMeta)
        assert photo.url.endswith(name)
        assert photos.load_photo(name) == content

    assert photos.load_photo("c.png") is None
