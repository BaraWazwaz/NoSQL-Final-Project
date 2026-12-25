from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from ..clock import Clock
from ..config import Settings
from ..errors import Invalid, NotFound
from ..models.common import Page
from ..models.entities import Account, NearbyRef, Tour
from ..models.enums import Role
from ..repositories.abstract import Repositories

CATALOG_PREFIX = "catalog:"  # every cached catalogue entry starts with this and is dropped on any catalogue or review write


@dataclass
class Ctx:
    settings: Settings
    clock: Clock
    r: Repositories

    def now(self) -> datetime:
        return self.clock.now()

    def cached(self, key: str, factory, ttl: int) -> tuple[Any, bool]:
        """Cache-aside. The cache never raises (CircuitBreakerCache), so a down cache just means computing every time."""
        hit = self.r.cache.get(key)
        if hit is not None:
            return hit, True
        value = factory()
        self.r.cache.set(key, value, ttl)
        return value, False

    def invalidate(self) -> None:
        self.r.cache.delete_prefix(CATALOG_PREFIX)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def has_role(actor: Account | None, role: Role) -> bool:
    """ADMIN holds every DESK and ANALYTIC power."""
    return actor is not None and (actor.role == role or (actor.role == Role.ADMIN and role in (Role.DESK, Role.ANALYTIC)))


def page_of(fetch, limit: int, offset: int) -> Page:
    """`fetch(limit, offset)` is a repository call. Ask for one extra row to know whether another page exists."""
    rows = fetch(limit + 1, offset)
    return Page(items=rows[:limit], limit=limit, offset=offset, next_offset=offset + limit if len(rows) > limit else None)


def nearby_refs(r: Repositories, site_ids: list[str], guesthouse_ids: list[str], own_id: str) -> tuple[list[NearbyRef], list[NearbyRef]]:
    """The desk picks nearby places by id; they are embedded as documents, in the order given."""
    def build(repo, ids: list[str], what: str) -> list[NearbyRef]:
        ids = [i for i in dict.fromkeys(ids) if i != own_id]
        found = {e.id: e for e in repo.get_many(ids)}
        if len(found) != len(ids):
            raise Invalid(f"Unknown {what} in the nearby list")
        return [NearbyRef(id=i, name=found[i].name, location=found[i].location) for i in ids]
    return build(r.sites, site_ids, "site"), build(r.guesthouses, guesthouse_ids, "guesthouse")


def place_repos(r: Repositories) -> list[Any]:
    """Sites and guesthouses embed each other and the city, so the sync code treats both the same way."""
    return [r.sites, r.guesthouses]


def load_tour(r: Repositories, id: str) -> Tour:
    if (tour := r.tours.get(id)) is None:
        raise NotFound(f"Tour '{id}' not found")
    return tour
