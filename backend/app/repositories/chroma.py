"""The ChromaDB adapter: semantic search, recommendations (a search for the visitor's interests) and review sentiment.

One collection for sites and one for guesthouses, one vector per place. The vectors come from a small multilingual model that runs inside the
backend, because Chroma's own default model only understands English. Arabic and English texts with the same meaning get similar vectors.
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from functools import cache
from pathlib import Path

import chromadb
import httpx
import numpy as np
from chromadb.errors import ChromaError
from fastembed import TextEmbedding

from ..errors import RepositoryUnavailable
from ..models.enums import SearchKind
from . import abstract as A

log = logging.getLogger(__name__)

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # 384 numbers per text; about 240 MB, downloaded once
MIN_SIMILARITY = 0.2  # Chroma always returns the nearest places, however far; below this they have nothing to do with the question

POSITIVE = ("This was wonderful, I loved it", "Excellent experience, highly recommended", "كانت تجربة رائعة وأنصح بها", "مكان جميل ومميز")
NEGATIVE = ("This was terrible, I hated it", "Bad experience, disappointing, not worth it", "كانت تجربة سيئة ولا أنصح بها", "مكان مزدحم ومخيب للآمال")


@cache
def model() -> TextEmbedding:
    return TextEmbedding(MODEL, cache_dir=str(Path.home() / ".cache" / "fastembed"))


def unit(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def embed(texts: list[str]) -> np.ndarray:
    """One row of length 1 per text, so a dot product is the cosine similarity."""
    return unit(np.array(list(model().embed(texts))))


@cache
def mood() -> np.ndarray:
    """Points from negative to positive reviews."""
    return embed(list(POSITIVE)).mean(axis=0) - embed(list(NEGATIVE)).mean(axis=0)


@contextmanager
def chroma_errors():
    try:
        yield
    except (httpx.TransportError, ValueError, ChromaError) as error:  # the client reports a server it cannot reach as a ValueError
        log.warning("ChromaDB: %s", error)
        raise RepositoryUnavailable("ChromaDB is unreachable") from error


class ChromaSearchRepository(A.SearchRepository):
    def __init__(self, host: str, port: int, prefix: str = "") -> None:
        self.host, self.port, self.prefix = host, port, prefix
        self.client = None

    def collection(self, kind: SearchKind):
        """Connects on first use: the rest of the site works while Chroma is down."""
        if self.client is None:
            self.client = chromadb.HttpClient(host=self.host, port=self.port)
        return self.client.get_or_create_collection(f"{self.prefix}{kind.lower()}s", embedding_function=None, configuration={"hnsw": {"space": "cosine"}})

    def index(self, kind, id, text):
        vector = unit(embed(list(text.values())).mean(axis=0))  # between the Arabic and the English text
        with chroma_errors():
            self.collection(kind).upsert(ids=[id], embeddings=[vector.tolist()], documents=["\n".join(text.values())])

    def delete(self, kind, id):
        with chroma_errors():
            self.collection(kind).delete(ids=[id])

    def search(self, kind, query, limit, offset):
        vector = embed([query])[0].tolist()
        with chroma_errors():
            found = self.collection(kind).query(query_embeddings=[vector], n_results=offset + limit, include=["distances"])
        near = [id for id, distance in zip(found["ids"][0], found["distances"][0]) if 1 - distance >= MIN_SIMILARITY]
        return near[offset:]

    def sentiment(self, text):
        return float(np.clip(embed([text])[0] @ mood(), -1, 1))
