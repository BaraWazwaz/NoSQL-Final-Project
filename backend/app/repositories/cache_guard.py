from __future__ import annotations

import logging
import time

from .abstract import CacheRepository

log = logging.getLogger(__name__)


class GuardedCache(CacheRepository):
    """Circuit breaker around any cache: after a failure every call is skipped (a miss, a no-op) until
    `retry_seconds` have passed; the next call then tries the real cache again. The site never fails because of the cache."""

    def __init__(self, inner: CacheRepository, retry_seconds: int = 10, clock=time.monotonic):
        self.inner, self.retry_seconds, self.clock = inner, retry_seconds, clock
        self.down_until = 0.0

    def _try(self, fn, *args):
        if self.clock() < self.down_until:
            return None
        try:
            return fn(*args)
        except Exception:  # noqa: BLE001 - any cache error means "cache is down"
            self.down_until = self.clock() + self.retry_seconds
            log.warning("cache down; skipping it for %ss", self.retry_seconds)
            return None

    def get(self, key):
        return self._try(self.inner.get, key)

    def set(self, key, value, ttl_seconds):
        self._try(self.inner.set, key, value, ttl_seconds)

    def delete_prefix(self, prefix):
        self._try(self.inner.delete_prefix, prefix)
