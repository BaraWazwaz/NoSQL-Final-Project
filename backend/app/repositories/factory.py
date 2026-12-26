"""Chooses which repository implementations the app runs on. This is the place to plug in a real database."""
from __future__ import annotations

import os

from ..config import Settings
from ..seed.mock_accounts import add_default_accounts
from .abstract import Repositories
from .circuit_breaker import CircuitBreakerCache
from .influx_analytics import InfluxAnalyticsRepository
from .mock import mock_repositories
from .redis_cache import RedisCacheRepository


def default_repositories(settings: Settings) -> Repositories:
    """Everything is the in-memory mock, except the cache when REDIS_URL is set and analytics when INFLUXDB_URL is set.
    When a teammate delivers another database, replace its field here, e.g. `repos.accounts = FirestoreAccountRepository()`."""
    repos = mock_repositories()
    add_default_accounts(repos)  # mock only
    if os.environ.get("REDIS_URL"):
        repos.cache = RedisCacheRepository()
    if os.environ.get("INFLUXDB_URL"):
        repos.analytics = InfluxAnalyticsRepository()
    repos.cache = CircuitBreakerCache(repos.cache, settings.cache_retry_seconds)  # whatever the cache is, a failure must not break requests
    return repos
