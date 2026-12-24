"""Maps the names in .env (DOCUMENT_STORE=..., CACHE=..., ANALYTICS=..., SEARCH=...) to implementations.

TO ADD YOUR IMPLEMENTATION: write a class that inherits the matching abstract controller, then
add one line below. Import lazily (inside the lambda) so a missing driver never breaks the other
databases. Example:

    DOCUMENT_STORE["firestore"] = lambda: __import__("app.controllers.firestore", fromlist=["x"]).FirestoreDocumentStore()
"""
from __future__ import annotations

from collections.abc import Callable

from .analytics import AnalyticsController
from .cache import CacheController
from .document_store import DocumentStoreController
from .memory import MemoryAnalytics, MemoryCache, MemoryDocumentStore, MemorySearch
from .search import SearchController

DOCUMENT_STORE: dict[str, Callable[[], DocumentStoreController]] = {"memory": MemoryDocumentStore}
CACHE: dict[str, Callable[[], CacheController]] = {"memory": MemoryCache}
ANALYTICS: dict[str, Callable[[], AnalyticsController]] = {"memory": MemoryAnalytics}
SEARCH: dict[str, Callable[[], SearchController]] = {"memory": MemorySearch}

# --- teammates: register here ------------------------------------------------
# Ameer:  CACHE["redis"] = ...      ANALYTICS["influx"] = ...
# Khalid: DOCUMENT_STORE["firestore"] = ...      SEARCH["chroma"] = ...
