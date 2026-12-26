"""What every repository of referable documents shares."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Referable(ABC):
    """Documents that other documents embed a copy of carry `referenced_at` (see services/references.py)."""

    @abstractmethod
    def add_reference(self, id: str, path: str) -> None:
        """ATOMIC array-union: add `path` ("tours/tour_1") to the document's `referenced_at` if missing. Quietly do nothing for an unknown id."""
