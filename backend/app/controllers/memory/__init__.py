"""In-memory implementations. They are the reference behaviour and the default,
so the whole API works with no database running. Data is lost on restart."""
from .analytics import MemoryAnalytics
from .cache import MemoryCache
from .document_store import MemoryDocumentStore
from .search import MemorySearch

__all__ = ["MemoryAnalytics", "MemoryCache", "MemoryDocumentStore", "MemorySearch"]
