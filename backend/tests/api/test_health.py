"""The admin health routes: one per database."""

from __future__ import annotations

import pytest

from app.errors import RepositoryUnavailable

from ..conftest import Api

DATABASES = ["firestore", "redis", "influxdb", "chromadb"]


@pytest.mark.parametrize("database", DATABASES)
def test_only_the_admin_reads_health_and_mocks_answer_up(world: Api, database):
    w = world

    answer = w.client.get(f"/health/{database}", headers=w.h(w.admin))

    assert answer.status_code == 200
    assert answer.json()["database"] == database
    assert answer.json()["status"] == "UP"
    assert w.client.get(f"/health/{database}", headers=w.h(w.desk)).status_code == 403


def test_a_database_that_does_not_answer_is_down_not_an_error(world: Api, monkeypatch):
    w = world

    def refuse():
        raise RepositoryUnavailable("Redis is unreachable")

    monkeypatch.setattr(w.c.context.repositories.cache, "ping", refuse)

    answer = w.client.get("/health/redis", headers=w.h(w.admin))

    assert answer.status_code == 200
    assert answer.json() == {"database": "redis", "status": "DOWN", "detail": "Redis is unreachable"}


def test_monitor_counts_cache_hits_and_shows_database_calls_for_a_few_seconds(world: Api, monkeypatch):
    from app import monitor
    from app.tracing import traced

    w = world
    before = dict(monitor.cache)
    w.client.get(f"/sites/{w.site}/details", headers=w.h(w.visitors[0]))
    w.client.get(f"/sites/{w.site}/details", headers=w.h(w.visitors[0]))

    class FakeFirestoreThing:
        __module__ = "app.repositories.firestore.fake"

        def read(self):
            return 1

    traced(FakeFirestoreThing)().read()  # a class whose module says Firestore is noted
    w.client.get("/health/firestore", headers=w.h(w.admin))  # the health routes' own calls are not
    shown = w.client.get("/health/monitor", headers=w.h(w.admin)).json()

    assert shown["cache"]["hits"] == before["hits"] + 1 and shown["cache"]["misses"] == before["misses"] + 1
    assert shown["calls"]["firestore"][0]["what"] == "FakeFirestoreThing.read"
    assert set(shown["calls"]) == set(DATABASES)
    assert w.client.get("/health/monitor", headers=w.h(w.desk)).status_code == 403
    monkeypatch.setattr(monitor, "SHOW_SECONDS", -1)
    assert all(not found for found in w.client.get("/health/monitor", headers=w.h(w.admin)).json()["calls"].values())


def test_the_system_page_does_not_fill_itself_with_its_own_account_lookups(world: Api, monkeypatch):
    from app import monitor
    from app.tracing import noted

    w = world
    monitor.calls["firestore"].clear()  # other tests may have left calls behind
    accounts = type(w.c.context.repositories.accounts)
    monkeypatch.setattr(accounts, "get", noted("firestore", "Accounts.get", accounts.get))
    seen = lambda: w.client.get("/health/monitor", headers=w.h(w.admin)).json()["calls"]["firestore"]  # noqa: E731

    assert seen() == []  # the request itself looked the admin up
    w.client.get("/sites", headers=w.h(w.admin))
    assert [c["what"] for c in seen()] == ["Accounts.get"]  # an ordinary request is noted
