from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from ..clock import Clock
from ..config import Settings
from ..errors import NotFound
from ..models.common import Page
from ..models.entities import Account, Tour
from ..models.enums import Role
from ..repositories.abstract import Repositories

SITE_PAGE = "site-page:"  # the cache key of a site page is this followed by the site id


@dataclass
class Ctx:
    settings: Settings
    clock: Clock
    r: Repositories

    def now(self) -> datetime:
        return self.clock.now()

    def cached(self, key: str, factory, ttl: int) -> tuple[Any, bool]:
        """Cache-aside read: return the cached value; on a miss compute it with `factory`, store it for `ttl` seconds and return it.
        Returns (value, True if it came from the cache). The cache never raises (CircuitBreakerCache), so a down cache means computing every time."""
        if (hit := self.r.cache.get(key)) is not None:
            return hit, True
        value = factory()
        self.r.cache.set(key, value, ttl)
        return value, False

    def drop_site_pages(self, *site_ids: str) -> None:
        """After a write that changes what these sites' pages show: delete their cached pages so the next read rebuilds them."""
        for id in site_ids:
            self.r.cache.delete(SITE_PAGE + id)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def has_role(actor: Account | None, role: Role) -> bool:
    """ADMIN holds every DESK and ANALYST power."""
    return actor is not None and (actor.role == role or (actor.role == Role.ADMIN and role in (Role.DESK, Role.ANALYST)))


def page_of(fetch, limit: int, offset: int) -> Page:
    """`fetch(limit, offset)` is a repository call. Ask for one extra row to know whether another page exists."""
    rows = fetch(limit + 1, offset)
    return Page(items=rows[:limit], limit=limit, offset=offset, next_offset=offset + limit if len(rows) > limit else None)


def load_tour(r: Repositories, id: str) -> Tour:
    if (tour := r.tours.get(id)) is None:
        raise NotFound(f"Tour '{id}' not found")
    return tour


def nights(arrival: datetime, departure: datetime) -> list[datetime]:
    """The nights a stay uses: the UTC date of each day from arrival up to the day before departure."""
    first, last = arrival.astimezone(timezone.utc).date(), departure.astimezone(timezone.utc).date()
    return [datetime.combine(first + timedelta(days=i), time(), timezone.utc) for i in range((last - first).days)]


def night_range(first: date, last: date) -> list[datetime]:
    """Both ends included."""
    return [datetime.combine(first + timedelta(days=i), time(), timezone.utc) for i in range((last - first).days + 1)]
