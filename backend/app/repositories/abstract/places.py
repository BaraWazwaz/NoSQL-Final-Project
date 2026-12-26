"""Sites and guesthouses (they answer the same queries)."""

from __future__ import annotations

from abc import abstractmethod
from datetime import datetime

from ...models.common import Lang
from ...models.entities import GuestHouse, Site
from .base import Referable


class SiteRepository(Referable):
    """Firestore: `sites`."""

    @abstractmethod
    def get(self, id: str) -> Site | None: ...

    @abstractmethod
    def get_many_by_ids(self, ids: list[str]) -> list[Site]:
        """In the order asked; unknown ids are skipped."""

    @abstractmethod
    def insert_or_replace(self, site: Site, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list_page(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> list[Site]:
        """`city` is a case-insensitive "contains" on the city text. `sort_name_in` sorts by the name in that language; None: by id."""


class GuestHouseRepository(Referable):
    """Firestore: `guesthouses`, rooms embedded."""

    @abstractmethod
    def get(self, id: str) -> GuestHouse | None: ...

    @abstractmethod
    def get_many_by_ids(self, ids: list[str]) -> list[GuestHouse]: ...

    @abstractmethod
    def insert_or_replace(self, guesthouse: GuestHouse, /) -> None: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...

    @abstractmethod
    def list_page(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> list[GuestHouse]:
        """Same as the site list."""

    @abstractmethod
    def take_dates(self, id: str, room_id: str, dates: list[datetime]) -> None:
        """ATOMIC (one transaction): remove `dates` from the room's `available_dates`.
        Raise CapacityExceeded if any of them is no longer there, NotFound for an unknown guesthouse or room."""

    @abstractmethod
    def release_dates(self, id: str, room_id: str, dates: list[datetime]) -> None:
        """ATOMIC: add `dates` back (no duplicates). Quietly do nothing if the room is gone."""
