"""Chooses which repository implementations the app runs on. This is the place to plug in a real database."""

from __future__ import annotations

import os
from dataclasses import replace

from ..config import Settings
from ..seed.default_staff_accounts import add_default_accounts
from .abstract import Repositories
from .circuit_breaker import CircuitBreakerCache
from .influx_analytics import InfluxAnalyticsRepository
from .mock import mock_repositories
from .redis_cache import RedisCacheRepository


def default_repositories(settings: Settings) -> Repositories:
    """Each real database is used while its connection is set: Redis (REDIS_URL), InfluxDB (INFLUXDB_URL), Firestore (FIRESTORE_PROJECT_ID)
    and ChromaDB (CHROMA_HOST). Everything else is the in-memory mock. The cache is always wrapped in the circuit breaker."""
    repositories = mock_repositories()
    if project := os.getenv("FIRESTORE_PROJECT_ID"):
        from .firestore import (
            firestore_repositories,
        )  # imported here so the mocks start without loading the Google libraries

        repositories = replace(repositories, **firestore_repositories(project))
    else:
        add_default_accounts(repositories)  # mock only
    if host := os.getenv("CHROMA_HOST"):
        from . import sentiment
        from .chroma import ChromaSearchRepository, load_embedding_model

        load_embedding_model()
        sentiment.load_sentiment_model()  # load them now (the first time: download them), not during somebody's request
        repositories.search = ChromaSearchRepository(host, int(os.getenv("CHROMA_PORT", "8001")))
    if os.getenv("REDIS_URL"):
        repositories.cache = RedisCacheRepository()
    if os.getenv("INFLUXDB_URL"):
        repositories.analytics = InfluxAnalyticsRepository()
    repositories.cache = CircuitBreakerCache(
        repositories.cache, settings.cache_retry_seconds
    )  # whatever the cache is, a failure must not break requests
    return repositories
