"""A cache outage is invisible to users; any other database outage is a clear 503."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.clock import FrozenClock
from app.config import Settings
from app.container import build_container
from app.errors import RepositoryUnavailable
from app.main import create_app
from app.models.entities import Account
from app.repositories.cache_guard import GuardedCache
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

    def delete_prefix(self, prefix):
        self._check()
        return super().delete_prefix(prefix)


def client_for(repos):
    repos.accounts.save(Account(id="v1", role="VISITOR", name={"en": "V"}, email="v@t.example"))
    c = build_container(repos, Settings(seed_on_start=False), clock=FrozenClock())
    return TestClient(create_app(c)), {"X-Account-Id": "v1"}


def test_cache_down_backs_off_and_probes_again_after_the_interval():
    now = [0.0]
    cache = FlakyCache()
    guarded = GuardedCache(cache, retry_seconds=10, clock=lambda: now[0])
    guarded.set("catalog:a", 1, 60)
    assert guarded.get("catalog:a") == 1
    cache.down = True
    assert guarded.get("catalog:a") is None  # the failure is a miss ...
    calls = cache.calls
    for _ in range(5):
        guarded.get("catalog:a")
        guarded.set("catalog:b", 2, 60)
    assert cache.calls == calls  # ... and nothing more is sent while it is backing off
    now[0] = 11
    assert guarded.get("catalog:a") is None and cache.calls == calls + 1  # one probe, fails, backs off again
    cache.down = False
    now[0] = 22
    guarded.set("catalog:a", 3, 60)
    assert guarded.get("catalog:a") == 3  # recovered


def test_the_site_keeps_working_while_the_cache_is_down():
    repos = mock_repositories()
    flaky = FlakyCache()
    repos.cache = GuardedCache(flaky, retry_seconds=10)
    client, H = client_for(repos)
    with client:
        repos.cities.save(__import__("app.models.entities", fromlist=["City"]).City(id="c", name={"en": "C"}, location={"lat": 1, "lng": 1}))
        flaky.down = True
        s = client.post("/sites", json={"name": {"en": "S"}, "description": {"en": "d"}, "city_id": "c", "location": {"lat": 1, "lng": 1}},
                        headers={"X-Account-Id": _desk(repos)})
        assert s.status_code == 201
        page = client.get(f"/sites/{s.json()['id']}/page", headers=H)
        assert (page.status_code, page.json()["cached"]) == (200, False)


def _desk(repos):
    repos.accounts.save(Account(id="d1", role="DESK", name={"en": "D"}, email="d@t.example"))
    return "d1"


class DownSites(MockSiteRepository):
    def list(self, *a, **k):
        raise RepositoryUnavailable("Firestore is unreachable")


def test_any_other_database_down_is_a_503():
    repos = mock_repositories()
    repos.sites = DownSites()
    client, H = client_for(repos)
    with client:
        r = client.get("/sites", headers=H)
        assert (r.status_code, r.json()["error"]["code"]) == (503, "SERVICE_UNAVAILABLE")
        assert client.get("/cities", headers=H).status_code == 200  # the rest still works
