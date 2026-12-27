"""What every service needs: the settings, the clock and the repositories, and the cache-aside read."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .. import monitor
from ..clock import Clock
from ..config import Settings
from ..repositories.abstract import Repositories

SEARCH = "search:"  # the key of a cached search: this, the kind, the words in lower case
SEARCH_TTL = 60
SITE_PAGE = "site-page:"  # the cache key of a site page is this followed by the site id


@dataclass
class ServiceContext:
    settings: Settings
    clock: Clock
    repositories: Repositories

    def now(self) -> datetime:
        return self.clock.now()

    def cache_aside(self, key: str, factory, ttl: int) -> tuple[Any, bool]:
        """Cache-aside read: return the cached value; on a miss compute it with `factory`, store it for `ttl` seconds and return it.
        Returns (value, True if it came from the cache). The cache never raises (CircuitBreakerCache), so a down cache means computing every time."""
        if (hit := self.repositories.cache.get(key)) is not None:
            monitor.cache["hits"] += 1
            return hit, True
        monitor.cache["misses"] += 1
        value = factory()
        self.repositories.cache.set(key, value, ttl)
        return value, False

    def search_ids(self, kind, q: str, limit: int) -> list[str]:
        """The ids a semantic search finds, best first. Cached for SEARCH_TTL seconds (only the ids, so a place renamed meanwhile shows its new name):
        the same question asked again skips the embedding and ChromaDB. A new or edited place can take that long to appear."""
        ids, _ = self.cache_aside(
            f"{SEARCH}{kind}:{q.strip().lower()}", lambda: self.repositories.search.search(kind, q, limit), SEARCH_TTL
        )
        return ids

    def forget_cached_site_pages(self, *site_ids: str) -> None:
        """After a write that changes what these sites' pages show: delete their cached pages so the next read rebuilds them."""
        for id in site_ids:
            self.repositories.cache.delete(SITE_PAGE + id)
