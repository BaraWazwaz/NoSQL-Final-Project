"""The sample data's galleries point to pictures that are really stored."""

from app.repositories.mock.photos import MockPhotoRepository
from app.seed.loader import seed


def test_every_gallery_photo_of_the_sample_data_can_be_loaded(api, tmp_path):
    repositories = api.c.context.repositories
    repositories.photos = MockPhotoRepository(tmp_path)
    seed(api.c)
    listings = [
        *repositories.sites.list_by_city(None),
        *repositories.guesthouses.list_by_city(None),
        *repositories.tours.list_tours(None, None, None, None),
    ]
    rooms = [room for house in repositories.guesthouses.list_by_city(None) for room in house.rooms]
    for item in [*listings, *rooms]:
        assert len(item.photos) >= 2
        for photo in item.photos:
            assert api.client.get(photo.url).status_code == 200
