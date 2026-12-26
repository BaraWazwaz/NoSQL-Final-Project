"""A cache outage is invisible to users; any other database outage is a clear 503."""

from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from app.clock import FrozenClock
from app.config import Settings
from app.app_services import build_app_services
from app.errors import RepositoryUnavailable
from app.main import create_app
from app.models.common import LocalizedText
from app.models.entities import Admin, Guide, Visitor
from app.repositories.circuit_breaker import CircuitBreakerCache
from app.repositories.mock import MockCacheRepository, MockSiteRepository, mock_repositories


class FlakyCache(MockCacheRepository):
    def __init__(self):
        super().__init__()
        self.down, self.calls = False, 0

    def _check(self):
        self.calls += 1
        if self.down:
            raise ConnectionError("redis is down")

    def get(self, key):
        self._check()
        return super().get(key)

    def set(self, key, value, ttl_seconds):
        self._check()
        return super().set(key, value, ttl_seconds)

    def delete(self, key):
        self._check()
        return super().delete(key)

    def claim(self, key, ttl_seconds):
        self._check()
        return super().claim(key, ttl_seconds)


def client_for(repositories):
    repositories.accounts.insert_or_replace(Visitor(id="v1", name=LocalizedText(en="V"), email="v@test.example"))
    c = build_app_services(repositories, Settings(seed_on_start=False), clock=FrozenClock())
    return TestClient(create_app(c)), {"X-Account-Id": "v1"}


def test_circuit_opens_after_repeated_failures_and_probes_again_later():
    now = [0.0]
    cache = FlakyCache()
    breaker = CircuitBreakerCache(cache, retry_seconds=10, failure_threshold=3, clock=lambda: now[0])
    breaker.set("catalog:a", 1, 60)
    assert (breaker.get("catalog:a"), breaker.state) == (1, "closed")
    cache.down = True
    for _ in range(3):
        assert breaker.get("catalog:a") is None  # a failure looks like a miss
    assert breaker.state == "open"
    calls = cache.calls
    for _ in range(5):
        breaker.get("catalog:a")
        breaker.set("catalog:b", 2, 60)
    assert cache.calls == calls  # nothing is sent while open
    now[0] = 11
    assert breaker.state == "half-open"
    assert (
        breaker.get("catalog:a") is None and cache.calls == calls + 1 and breaker.state == "open"
    )  # the probe failed: open again
    now[0] = 22
    cache.down = False
    breaker.set("catalog:a", 3, 60)  # the probe works: closed
    assert (breaker.state, breaker.get("catalog:a")) == ("closed", 3)


def test_one_failure_below_the_threshold_does_not_open_the_circuit():
    cache = FlakyCache()
    breaker = CircuitBreakerCache(cache, failure_threshold=3)
    cache.down = True
    breaker.get("k")
    cache.down = False
    breaker.set("k", 1, 60)
    assert (breaker.state, breaker.failures, breaker.get("k")) == ("closed", 0, 1)


def test_bookings_still_work_while_the_cache_is_down():
    # the idempotency key cannot be stored, so the request goes ahead unprotected
    repositories = mock_repositories()
    flaky = FlakyCache()
    repositories.cache = CircuitBreakerCache(flaky, retry_seconds=10)
    client, H = client_for(repositories)
    with client:
        admin = {"X-Account-Id": _admin(repositories)}
        site = client.post(
            "/sites", data={"name_en": "S", "description_en": "d", "city": "c", "lat": 1, "lng": 1}, headers=admin
        ).json()["id"]
        repositories.accounts.insert_or_replace(Guide(id="g1", name=LocalizedText(en="G"), email="g@test.example"))
        start = FrozenClock().now() + timedelta(days=5)
        tour = client.post(
            "/tours",
            data={
                "title_en": "T",
                "description_en": "d",
                "site_ids": [site],
                "starts_at": start.isoformat(),
                "ends_at": (start + timedelta(hours=2)).isoformat(),
                "capacity": 3,
                "price_per_person": 10,
            },
            headers={"X-Account-Id": "g1"},
        ).json()["id"]
        flaky.down = True
        r = client.post(
            "/bookings",
            params={"listing_type": "TOUR", "listing_id": tour},
            headers={**H, "Idempotency-Key": "key-0001-v1"},
        )
        assert r.status_code == 201


def test_the_site_keeps_working_while_the_cache_is_down():
    repositories = mock_repositories()
    flaky = FlakyCache()
    repositories.cache = CircuitBreakerCache(flaky, retry_seconds=10)
    client, H = client_for(repositories)
    with client:
        flaky.down = True
        s = client.post(
            "/sites",
            data={"name_en": "S", "description_en": "d", "city": "c", "lat": 1, "lng": 1},
            headers={"X-Account-Id": _admin(repositories)},
        )
        assert s.status_code == 201
        page = client.get(f"/sites/{s.json()['id']}/details", headers=H)
        assert (page.status_code, page.json()["cached"]) == (200, False)


def _admin(repositories):
    repositories.accounts.insert_or_replace(Admin(id="a1", name=LocalizedText(en="A"), email="a@test.example"))
    return "a1"


class DownSites(MockSiteRepository):
    def list_by_city(self, *args, **kwargs):
        raise RepositoryUnavailable("Firestore is unreachable")


def test_any_other_database_down_is_a_503():
    repositories = mock_repositories()
    repositories.sites = DownSites()
    client, H = client_for(repositories)
    with client:
        r = client.get("/sites", headers=H)
        assert (r.status_code, r.json()["error"]["code"]) == (503, "SERVICE_UNAVAILABLE")
        assert client.get("/guesthouses", headers=H).status_code == 200  # the rest still works
