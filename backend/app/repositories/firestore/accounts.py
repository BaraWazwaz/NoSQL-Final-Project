"""Accounts of every role in Firestore."""

from __future__ import annotations

from typing import cast

from ...tracing import traced
from ...models.entities import Account, Guide, account_adapter
from ...models.enums import Role
from .. import abstract
from ..paging import slice_page
from .documents import FirestoreCollection


@traced
class FirestoreAccountRepository(FirestoreCollection[Account], abstract.AccountRepository):
    name, adapter = "accounts", account_adapter

    def to_stored_document(self, entity):
        return super().to_stored_document(entity) | (
            {"site_ids": [s.id for s in entity.expertise]} if isinstance(entity, Guide) else {}
        )

    def get_by_email(self, email):
        return next(iter(self.find_documents(("email", "==", email), limit=1)), None)

    def list_page(self, role, limit, offset):
        return slice_page(self.find_documents(("role", "==", role)), limit, offset)

    def list_guides(self, site_id, name, limit, offset):
        guides = self.find_documents(("role", "==", Role.GUIDE), ("site_ids", "array_contains", site_id or None))
        if name:
            guides = [guide for guide in guides if guide.name.contains(name)]
        return slice_page(cast(list[Guide], guides), limit, offset)
