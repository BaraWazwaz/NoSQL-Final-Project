"""An empty Redis cache for tests. Uses database 15, never the app's database 0, and EMPTIES it."""

from __future__ import annotations

import os

import pytest
import redis

from app.repositories.redis_cache import RedisCacheRepository

URL = os.environ.get(
    "REDIS_TEST_URL", "redis://:supersecretredis@localhost:6379/15"
)  # the password from containers/.env.example


def empty_redis_cache() -> RedisCacheRepository:
    cache = RedisCacheRepository(URL)
    try:
        cache.redis.flushdb()
    except (redis.ConnectionError, redis.TimeoutError):
        pytest.skip("Redis is not running: start it with containers/scripts/setup.sh")
    return cache
