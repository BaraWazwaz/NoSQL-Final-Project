"""Which implementations the contract tests run against. Every real repository goes in the list of its collection, next to the mock one.

Each factory must return an EMPTY repository. The real ones are added when their database is reachable:
Firestore only through its emulator (FIRESTORE_EMULATOR_HOST), never the real project; ChromaDB when CHROMA_TEST_PORT names a running server.
Redis and InfluxDB skip their tests when they do not answer (tests/adapters/redis_testing.py, tests/adapters/influx_testing.py).
"""
from __future__ import annotations

import os
from collections.abc import Callable
from uuid import uuid4

import pytest

from app.repositories import mock as M

from ..adapters.influx_testing import empty_influx_analytics
from ..adapters.redis_testing import empty_redis_cache


def implementation(factory: Callable, name: str):
    return pytest.param(factory, id=name)


ACCOUNTS = [implementation(M.MockAccountRepository, "mock")]
SITES = [implementation(M.MockSiteRepository, "mock")]
GUESTHOUSES = [implementation(M.MockGuestHouseRepository, "mock")]
TOURS = [implementation(M.MockTourRepository, "mock")]
BOOKINGS = [implementation(M.MockBookingRepository, "mock")]
REVIEWS = [implementation(M.MockReviewRepository, "mock")]
ANALYTICS = [implementation(M.MockAnalyticsRepository, "mock"), implementation(empty_influx_analytics, "influxdb")]
SEARCH = [implementation(M.MockSearchRepository, "mock")]
CACHE = [implementation(M.MockCacheRepository, "mock"), implementation(empty_redis_cache, "redis")]

if os.getenv("FIRESTORE_EMULATOR_HOST"):
    from google.cloud.firestore import Client

    from app.repositories import firestore as F

    def empty(repository):
        return lambda: repository(Client(project=f"test-{uuid4().hex[:12]}"))  # the emulator gives every project id its own empty database

    ACCOUNTS.append(implementation(empty(F.FirestoreAccountRepository), "firestore"))
    SITES.append(implementation(empty(F.FirestoreSiteRepository), "firestore"))
    GUESTHOUSES.append(implementation(empty(F.FirestoreGuestHouseRepository), "firestore"))
    TOURS.append(implementation(empty(F.FirestoreTourRepository), "firestore"))
    BOOKINGS.append(implementation(empty(F.FirestoreBookingRepository), "firestore"))
    REVIEWS.append(implementation(empty(F.FirestoreReviewRepository), "firestore"))

if os.getenv("CHROMA_TEST_PORT"):
    from app.repositories.chroma import ChromaSearchRepository

    def empty_chroma_search():
        return ChromaSearchRepository("localhost", int(os.environ["CHROMA_TEST_PORT"]), prefix=f"test-{uuid4().hex[:12]}-")  # collections of its own

    SEARCH.append(implementation(empty_chroma_search, "chromadb"))
