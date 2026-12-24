"""Contract tests run against every implementation named in CONTRACT_IMPLS (default: memory).

    CONTRACT_IMPLS=memory,firestore pytest tests/contract -k document_store
    CONTRACT_IMPLS=memory,redis     pytest tests/contract -k cache

An implementation is whatever name you registered in app/controllers/registry.py.
Tests clean up after themselves by using unique ids/prefixes; point them at a throwaway database.
"""
from __future__ import annotations

import os
import uuid

import pytest

from app.controllers import registry

IMPLS = [n for n in os.environ.get("CONTRACT_IMPLS", "memory").split(",") if n]


def _make(table, name):
    if name not in table:
        pytest.skip(f"'{name}' is not registered for this controller")
    return table[name]()


@pytest.fixture(params=IMPLS)
def store(request):
    s = _make(registry.DOCUMENT_STORE, request.param)
    yield s
    s.close()


@pytest.fixture(params=IMPLS)
def cache(request):
    c = _make(registry.CACHE, request.param)
    yield c
    c.close()


@pytest.fixture(params=IMPLS)
def analytics(request):
    a = _make(registry.ANALYTICS, request.param)
    yield a
    a.close()


@pytest.fixture(params=IMPLS)
def search(request):
    s = _make(registry.SEARCH, request.param)
    yield s
    s.close()


@pytest.fixture()
def uid() -> str:
    """Unique suffix so reruns against a real database never collide."""
    return uuid.uuid4().hex[:8]
