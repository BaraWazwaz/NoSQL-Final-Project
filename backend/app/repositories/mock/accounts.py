"""Accounts of every role, in memory."""

from __future__ import annotations

from ...tracing import traced
from ...models.entities import Account, Guide
from .. import abstract
from .store import InMemoryCollection, copies


@traced
class MockAccountRepository(InMemoryCollection[Account], abstract.AccountRepository):
    def ping(self):
        return "in-memory mock"

    def get_by_email(self, email):
        return next((a.model_copy(deep=True) for a in self.rows.values() if a.email == email), None)

    def list_by_role(self, role):
        return copies([a for a in self.all() if role is None or a.role == role])

    def list_guides(self, site_id):
        guides = [a for a in self.all() if isinstance(a, Guide)]
        if site_id:
            guides = [guide for guide in guides if any(site.id == site_id for site in guide.expertise)]
        return copies(guides)
