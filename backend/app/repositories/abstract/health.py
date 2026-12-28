"""Asking a database whether it answers."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Pingable(ABC):
    @abstractmethod
    def ping(self) -> str:
        """Talk to the database once and return a short description of what answered ("in-memory mock" for a mock). Raises
        RepositoryUnavailable when it does not answer. Used by the admin health routes."""
