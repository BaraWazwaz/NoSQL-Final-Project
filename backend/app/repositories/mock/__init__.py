"""In-memory repositories. They define the expected behaviour, back the tests, and main.py uses them until the real
databases are plugged in. Everything is lost on restart."""

from .accounts import MockAccountRepository
from .analytics import MockAnalyticsRepository
from .bookings import MockBookingRepository
from .bundle import mock_repositories
from .cache import MockCacheRepository
from .photos import MockPhotoRepository
from .places import MockGuestHouseRepository, MockSiteRepository
from .reviews import MockReviewRepository
from .search import MockSearchRepository
from .tours import MockTourRepository

__all__ = [
    "MockAccountRepository",
    "MockAnalyticsRepository",
    "MockBookingRepository",
    "MockCacheRepository",
    "MockGuestHouseRepository",
    "MockPhotoRepository",
    "MockReviewRepository",
    "MockSearchRepository",
    "MockSiteRepository",
    "MockTourRepository",
    "mock_repositories",
]
