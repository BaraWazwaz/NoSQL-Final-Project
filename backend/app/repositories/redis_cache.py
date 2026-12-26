"""The Redis implementation of CacheRepository.

It only talks to Redis: a lookup returns the cached value, or None on a miss. It never reads Firestore;
the caller does that and then calls `set` (see `Ctx.cached` in services/base.py).
Connection errors are not caught here: CircuitBreakerCache turns them into misses.
"""
from __future__ import annotations

import json
import os
import re

import redis
from redis.backoff import NoBackoff
from redis.retry import Retry

from .abstract import CacheRepository

DELETE_BATCH = 500


class RedisCacheRepository(CacheRepository):
    def __init__(self, url: str | None = None):
        self.redis = redis.Redis.from_url(
            url or os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
            decode_responses=True,  # str instead of bytes
            socket_connect_timeout=1,  # fail fast: a dead cache must not slow the site down
            socket_timeout=1,
            retry=Retry(NoBackoff(), 0),  # the circuit breaker decides when to try again
        )

    def get(self, key: str) -> object | None:
        text = self.redis.get(key)
        return None if text is None else json.loads(text)

    def set(self, key: str, value: object, ttl_seconds: int) -> None:
        self.redis.set(key, json.dumps(value, ensure_ascii=False), ex=ttl_seconds)

    def claim(self, key: str, ttl_seconds: int) -> bool:
        # nx=True: only set the key if it does not exist. Redis does this in one atomic step,
        # so when two equal requests arrive together exactly one of them gets True.
        return bool(self.redis.set(key, 1, nx=True, ex=ttl_seconds))

    def delete_prefix(self, prefix: str) -> None:
        # SCAN walks the keys in small steps; KEYS would block Redis until it has read all of them.
        # The prefix can contain text sent by a client, so * ? [ ] \ are escaped to mean themselves.
        pattern = re.sub(r"([*?\[\]\\])", r"\\\1", prefix) + "*"
        batch: list[str] = []
        for key in self.redis.scan_iter(match=pattern, count=DELETE_BATCH):
            batch.append(key)
            if len(batch) == DELETE_BATCH:
                self.redis.delete(*batch)
                batch = []
        if batch:
            self.redis.delete(*batch)
