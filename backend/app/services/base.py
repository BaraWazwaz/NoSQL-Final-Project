from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Generic, TypeVar

from ..clock import Clock
from ..config import Settings
from ..controllers.analytics import AnalyticsController
from ..controllers.cache import CacheController
from ..controllers.document_store import DocumentStoreController, Filter
from ..controllers.search import SearchController
from ..errors import NotFound
from ..models.common import Entity, Page
from ..models.entities import Account
from ..models.enums import Role, Sentiment

log = logging.getLogger(__name__)
T = TypeVar("T", bound=Entity)

# Cache key layout. Everything under "catalog:" is dropped on any catalog or review write.
CATALOG_PREFIX = "catalog:"
SESSION_PREFIX = "session:"


@dataclass
class Ctx:
    """Everything a service needs. Built once in container.py."""
    settings: Settings
    clock: Clock
    store: DocumentStoreController
    cache: CacheController
    analytics: AnalyticsController
    search: SearchController

    def now(self) -> datetime:
        return self.clock.now()

    # ---- best-effort side effects: the document store is the source of truth, so a cache or
    # ---- search outage must never fail a write or a read (see docs/DESIGN.md, "Failure behaviour").
    def invalidate(self) -> None:
        try:
            self.cache.delete_prefix(CATALOG_PREFIX)
        except Exception:  # noqa: BLE001
            log.exception("cache invalidation failed; entries expire by TTL")

    def cached(self, key: str, factory, ttl: int):
        """Cache-aside that degrades to computing directly. Returns (value, hit)."""
        try:
            hit = self.cache.get(key)
        except Exception:  # noqa: BLE001
            log.exception("cache unavailable; serving uncached")
            return factory(), False
        if hit is not None:
            return hit, True
        value = factory()
        try:
            self.cache.set(key, value, ttl)
        except Exception:  # noqa: BLE001
            log.exception("cache write failed")
        return value, False

    def index(self, documents) -> None:
        try:
            self.search.index(documents)
        except Exception:  # noqa: BLE001
            log.exception("search index write failed; re-run the seed/reindex to repair")

    def unindex(self, kind, id: str) -> None:
        try:
            self.search.delete(kind, id)
        except Exception:  # noqa: BLE001
            log.exception("search index delete failed")

    def sentiment(self, text: str) -> Sentiment:
        """Review sentiment comes from the search controller's embeddings. If it is down the review is
        stored as NEUTRAL rather than refused."""
        try:
            return Sentiment(self.search.sentiment(text))
        except Exception:  # noqa: BLE001
            log.exception("sentiment unavailable; storing NEUTRAL")
            return Sentiment.NEUTRAL


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def has_role(actor: Account | None, role: Role) -> bool:
    """ADMIN holds every DESK and ANALYTIC power."""
    if actor is None:
        return False
    return actor.role == role or (actor.role == Role.ADMIN and role in (Role.DESK, Role.ANALYTIC))


class Repo(Generic[T]):
    """Typed view of one collection."""

    def __init__(self, ctx: Ctx, collection: str, model: type[T]):
        self.ctx, self.collection, self.model = ctx, collection, model

    def find(self, id: str) -> T | None:
        doc = self.ctx.store.get(self.collection, id)
        return self.model.model_validate(doc) if doc else None

    def get(self, id: str) -> T:
        found = self.find(id)
        if found is None:
            raise NotFound(f"{self.model.__name__} '{id}' not found")
        return found

    def save(self, entity: T) -> T:
        self.ctx.store.put(self.collection, entity.id, entity.model_dump(mode="python"))
        return entity

    def delete(self, id: str) -> None:
        if not self.ctx.store.delete(self.collection, id):
            raise NotFound(f"{self.model.__name__} '{id}' not found")

    def query(self, *filters: Filter, order_by: str | None = None, descending: bool = False, limit: int | None = None) -> list[T]:
        rows = self.ctx.store.query(self.collection, filters, order_by, descending, limit)
        return [self.model.model_validate(r) for r in rows]

    def page(self, *filters: Filter, limit: int, offset: int) -> Page[T]:
        """One page straight from the database (asks for one extra row to know whether there is a next page)."""
        rows = self.ctx.store.query(self.collection, filters, None, False, limit + 1, offset)
        items = [self.model.model_validate(r) for r in rows[:limit]]
        return Page(items=items, limit=limit, offset=offset, next_offset=offset + limit if len(rows) > limit else None)
