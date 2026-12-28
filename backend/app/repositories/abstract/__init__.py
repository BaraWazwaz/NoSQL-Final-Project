"""The contracts. One abstract repository per collection, plus cache, analytics, search and photo storage.

An implementation derives the class, implements every method, and is put into `Repositories` (see factory.py).
`mock/` is the reference behaviour; `tests/contract/` checks every implementation against it.

* Entities in, entities out (pydantic models from app/models). Datetimes are timezone-aware UTC.
* Lists are not paginated: a method returns everything that matches, in the order its docstring says (otherwise by id).
* When your database is unreachable raise `RepositoryUnavailable("<database name>")`.
* "name" filters are case-insensitive "contains" in either language.
"""

from .accounts import AccountRepository
from .analytics import AnalyticsEvent, AnalyticsRepository, LeadTimeStats, SeriesPoint, TopEntry
from .base import Editable, Referable
from .health import Pingable
from .bookings import BookingRepository
from .bundle import Repositories
from .cache import CacheRepository
from .photos import PhotoRepository
from .places import GuestHouseRepository, SiteRepository
from .reviews import RatingRow, ReviewRepository
from .search import SearchRepository
from .tours import TourRepository

__all__ = [
    "AccountRepository",
    "AnalyticsEvent",
    "AnalyticsRepository",
    "BookingRepository",
    "CacheRepository",
    "GuestHouseRepository",
    "LeadTimeStats",
    "PhotoRepository",
    "RatingRow",
    "Editable",
    "Pingable",
    "Referable",
    "Repositories",
    "ReviewRepository",
    "SearchRepository",
    "SeriesPoint",
    "SiteRepository",
    "TopEntry",
    "TourRepository",
]
