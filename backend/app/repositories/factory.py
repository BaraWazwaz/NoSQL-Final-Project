"""Chooses the repositories the app runs on. THE place to plug in the real databases."""
from __future__ import annotations

from ..config import Settings
from .abstract import Repositories
from .circuit_breaker import CircuitBreakerCache
from ..seed.mock_accounts import add_default_accounts
from .mock import mock_repositories


def default_repositories(settings: Settings) -> Repositories:
    """Today everything is the in-memory mock. When a teammate delivers, replace the field, e.g.
    `repos.accounts = FirestoreAccountRepository(...)` or `repos.cache = RedisCacheRepository(...)`.
    The cache is always wrapped in the circuit breaker."""
    repos = mock_repositories()
    add_default_accounts(repos)  # mock only
    repos.cache = CircuitBreakerCache(repos.cache, settings.cache_retry_seconds)
    return repos
