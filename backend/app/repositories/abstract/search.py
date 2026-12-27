"""Semantic search over sites and guesthouses, and review sentiment."""

from __future__ import annotations

from abc import abstractmethod

from .health import Pingable

from ...models.enums import SearchKind


class SearchRepository(Pingable):
    """ChromaDB + embeddings: one collection for sites, one for guesthouses; the text is the bilingual name, description, city and services."""

    def prepare(self) -> None:
        """Called once at startup: create whatever the store needs before the first request. Nothing by default."""

    @abstractmethod
    def index(self, kind: SearchKind, id: str, text: dict[str, str]) -> None:
        """Upsert. `text` maps "ar"/"en" to text."""

    @abstractmethod
    def delete(self, kind: SearchKind, id: str) -> None: ...

    @abstractmethod
    def search(self, kind: SearchKind, query: str, limit: int) -> list[str]:
        """Ids of the closest documents of one kind, best first; Arabic and English queries must both work."""

    @abstractmethod
    def sentiment(self, text: str) -> float:
        """Score a review's content from -1 (very negative) to +1 (very positive) with a pretrained model.
        The service turns the score into a label."""
