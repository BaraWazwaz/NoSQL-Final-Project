from __future__ import annotations

import logging
import time
from collections.abc import Callable

from .abstract import CacheRepository

log = logging.getLogger(__name__)


class CircuitBreakerCache(CacheRepository):
    """A circuit breaker around any cache, so a cache outage never breaks a request.

    closed:    calls go to the cache. `failure_threshold` failures in a row open the circuit.
    open:      calls are skipped (a miss, or nothing stored) for `retry_seconds`.
    half-open: after that time ONE call is let through as a probe. If it works the circuit closes, if it fails it opens again.
    """

    def __init__(self, cache: CacheRepository, retry_seconds: int = 10, failure_threshold: int = 3,
                 clock: Callable[[], float] = time.monotonic):
        self.cache, self.retry_seconds, self.failure_threshold, self.clock = cache, retry_seconds, failure_threshold, clock
        self.failures = 0
        self.opened_at: float | None = None

    @property
    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        return "half-open" if self.clock() - self.opened_at >= self.retry_seconds else "open"

    def call(self, fn, *args):
        if self.state == "open":
            return None
        try:
            result = fn(*args)
        except Exception:  # noqa: BLE001  any cache error counts as a failure
            self.failures += 1
            if self.opened_at is not None or self.failures >= self.failure_threshold:  # a failed probe reopens at once
                self.opened_at = self.clock()
                log.warning("cache circuit open for %ss", self.retry_seconds)
            return None
        self.failures, self.opened_at = 0, None
        return result

    def get(self, key):
        return self.call(self.cache.get, key)

    def claim(self, key, ttl_seconds):
        """When the cache cannot answer, nobody is blocked: the request goes ahead unprotected."""
        return self.call(self.cache.claim, key, ttl_seconds) is not False

    def set(self, key, value, ttl_seconds):
        self.call(self.cache.set, key, value, ttl_seconds)

    def delete_prefix(self, prefix):
        self.call(self.cache.delete_prefix, prefix)
