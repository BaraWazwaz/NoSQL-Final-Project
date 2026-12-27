"""The ChromaDB adapter: semantic search, recommendations (a search for the visitor's interests) and review sentiment (see sentiment.py).

One collection for sites and one for guesthouses, one vector per place. The vectors come from a small multilingual model that runs inside the
backend, because Chroma's own default model only understands English. Arabic and English texts with the same meaning get similar vectors.
"""

from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from functools import cache
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

from ..tracing import traced
from ..errors import RepositoryUnavailable
from ..models.enums import SearchKind
from . import abstract
from .sentiment import sentiment_score

log = logging.getLogger(__name__)

MODEL = (
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # 384 numbers per text; about 240 MB, downloaded once
)
MIN_SIMILARITY = (
    0.2  # Chroma always returns the nearest places, however far; below this they have nothing to do with the question
)
WORD_BONUS = (
    0.2  # added when a place contains every word of the question: the model alone can miss names and short words
)
CANDIDATES = 500  # how many of the nearest places are compared word by word


@cache
def load_embedding_model() -> TextEmbedding:
    return TextEmbedding(MODEL, cache_dir=str(Path.home() / ".cache" / "fastembed"))


def normalized(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def embed(texts: list[str]) -> np.ndarray:
    """One row of length 1 per text, so a dot product is the cosine similarity."""
    return normalized(np.array(list(load_embedding_model().embed(texts))))


def significant_words(text: str) -> set[str]:
    """Words without the differences people ignore when typing Arabic: vowel marks, forms of alef, final teh marbuta, "the"."""
    text = re.sub("[أإآ]", "ا", re.sub("[\u064b-\u0652]", "", text.lower())).replace("ة", "ه")
    return {re.sub("^(وال|بال|لل|ال)", "", word) for word in re.findall(r"\w+", text) if len(word) > 2}


@traced
class ChromaSearchRepository(abstract.SearchRepository):
    """Finds sites and guesthouses by meaning. Each place is stored in ChromaDB as one vector computed here, and a question is
    answered with the places whose vectors are nearest to the question's. It talks to the Chroma server with plain HTTP."""

    def __init__(self, host: str, port: int, prefix: str = "") -> None:
        """`prefix` is put before the collection names, so tests can use collections of their own."""
        self.url = f"http://{host}:{port}/api/v2/tenants/default_tenant/databases/default_database/collections"
        self.prefix = prefix

    def ping(self):
        """Chroma's heartbeat route."""
        base = self.url.split("/tenants")[0]
        try:
            with urllib.request.urlopen(base + "/heartbeat", timeout=5):
                pass
        except OSError as error:
            raise RepositoryUnavailable("ChromaDB is unreachable") from error
        return f"ChromaDB at {base.split('/api')[0]}"

    def post_json(self, path: str, body: dict) -> dict:
        """Send one JSON request to the Chroma server and return its JSON answer. Any failure becomes RepositoryUnavailable (the API answers 503)."""
        request = urllib.request.Request(
            self.url + path, json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return json.load(response)
        except (OSError, urllib.error.HTTPError) as error:  # unreachable, timed out or refused
            log.warning("ChromaDB: %s", error)
            raise RepositoryUnavailable("ChromaDB is unreachable") from error

    def prepare(self):
        """Creates both collections (cosine distance) so that the first request does not have to."""
        for kind in SearchKind:
            self.collection(kind)

    def collection(self, kind: SearchKind) -> str:
        """The path of the collection of this kind (it is created on first use), e.g. `/<id>`."""
        found = self.post_json(
            "",
            {
                "name": f"{self.prefix}{kind.lower()}s",
                "get_or_create": True,
                "configuration": {"hnsw": {"space": "cosine"}},
            },
        )
        return "/" + found["id"]

    def index(self, kind, id, text):
        """InMemoryCollection or replace the vector of a place; `text` has one entry per language and the vector lies between them."""
        vector = normalized(embed(list(text.values())).mean(axis=0))
        self.post_json(
            self.collection(kind) + "/upsert",
            {"ids": [id], "embeddings": [vector.tolist()], "documents": ["\n".join(text.values())]},
        )

    def delete(self, kind, id):
        """Remove a place from the index, e.g. when it is deleted."""
        self.post_json(self.collection(kind) + "/delete", {"ids": [id]})

    def search(self, kind, query, limit):
        """The ids of the places that best match `query`, best first, the first `limit`. Ranked by meaning, plus a bonus for the share of
        the question's words that the place really contains."""
        asked = significant_words(query)
        found = self.post_json(
            self.collection(kind) + "/query",
            {
                "query_embeddings": [embed([query])[0].tolist()],
                "n_results": CANDIDATES,
                "include": ["distances", "documents"],
            },
        )
        scores = {
            id: 1 - distance + WORD_BONUS * len(asked & significant_words(text)) / max(len(asked), 1)
            for id, distance, text in zip(found["ids"][0], found["distances"][0], found["documents"][0])
        }
        return sorted((id for id in scores if scores[id] >= MIN_SIMILARITY), key=lambda id: -scores[id])[:limit]

    def sentiment(self, text):
        """-1 to +1, from the model in sentiment.py; it does not need ChromaDB, so reviews work while Chroma is down."""
        return sentiment_score(text)
