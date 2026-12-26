"""The ChromaDB adapter: semantic search, recommendations (a search for the visitor's interests) and review sentiment (see sentiment.py).

One collection for sites and one for guesthouses, one vector per place. The vectors come from a small multilingual model that runs inside the
backend, because Chroma's own default model only understands English. Arabic and English texts with the same meaning get similar vectors.
"""
from __future__ import annotations

import logging
import re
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
from .sentiment import score

log = logging.getLogger(__name__)

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # 384 numbers per text; about 240 MB, downloaded once
MIN_SIMILARITY = 0.2  # Chroma always returns the nearest places, however far; below this they have nothing to do with the question
WORD_BONUS = 0.2  # added when a place contains every word of the question: the model alone can miss names and short words
CANDIDATES = 500  # how many of the nearest places are compared word by word


@cache
def model() -> TextEmbedding:
    return TextEmbedding(MODEL, cache_dir=str(Path.home() / ".cache" / "fastembed"))


def unit(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def embed(texts: list[str]) -> np.ndarray:
    """One row of length 1 per text, so a dot product is the cosine similarity."""
    return unit(np.array(list(model().embed(texts))))


def words(text: str) -> set[str]:
    """Words without the differences people ignore when typing Arabic: vowel marks, forms of alef, final teh marbuta, "the"."""
    text = re.sub("[أإآ]", "ا", re.sub("[\u064b-\u0652]", "", text.lower())).replace("ة", "ه")
    return {re.sub("^(وال|بال|لل|ال)", "", word) for word in re.findall(r"\w+", text) if len(word) > 2}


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
        """By meaning, plus a bonus for the share of the question's words that the place really contains."""
        vector, asked = embed([query])[0].tolist(), words(query)
        with chroma_errors():
            found = self.collection(kind).query(query_embeddings=[vector], n_results=CANDIDATES, include=["distances", "documents"])
        scores = {id: 1 - distance + WORD_BONUS * len(asked & words(text)) / max(len(asked), 1)
                  for id, distance, text in zip(found["ids"][0], found["distances"][0], found["documents"][0])}
        return sorted((id for id in scores if scores[id] >= MIN_SIMILARITY), key=lambda id: -scores[id])[offset:offset + limit]

    def sentiment(self, text):
        return score(text)  # a model of its own: this works while Chroma is down
