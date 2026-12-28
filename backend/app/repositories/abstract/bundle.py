"""All the repositories the app runs on, in one place."""

from __future__ import annotations

from dataclasses import dataclass

from .accounts import AccountRepository
from .analytics import AnalyticsRepository
from .bookings import BookingRepository
from .cache import CacheRepository
from .photos import PhotoRepository
from .places import GuestHouseRepository, SiteRepository
from .reviews import ReviewRepository
from .search import SearchRepository
from .tours import TourRepository


@dataclass
class Repositories:
    accounts: AccountRepository
    sites: SiteRepository
    guesthouses: GuestHouseRepository
    tours: TourRepository
    bookings: BookingRepository
    reviews: ReviewRepository
    cache: CacheRepository
    analytics: AnalyticsRepository
    search: SearchRepository
    photos: PhotoRepository

    def collection(self, name: str):
        """The repository behind a path like "tours/tour_1" (accounts, sites, guesthouses, tours, bookings, reviews)."""
        return getattr(self, name)
