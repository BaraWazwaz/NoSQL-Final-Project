"""Chooses the repositories the app runs on. THE place to plug in the real databases."""
from __future__ import annotations

from ..config import Settings
from .abstract import Repositories
from .circuit_breaker import CircuitBreakerCache
from ..seed.mock_accounts import add_default_accounts
from .mock import mock_repositories
from .redis_cache import RedisCacheRepository


def default_repositories(settings: Settings) -> Repositories:
    """The cache is Redis (REDIS_URL); everything else is still the in-memory mock. When a teammate delivers, replace the field, e.g.
    `repos.accounts = FirestoreAccountRepository(...)`.
    The cache is always wrapped in the circuit breaker."""
    repos = mock_repositories()
    add_default_accounts(repos)  # mock only
    repos.cache = CircuitBreakerCache(RedisCacheRepository(), settings.cache_retry_seconds)
    return repos
