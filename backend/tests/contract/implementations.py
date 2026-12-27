"""Which implementations the contract tests run against. Every real repository goes in the list of its collection, next to the mock one.

Each factory must return an EMPTY repository. The real ones are added when their database is reachable:
Firestore only through its emulator (FIRESTORE_EMULATOR_HOST), never the real project; ChromaDB when CHROMA_TEST_PORT names a running server.
Redis and InfluxDB skip their tests when they do not answer (tests/adapters/redis_testing.py, tests/adapters/influx_testing.py).
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from uuid import uuid4

import pytest

from app.repositories import mock

from ..adapters.influx_testing import empty_influx_analytics
from ..adapters.redis_testing import empty_redis_cache


def implementation(factory: Callable, name: str):
    return pytest.param(factory, id=name)


ACCOUNTS = [implementation(mock.MockAccountRepository, "mock")]
SITES = [implementation(mock.MockSiteRepository, "mock")]
GUESTHOUSES = [implementation(mock.MockGuestHouseRepository, "mock")]
TOURS = [implementation(mock.MockTourRepository, "mock")]
BOOKINGS = [implementation(mock.MockBookingRepository, "mock")]
REVIEWS = [implementation(mock.MockReviewRepository, "mock")]
ANALYTICS = [implementation(mock.MockAnalyticsRepository, "mock"), implementation(empty_influx_analytics, "influxdb")]
SEARCH = [implementation(mock.MockSearchRepository, "mock")]
PHOTOS = [implementation(lambda: mock.MockPhotoRepository(tempfile.mkdtemp()), "mock")]
CACHE = [implementation(mock.MockCacheRepository, "mock"), implementation(empty_redis_cache, "redis")]

if os.getenv("FIRESTORE_EMULATOR_HOST"):
    from google.cloud.firestore import Client

    from app.repositories import firestore

    def empty(repository):
        return lambda: repository(
            Client(project=f"test-{uuid4().hex[:12]}")
        )  # the emulator gives every project id its own empty database

    ACCOUNTS.append(implementation(empty(firestore.FirestoreAccountRepository), "firestore"))
    SITES.append(implementation(empty(firestore.FirestoreSiteRepository), "firestore"))
    GUESTHOUSES.append(implementation(empty(firestore.FirestoreGuestHouseRepository), "firestore"))
    TOURS.append(implementation(empty(firestore.FirestoreTourRepository), "firestore"))
    BOOKINGS.append(implementation(empty(firestore.FirestoreBookingRepository), "firestore"))
    REVIEWS.append(implementation(empty(firestore.FirestoreReviewRepository), "firestore"))
    PHOTOS.append(implementation(empty(firestore.FirestorePhotoRepository), "firestore"))

if os.getenv("CHROMA_TEST_PORT"):
    from app.repositories.chroma import ChromaSearchRepository

    def empty_chroma_search():
        return ChromaSearchRepository(
            "localhost", int(os.environ["CHROMA_TEST_PORT"]), prefix=f"test-{uuid4().hex[:12]}-"
        )  # collections of its own

    SEARCH.append(implementation(empty_chroma_search, "chromadb"))
