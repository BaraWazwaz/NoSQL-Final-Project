"""Stores cached answers in Redis, a key-value database kept in memory, so repeated reads skip the slower real database.
It only stores and returns what it is given: a miss returns None and the caller decides what to do (see ServiceContext.cached)."""

from __future__ import annotations

import json
import os

import redis

from ..errors import RepositoryUnavailable
from ..tracing import traced
from .abstract import CacheRepository


@traced
class RedisCacheRepository(CacheRepository):
    def __init__(self, url: str | None = None):
        """Connect to `url`, by default REDIS_URL. It fails after one second, so a dead Redis cannot make the site wait."""
        self.redis = redis.Redis.from_url(
            url or os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
            retry=None,
        )

    def get(self, key: str) -> object | None:
        """The value stored under `key`, or None on a miss."""
        text = self.redis.get(key)
        return None if text is None else json.loads(text)

    def set(self, key: str, value: object, ttl_seconds: int) -> None:
        """InMemoryCollection `value` as JSON; Redis forgets it after `ttl_seconds`."""
        self.redis.set(key, json.dumps(value, ensure_ascii=False), ex=ttl_seconds)

    def delete(self, key: str) -> None:
        """Remove `key`, e.g. after a write made its cached answer out of date."""
        self.redis.delete(key)

    def claim(self, key: str, ttl_seconds: int) -> bool:
        """Set `key` only if it does not exist yet (NX); Redis does this in one step, so of two equal requests that arrive together exactly one gets True."""
        return bool(self.redis.set(key, 1, nx=True, ex=ttl_seconds))

    def ping(self):
        """Ask Redis to answer PING; a dead Redis raises, which the health route reports as DOWN."""
        try:
            self.redis.ping()
        except redis.RedisError as error:
            raise RepositoryUnavailable("Redis is unreachable") from error
        return "Redis answered PING"
