"""Keeps a broken cache from breaking the site: after repeated failures it stops calling the cache for a while, so requests answer
from the real database at full speed instead of waiting for timeouts. Wrap any CacheRepository in it."""

from __future__ import annotations

import time
from collections.abc import Callable

from ..tracing import traced
from .abstract import CacheRepository


@traced
class CircuitBreakerCache(CacheRepository):
    """closed: calls go to the cache; `failure_threshold` failures in a row open the circuit.
    open: calls are skipped (a miss, or nothing stored) for `retry_seconds`.
    half-open: after that, one call is let through as a probe; if it works the circuit closes, if it fails it opens again."""

    def __init__(
        self,
        cache: CacheRepository,
        retry_seconds: int = 10,
        failure_threshold: int = 3,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.cache, self.retry_seconds, self.failure_threshold, self.clock = (
            cache,
            retry_seconds,
            failure_threshold,
            clock,
        )
        self.failures = 0
        self.opened_at: float | None = None

    @property
    def state(self) -> str:
        """ "closed", "open" or "half-open"."""
        if self.opened_at is None:
            return "closed"
        return "half-open" if self.clock() - self.opened_at >= self.retry_seconds else "open"

    def call(self, fn, *args):
        """Run one cache call through the circuit. Returns its result, or None when the circuit is open or the call failed."""
        if self.state == "open":
            return None
        try:
            result = fn(*args)
        except Exception:  # any cache error counts as a failure
            self.failures += 1
            if (
                self.opened_at is not None or self.failures >= self.failure_threshold
            ):  # a failed probe opens it again at once
                self.opened_at = self.clock()
            return None
        self.failures, self.opened_at = 0, None
        return result

    def get(self, key):
        return self.call(self.cache.get, key)

    def set(self, key, value, ttl_seconds):
        self.call(self.cache.set, key, value, ttl_seconds)

    def delete(self, key):
        self.call(self.cache.delete, key)

    def claim(self, key, ttl_seconds):
        """When the cache cannot answer nobody is blocked: the request goes ahead unprotected."""
        return self.call(self.cache.claim, key, ttl_seconds) is not False

    def ping(self):
        """Asks the real cache directly, so an open circuit does not hide whether Redis is back."""
        return f"{self.cache.ping()}; circuit {self.state}"
