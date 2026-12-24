"""Keyword-overlap stand-in for semantic search. It exists so the API works without
ChromaDB; Khalid replaces it with real embeddings."""
from __future__ import annotations

import re
import threading

from ...models.enums import SearchKind
from ..search import SearchController, SearchDocument, SearchHit

_TOKEN = re.compile(r"\w+", re.UNICODE)


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _TOKEN.findall(text) if len(t) > 1}


class MemorySearch(SearchController):
    def __init__(self) -> None:
        self._docs: dict[tuple[str, str], SearchDocument] = {}
        self._lock = threading.RLock()

    def ping(self) -> bool:
        return True

    def index(self, documents):
        with self._lock:
            for d in documents:
                self._docs[(d.kind, d.id)] = d

    def delete(self, kind, id):
        with self._lock:
            self._docs.pop((kind, id), None)

    @staticmethod
    def _tok(doc: SearchDocument) -> set[str]:
        return _tokens(" ".join(doc.text.values()))

    def _rank(self, q: set[str], kinds, exclude=None, limit=10):
        hits = []
        for (kind, id), doc in self._docs.items():
            if (kind, id) == exclude or (kinds and kind not in kinds):
                continue
            toks = self._tok(doc)
            overlap = len(q & toks)
            if overlap:
                hits.append(SearchHit(id=id, kind=kind, score=round(overlap / (len(q | toks) ** 0.5 * len(q) ** 0.5), 4), metadata=doc.metadata))
        hits.sort(key=lambda h: (-h.score, h.id))
        return hits[:limit]

    def search(self, query, kinds=None, limit=10):
        with self._lock:
            return self._rank(_tokens(query), kinds, None, limit)

    def similar(self, kind, id, kinds=None, limit=5):
        with self._lock:
            doc = self._docs.get((kind, id))
            return self._rank(self._tok(doc), kinds, (kind, id), limit) if doc else []
