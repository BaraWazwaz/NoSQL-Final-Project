"""Chooses the repositories the app runs on. THE place to plug in the real databases."""
from __future__ import annotations

import os
from dataclasses import replace

from ..config import Settings
from .abstract import Repositories
from .circuit_breaker import CircuitBreakerCache
from ..seed.mock_accounts import add_default_accounts
from .mock import mock_repositories


def default_repositories(settings: Settings) -> Repositories:
    """Firestore holds the documents when FIRESTORE_PROJECT_ID is set, and ChromaDB answers searches when CHROMA_HOST is set;
    everything else is the in-memory mock. When a teammate
    delivers, replace the field, e.g. `repos.cache = RedisCacheRepository(...)`. The cache is always wrapped in the circuit breaker."""
    repos = mock_repositories()
    if project := os.getenv("FIRESTORE_PROJECT_ID"):
        from .firestore import firestore_repositories  # imported here so the mocks start without loading the Google libraries
        repos = replace(repos, **firestore_repositories(project))
    else:
        add_default_accounts(repos)  # mock only
    if host := os.getenv("CHROMA_HOST"):
        from . import sentiment
        from .chroma import ChromaSearchRepository, model
        model()
        sentiment.load()  # load them now (the first time: download them), not during somebody's request
        repos.search = ChromaSearchRepository(host, int(os.getenv("CHROMA_PORT", "8001")))
    repos.cache = CircuitBreakerCache(repos.cache, settings.cache_retry_seconds)
    return repos
