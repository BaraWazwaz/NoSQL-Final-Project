from __future__ import annotations

import copy
import threading
import time
from typing import Any

from ..cache import CacheController


class MemoryCache(CacheController):
    def __init__(self) -> None:
        self._data: dict[str, tuple[Any, float | None]] = {}
        self._lock = threading.RLock()

    def ping(self) -> bool:
        return True

    def _live(self, key: str):
        item = self._data.get(key)
        if item is None:
            return None
        if item[1] is not None and item[1] <= time.monotonic():
            del self._data[key]
            return None
        return item

    def get(self, key):
        with self._lock:
            item = self._live(key)
            return copy.deepcopy(item[0]) if item else None

    def set(self, key, value, ttl_seconds=None):
        with self._lock:
            self._data[key] = (copy.deepcopy(value), time.monotonic() + ttl_seconds if ttl_seconds else None)

    def delete(self, *keys):
        with self._lock:
            return sum(1 for k in keys if self._live(k) and self._data.pop(k, None) is not None)

    def delete_prefix(self, prefix):
        with self._lock:
            ks = self.keys(prefix)
            for k in ks:
                del self._data[k]
            return len(ks)

    def keys(self, prefix):
        with self._lock:
            return sorted(k for k in list(self._data) if k.startswith(prefix) and self._live(k))
