from __future__ import annotations

from abc import ABC, abstractmethod


class Controller(ABC):
    """Every database controller can say whether its database is reachable."""

    name: str = "controller"

    @abstractmethod
    def ping(self) -> bool: ...

    def close(self) -> None:  # optional
        return None
