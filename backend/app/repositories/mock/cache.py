"""A cache in memory."""

from __future__ import annotations

import time

from ...tracing import traced
from .. import abstract
from .store import lock


@traced
class MockCacheRepository(abstract.CacheRepository):
    def ping(self):
        return "in-memory mock"

    def __init__(self) -> None:
        self.data: dict[str, tuple[object, float]] = {}

    def get(self, key):
        value, expires = self.data.get(key, (None, 0.0))
        if expires <= time.monotonic():
            self.data.pop(key, None)
            return None
        return value

    def set(self, key, value, ttl_seconds):
        self.data[key] = (value, time.monotonic() + ttl_seconds)

    def claim(self, key, ttl_seconds):
        with lock:
            if self.get(key) is not None:
                return False
            self.set(key, 1, ttl_seconds)
            return True

    def delete(self, key):
        self.data.pop(key, None)
