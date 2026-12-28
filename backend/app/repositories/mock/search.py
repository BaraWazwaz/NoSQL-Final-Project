"""Search by word overlap and sentiment by a small word list: stand-ins for ChromaDB."""

from __future__ import annotations

import re

from ...tracing import traced
from .. import abstract


GOOD = {
    "wonderful",
    "beautiful",
    "loved",
    "worth",
    "stunning",
    "warm",
    "great",
    "amazing",
    "good",
    "excellent",
    "rich",
    "recommend",
    "perfect",
    "lovely",
    "ممتاز",
    "رائعة",
    "رائع",
    "أجمل",
    "أنصح",
    "شغف",
    "بشغف",
    "ساحر",
    "جميل",
    "جيد",
    "مميز",
    "عظيم",
}


BAD = {
    "terrible",
    "awful",
    "worst",
    "crowded",
    "late",
    "thin",
    "rushed",
    "bad",
    "dirty",
    "rude",
    "boring",
    "disappointing",
    "poor",
    "expensive",
    "مزدحم",
    "مزدحما",
    "تأخر",
    "سيئ",
    "قصيرا",
    "مخيب",
    "غالي",
    "كافية",
}


NOT = {"not", "never", "no", "لم", "ليس", "غير"}


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


@traced
class MockSearchRepository(abstract.SearchRepository):
    """Shared words instead of embeddings, and a small word list instead of an embedding model."""

    def ping(self):
        return "in-memory mock"

    def __init__(self) -> None:
        self.docs: dict[tuple[str, str], set[str]] = {}

    def index(self, kind, id, text):
        self.docs[(kind, id)] = set(words(" ".join(text.values())))

    def delete(self, kind, id):
        self.docs.pop((kind, id), None)

    def search(self, kind, query, limit):
        wanted = set(words(query))
        hits = sorted(
            ((len(wanted & found), id) for (k, id), found in self.docs.items() if k == kind and wanted & found),
            key=lambda h: (-h[0], h[1]),
        )
        return [id for _, id in hits[:limit]]

    def sentiment(self, text):
        ws, score = words(text), 0
        for i, w in enumerate(ws):
            sign = (w in GOOD) - (w in BAD)
            score += -sign if i and ws[i - 1] in NOT else sign
        return max(-1.0, min(1.0, score / 2))
