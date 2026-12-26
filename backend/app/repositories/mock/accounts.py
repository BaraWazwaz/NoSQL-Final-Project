"""Accounts of every role, in memory."""

from __future__ import annotations

from ...tracing import traced
from ...models.entities import Account, Guide
from .. import abstract
from .store import InMemoryCollection, page


@traced
class MockAccountRepository(InMemoryCollection[Account], abstract.AccountRepository):
    def get_by_email(self, email):
        return next((a.model_copy(deep=True) for a in self.rows.values() if a.email == email), None)

    def list_page(self, role, limit, offset):
        return page([a for a in self.all() if role is None or a.role == role], limit, offset)

    def list_guides(self, site_id, name, limit, offset):
        guides = [
            a
            for a in self.all()
            if isinstance(a, Guide)
            and (not site_id or any(s.id == site_id for s in a.expertise))
            and (not name or a.name.contains(name))
        ]
        return page(guides, limit, offset)
