"""Accounts of every role in Firestore."""
from __future__ import annotations

from typing import cast

from ...models.entities import Account, Guide, account_adapter
from ...models.enums import Role
from .. import abstract as A
from .documents import Documents


class FirestoreAccountRepository(Documents[Account], A.AccountRepository):
    name, adapter = "accounts", account_adapter

    def dump(self, entity):
        return super().dump(entity) | ({"site_ids": [s.id for s in entity.expertise]} if isinstance(entity, Guide) else {})

    def get_by_email(self, email):
        return next(iter(self.find(("email", "==", email), limit=1)), None)

    def list(self, role, limit, offset):
        return self.find(("role", "==", role), limit=limit, offset=offset)

    def list_guides(self, site_id, name, limit, offset):
        guides = self.find(("role", "==", Role.GUIDE), ("site_ids", "array_contains", site_id or None), limit=limit, offset=offset,
                           keep=(lambda g: g.name.contains(name)) if name else None)
        return cast(list[Guide], guides)
