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
