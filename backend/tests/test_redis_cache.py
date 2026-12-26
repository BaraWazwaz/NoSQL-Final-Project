"""What the shared contract tests do not cover. Skipped when Redis is not running."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

import pytest
import redis

from app.repositories.circuit_breaker import CircuitBreakerCache
from app.repositories.redis_cache import RedisCacheRepository

from .conftest import Api
from .redis_testing import empty_redis_cache


@pytest.fixture()
def cache() -> RedisCacheRepository:
    return empty_redis_cache()


def test_values_expire(cache):
    cache.set("catalog:a", {"name": "الخليل"}, 60)
    assert cache.get("catalog:a") == {"name": "الخليل"}
    assert 0 < cache.redis.ttl("catalog:a") <= 60
    cache.redis.pexpire("catalog:a", 1)
    time.sleep(0.05)
    assert cache.get("catalog:a") is None


def test_an_empty_list_is_a_hit_not_a_miss(cache):
    cache.set("catalog:tours", [], 60)
    assert cache.get("catalog:tours") == []


def test_claim_expires_and_only_one_of_many_wins(cache):
    with ThreadPoolExecutor(20) as pool:
        results = list(pool.map(lambda _: cache.claim("idem:a", 60), range(20)))
    assert results.count(True) == 1
    assert 0 < cache.redis.ttl("idem:a") <= 60


def test_delete_prefix_with_more_keys_than_one_batch(cache):
    cache.redis.mset({f"catalog:{i}": 1 for i in range(1200)})
    cache.set("idem:x", 1, 60)
    cache.delete_prefix("catalog:")
    assert cache.redis.keys("*") == ["idem:x"]


@pytest.mark.parametrize("prefix", ["idem:*", "idem:?", "idem:[ab]"])
def test_delete_prefix_takes_wildcards_literally(cache, prefix):
    cache.set("idem:a", 1, 60)
    cache.set(prefix, 1, 60)
    cache.delete_prefix(prefix)
    assert cache.get("idem:a") == 1 and cache.get(prefix) is None


def test_the_site_page_comes_from_redis_until_an_edit(cache, repos, world: Api):
    repos.cache = CircuitBreakerCache(cache)
    url, headers = f"/sites/{world.site}/page", world.h(world.visitors[0])
    first, second = (world.client.get(url, headers=headers).json() for _ in range(2))
    assert (first.pop("cached"), second.pop("cached")) == (False, True)
    assert first == second
    world.make_tour()  # any catalogue write empties the cached pages
    third = world.client.get(url, headers=headers).json()
    assert third["cached"] is False and len(third["current_tours"]) == 1


def test_a_repeated_booking_is_refused(cache, repos, world: Api):
    repos.cache = CircuitBreakerCache(cache)
    tour = world.make_tour()
    assert world.book(world.visitors[0], tour, key="same-key-1").status_code == 201
    again = world.book(world.visitors[0], tour, key="same-key-1")
    assert (again.status_code, again.json()["error"]["code"]) == (409, "DUPLICATE_REQUEST")


def test_an_unreachable_redis_raises_and_the_breaker_makes_it_a_miss():
    dead = RedisCacheRepository("redis://localhost:1/0")
    with pytest.raises((redis.ConnectionError, redis.TimeoutError)):  # Linux refuses the connection, Windows times out
        dead.get("k")
    breaker = CircuitBreakerCache(dead)
    assert breaker.get("k") is None and breaker.claim("k", 60) is True
