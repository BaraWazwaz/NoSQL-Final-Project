"""What the admin's System page shows: the last call to each database and the cache's hits and misses.
Kept in memory, so a restart starts from zero. Repository calls are noted by `@traced` (see tracing.py)."""

from __future__ import annotations

import time
from contextvars import ContextVar

DATABASES = ("firestore", "redis", "influxdb", "chromadb")
calls: dict[str, tuple[float, str, float, bool] | None] = {name: None for name in DATABASES}
cache = {"hits": 0, "misses": 0}
quiet: ContextVar[bool] = ContextVar(
    "quiet", default=False
)  # true while a /health request runs: the System page must not fill itself
NOT_REQUESTS = {
    "from_stored_document",
    "to_stored_document",
    "where",
}  # building and converting, no call to the database


def database_of(module: str) -> str | None:
    """The database a repository module talks to, or None for the mock and other classes."""
    for part, database in (
        ("firestore", "firestore"),
        ("redis", "redis"),
        ("influx", "influxdb"),
        ("chroma", "chromadb"),
    ):
        if part in module:
            return database
    return None


def note(database: str, what: str, started: float, ok: bool) -> None:
    """One finished call; `started` is a time.perf_counter() reading."""
    calls[database] = (time.time(), what, (time.perf_counter() - started) * 1000, ok)


def snapshot() -> dict[str, tuple[float, str, float, bool] | None]:
    """The last call of each database (time, what, milliseconds, whether it worked), or None when there was none since the start."""
    return dict(calls)
