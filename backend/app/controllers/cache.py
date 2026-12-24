"""Cache controller: the contract for Redis (Ameer).

Values are JSON-compatible (dict, list, str, int, float, bool). A miss returns None.
"""
from __future__ import annotations

from abc import abstractmethod
from collections.abc import Callable
from typing import Any

from .base import Controller


class CacheController(Controller):
    name = "cache"

    @abstractmethod
    def get(self, key: str) -> Any | None: ...

    @abstractmethod
    def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None: ...

    @abstractmethod
    def delete(self, *keys: str) -> int:
        """Return how many keys existed."""

    @abstractmethod
    def delete_prefix(self, prefix: str) -> int:
        """Delete every key starting with `prefix` (Redis: SCAN, never KEYS). Return the count."""

    @abstractmethod
    def keys(self, prefix: str) -> list[str]:
        """Live keys starting with `prefix`; used to count active sessions."""

    def get_or_set(self, key: str, factory: Callable[[], Any], ttl_seconds: int) -> tuple[Any, bool]:
        """Cache-aside helper. Returns (value, was_hit)."""
        hit = self.get(key)
        if hit is not None:
            return hit, True
        value = factory()
        if value is not None:
            self.set(key, value, ttl_seconds)
        return value, False
