"""A key-value cache with expiry."""

from __future__ import annotations

from abc import abstractmethod

from .health import Pingable


class CacheRepository(Pingable):
    """A short-lived copy of answers that are slow to build (Redis). It only stores and returns what it is given: the service
    asks it first, and on a miss reads the real database and stores the result (cache-aside). It never refreshes anything itself.
    The backend wraps it in CircuitBreakerCache, so connection errors may simply propagate."""

    @abstractmethod
    def get(self, key: str) -> object | None:
        """The value stored under `key`, or None when there is none or it has expired. Used before every read of a cached answer."""

    @abstractmethod
    def set(self, key: str, value: object, ttl_seconds: int) -> None:
        """InMemoryCollection a JSON-compatible value for `ttl_seconds`. Used right after a miss, with the answer read from the real database."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Remove one key (nothing happens if it is missing). Used after a write, so the next read rebuilds the answer."""

    @abstractmethod
    def claim(self, key: str, ttl_seconds: int) -> bool:
        """Take `key` if nobody holds it (Redis: SET NX EX). True if it is now yours, False if it was already taken.
        Used by idempotency keys, to refuse a request that was already received."""
