"""Wires settings + controllers + services together. One instance per process."""
from __future__ import annotations

from dataclasses import dataclass

from .clock import Clock
from .config import Settings
from .controllers import registry
from .services.accounts import AccountService
from .services.analytics import AnalyticsService
from .services.base import Ctx
from .services.bookings import BookingService
from .services.catalog import CityService, EmbeddedRefs, GuestHouseService, SiteService, TourService
from .services.discovery import DiscoveryService
from .services.reviews import ReviewService
from .services.sessions import SessionService


@dataclass
class Container:
    ctx: Ctx
    accounts: AccountService
    cities: CityService
    sites: SiteService
    guesthouses: GuestHouseService
    tours: TourService
    bookings: BookingService
    reviews: ReviewService
    analytics: AnalyticsService
    discovery: DiscoveryService
    sessions: SessionService

    def close(self) -> None:
        for c in (self.ctx.store, self.ctx.cache, self.ctx.analytics, self.ctx.search):
            c.close()


def _pick(table: dict, name: str, what: str):
    if name not in table:
        raise RuntimeError(f"{what}='{name}' is not registered. Known: {sorted(table)}. See app/controllers/registry.py")
    return table[name]()


def build_container(settings: Settings | None = None, clock: Clock | None = None, **overrides) -> Container:
    """`overrides` lets tests pass ready-made controllers: store=, cache=, analytics=, search=."""
    settings = settings or Settings.from_env()
    ctx = Ctx(
        settings=settings,
        clock=clock or Clock(),
        store=overrides.get("store") or _pick(registry.DOCUMENT_STORE, settings.document_store, "DOCUMENT_STORE"),
        cache=overrides.get("cache") or _pick(registry.CACHE, settings.cache, "CACHE"),
        analytics=overrides.get("analytics") or _pick(registry.ANALYTICS, settings.analytics, "ANALYTICS"),
        search=overrides.get("search") or _pick(registry.SEARCH, settings.search, "SEARCH"),
    )
    analytics = AnalyticsService(ctx)
    accounts = AccountService(ctx)
    cities, refs, tours = CityService(ctx), EmbeddedRefs(ctx), TourService(ctx)
    sites = SiteService(ctx, cities, refs, tours, accounts)
    guesthouses = GuestHouseService(ctx, cities, refs)
    reviews = ReviewService(ctx, analytics)
    return Container(
        ctx=ctx, accounts=accounts, cities=cities, sites=sites, guesthouses=guesthouses, tours=tours,
        bookings=BookingService(ctx, analytics, tours, accounts), reviews=reviews, analytics=analytics,
        discovery=DiscoveryService(ctx, sites, tours, guesthouses, accounts, reviews), sessions=SessionService(ctx),
    )
