"""Accounts of every role in Firestore."""

from __future__ import annotations

from typing import cast

from ...tracing import traced
from ...models.entities import Account, Guide, account_adapter
from ...models.enums import Role
from .. import abstract
from .documents import FirestoreCollection


@traced
class FirestoreAccountRepository(FirestoreCollection[Account], abstract.AccountRepository):
    name, adapter = "accounts", account_adapter

    def to_stored_document(self, entity):
        return super().to_stored_document(entity) | (
            {"site_ids": [s.id for s in entity.expertise]} if isinstance(entity, Guide) else {}
        )

    def ping(self):
        """Reads one document: the accounts stand for the whole Firestore database."""
        self.find_documents(limit=1)
        return f"Firestore project {self.client.project}"

    def get_by_email(self, email):
        return next(iter(self.find_documents(("email", "==", email), limit=1)), None)

    def list_by_role(self, role):
        return self.find_documents(("role", "==", role))

    def list_guides(self, site_id):
        guides = self.find_documents(("role", "==", Role.GUIDE), ("site_ids", "array_contains", site_id))
        return cast(list[Guide], guides)
