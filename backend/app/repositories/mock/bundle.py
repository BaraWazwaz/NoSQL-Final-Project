"""All the in-memory repositories together."""

from __future__ import annotations

from .. import abstract
from .accounts import MockAccountRepository
from .analytics import MockAnalyticsRepository
from .bookings import MockBookingRepository
from .cache import MockCacheRepository
from .photos import MockPhotoRepository
from .places import MockGuestHouseRepository, MockSiteRepository
from .reviews import MockReviewRepository
from .search import MockSearchRepository
from .tours import MockTourRepository


def mock_repositories() -> abstract.Repositories:
    return abstract.Repositories(
        accounts=MockAccountRepository(),
        sites=MockSiteRepository(),
        guesthouses=MockGuestHouseRepository(),
        tours=MockTourRepository(),
        bookings=MockBookingRepository(),
        reviews=MockReviewRepository(),
        cache=MockCacheRepository(),
        analytics=MockAnalyticsRepository(),
        search=MockSearchRepository(),
        photos=MockPhotoRepository(),
    )
