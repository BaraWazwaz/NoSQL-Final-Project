"""Keyword-overlap stand-in for semantic search and sentiment. It exists so the API works without
ChromaDB; Khalid replaces it with real embeddings."""
from __future__ import annotations

import re
import threading

from ...models.enums import Sentiment
from ..search import SearchController, SearchDocument, SearchHit

_TOKEN = re.compile(r"\w+", re.UNICODE)

_POSITIVE = {"wonderful", "beautiful", "loved", "worth", "stunning", "warm", "great", "amazing", "good", "excellent", "rich",
             "recommend", "perfect", "lovely", "ممتاز", "رائعة", "رائع", "أجمل", "أنصح", "شغف", "بشغف", "ساحر", "جميل", "جيد", "مميز", "عظيم"}
_NEGATIVE = {"crowded", "late", "thin", "rushed", "bad", "dirty", "rude", "boring", "disappointing", "poor", "expensive",
             "مزدحم", "مزدحما", "تأخر", "سيئ", "قصيرا", "مخيب", "غالي", "كافية"}
_NEGATIONS = {"not", "never", "no", "لم", "ليس", "غير"}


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

    def _rank(self, q: set[str], kind, exclude=None, limit=10):
        hits = []
        for (k, id), doc in self._docs.items():
            if k != kind or (k, id) == exclude:
                continue
            toks = self._tok(doc)
            overlap = len(q & toks)
            if overlap:
                hits.append(SearchHit(id=id, kind=k, score=round(overlap / (len(q | toks) ** 0.5 * len(q) ** 0.5), 4), metadata=doc.metadata))
        hits.sort(key=lambda h: (-h.score, h.id))
        return hits[:limit]

    def search(self, query, kind, limit=10):
        with self._lock:
            return self._rank(_tokens(query), kind, None, limit)

    def similar(self, kind, id, limit=5):
        with self._lock:
            doc = self._docs.get((kind, id))
            return self._rank(self._tok(doc), kind, (kind, id), limit) if doc else []

    def sentiment(self, text):
        words = [t.lower() for t in _TOKEN.findall(text)]
        score = 0
        for i, w in enumerate(words):
            sign = 1 if w in _POSITIVE else -1 if w in _NEGATIVE else 0
            if sign and i and words[i - 1] in _NEGATIONS:
                sign = -sign
            score += sign
        return Sentiment.POSITIVE if score > 0 else Sentiment.NEGATIVE if score < 0 else Sentiment.NEUTRAL
