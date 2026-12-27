"""The storage every in-memory collection shares: a dict of entities and one lock."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Generic, TypeVar

from ...tracing import traced
from ...models.common import Entity


T = TypeVar("T", bound=Entity)


lock = threading.Lock()  # the atomic operations (seats, room dates, booking transitions) must not interleave


def copies(rows: list[T]) -> list[T]:
    return [row.model_copy(deep=True) for row in rows]


@traced
class InMemoryCollection(Generic[T]):
    """id -> entity. Copies go in and out so callers cannot change stored data by accident."""

    def __init__(self) -> None:
        self.rows: dict[str, T] = {}

    def get(self, id: str) -> T | None:
        row = self.rows.get(id)
        return row.model_copy(deep=True) if row else None

    def get_many_by_ids(self, ids: list[str]) -> list[T]:
        return [self.rows[i].model_copy(deep=True) for i in ids if i in self.rows]

    def insert_or_replace(self, entity: T, /) -> None:
        self.rows[entity.id] = entity.model_copy(deep=True)

    def update_atomically(self, id: str, edit: Callable[[T | None], T | None]) -> T | None:
        with lock:
            changed = edit(self.get(id))
            if changed is not None:
                self.insert_or_replace(changed)
            return changed

    def delete(self, id: str) -> None:
        self.rows.pop(id, None)

    def all(self) -> list[T]:
        return sorted(self.rows.values(), key=lambda r: r.id)

    def add_reference(self, id: str, path: str) -> None:
        with lock:
            doc = self.rows.get(id)
            paths: list[str] | None = getattr(doc, "referenced_at", None)
            if paths is not None and path not in paths:
                paths.append(path)
