"""Wires the services onto a set of repositories. main.py picks the repositories; tests pass the mock ones."""

from __future__ import annotations

from dataclasses import dataclass

from .clock import Clock
from .config import Settings
from .repositories.abstract import Repositories
from .services.accounts import AccountService
from .services.analytics import AnalyticsService
from .services.context import ServiceContext
from .services.bookings import BookingService
from .services.guesthouses import GuestHouseService
from .services.references import References
from .services.reviews import ReviewService
from .services.sites import SiteService
from .services.tours import TourService


@dataclass
class AppServices:
    context: ServiceContext
    accounts: AccountService
    sites: SiteService
    guesthouses: GuestHouseService
    tours: TourService
    bookings: BookingService
    reviews: ReviewService
    analytics: AnalyticsService
    references: References


def build_app_services(repositories: Repositories, settings: Settings, clock: Clock | None = None) -> AppServices:
    context = ServiceContext(settings, clock or Clock(), repositories)
    references = References(repositories)
    analytics = AnalyticsService(context)
    bookings = BookingService(context, analytics, references)
    return AppServices(
        context,
        AccountService(context, references),
        SiteService(context, references),
        GuestHouseService(context, references, bookings),
        TourService(context, references, bookings),
        bookings,
        ReviewService(context, analytics, references),
        analytics,
        references,
    )
