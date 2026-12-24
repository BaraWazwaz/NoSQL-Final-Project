"""Search controller: the contract for ChromaDB + embeddings (Khalid).

One vector collection per `SearchKind`; a query always targets exactly one kind.
Documents are bilingual; `text` maps a language code to text ({"ar": ..., "en": ...}).
Embedding both (or using a multilingual model) is Khalid's call.
"""
from __future__ import annotations

from abc import abstractmethod

from pydantic import BaseModel, Field

from ..models.enums import SearchKind, Sentiment
from .base import Controller


class SearchDocument(BaseModel):
    id: str
    kind: SearchKind
    text: dict[str, str]
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict)


class SearchHit(BaseModel):
    id: str
    kind: SearchKind
    score: float = Field(description="Higher is more relevant, 0..1 where possible")
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict)


class SearchController(Controller):
    name = "search"

    @abstractmethod
    def index(self, documents: list[SearchDocument]) -> None:
        """Upsert by (kind, id)."""

    @abstractmethod
    def delete(self, kind: SearchKind, id: str) -> None: ...

    @abstractmethod
    def search(self, query: str, kind: SearchKind, limit: int = 10) -> list[SearchHit]:
        """Semantic search in either language inside one kind, best first."""

    @abstractmethod
    def similar(self, kind: SearchKind, id: str, limit: int = 5) -> list[SearchHit]:
        """Documents of the same kind closest to an indexed document, excluding itself."""

    @abstractmethod
    def sentiment(self, text: str) -> Sentiment:
        """Deduce POSITIVE / NEUTRAL / NEGATIVE from the content of a review (Arabic or English),
        using embeddings (e.g. nearest of a few anchor sentences per class), not keywords."""
