"""Accounts of every role."""

from __future__ import annotations

from abc import abstractmethod

from ...models.entities import Account, Guide
from ...models.enums import Role
from .base import Referable
from .health import Pingable


class AccountRepository(Referable, Pingable):
    """Firestore: `accounts`, one polymorphic collection (the `role` field tells the shape; see `account_adapter`)."""

    @abstractmethod
    def get(self, id: str) -> Account | None: ...

    @abstractmethod
    def get_by_email(self, email: str) -> Account | None:
        """Exact match."""

    @abstractmethod
    def insert_or_replace(self, account: Account, /) -> None:
        """Insert or replace."""

    @abstractmethod
    def list_by_role(self, role: Role | None) -> list[Account]:
        """Every account of this role, or of every role when `role` is None."""

    @abstractmethod
    def list_guides(self, site_id: str | None) -> list[Guide]:
        """Guides whose `expertise` contains this site; every guide when `site_id` is None."""
