"""What every repository of referable documents shares."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any


class Editable(ABC):
    @abstractmethod
    def update_atomically(self, id: str, edit: Callable[[Any], Any]) -> Any:
        """ATOMIC read, edit, write: `edit` gets the stored document (None: unknown id) and returns what to store (None: nothing) or
        raises to give up. Returns what was stored. `edit` may run more than once, so it only computes. Use this and not get +
        insert_or_replace to edit a document that others change too: a booking takes its seat or nights at any moment, and
        insert_or_replace would write the old list back."""


class Referable(Editable):
    """Documents that other documents embed a copy of carry `referenced_at` (see services/references.py)."""

    @abstractmethod
    def add_reference(self, id: str, path: str) -> None:
        """ATOMIC array-union: add `path` ("tours/tour_1") to the document's `referenced_at` if missing. Quietly do nothing for an unknown id."""
