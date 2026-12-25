"""Wires the services onto a set of repositories. main.py picks the repositories; tests pass the mock ones."""
from __future__ import annotations

from dataclasses import dataclass

from .clock import Clock
from .config import Settings
from .repositories.abstract import Repositories
from .services.accounts import AccountService
from .services.analytics import AnalyticsService
from .services.base import Ctx
from .services.bookings import BookingService
from .services.guesthouses import GuestHouseService
from .services.references import References
from .services.reviews import ReviewService
from .services.sites import SiteService
from .services.tours import TourService


@dataclass
class Container:
    ctx: Ctx
    accounts: AccountService
    sites: SiteService
    guesthouses: GuestHouseService
    tours: TourService
    bookings: BookingService
    reviews: ReviewService
    analytics: AnalyticsService
    refs: References


def build_container(repositories: Repositories, settings: Settings, clock: Clock | None = None) -> Container:
    ctx = Ctx(settings, clock or Clock(), repositories)
    refs = References(repositories)
    analytics = AnalyticsService(ctx)
    bookings = BookingService(ctx, analytics, refs)
    return Container(ctx, AccountService(ctx, refs), SiteService(ctx, refs), GuestHouseService(ctx, refs, bookings), TourService(ctx, refs, bookings),
                     bookings, ReviewService(ctx, analytics, refs), analytics, refs)
