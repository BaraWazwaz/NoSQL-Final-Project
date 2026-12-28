from __future__ import annotations

from typing import cast

from ..tracing import traced
from ..errors import Conflict, Forbidden, Invalid, NotFound
from ..models.entities import Account, Guide, GuideRef, Visitor
from ..models.inputs import ProfilePatch
from .context import ServiceContext
from .helpers import actor_has_role, new_entity_id
from ..models.summaries import AccountRef
from .references import References, account_ref, guide_ref, site_ref
from ..models.enums import Role


@traced
class AccountService:
    def __init__(self, context: ServiceContext, references: References):
        self.context, self.repositories, self.references = context, context.repositories, references

    def _expertise(self, site_ids: list[str]):
        sites = self.repositories.sites.get_many_by_ids(list(dict.fromkeys(site_ids)))
        if len(sites) != len(set(site_ids)):
            raise Invalid("Unknown site in expertise_site_ids")
        return [site_ref(s) for s in sites]

    def create(self, account: Account, actor: Account | None, expertise_site_ids: list[str] | None = None) -> Account:
        """Visitors sign themselves up; every other type is created by an ADMIN."""
        if account.role != Role.VISITOR and not actor_has_role(actor, Role.ADMIN):
            raise Forbidden("Only an admin can create this type of account")
        if self.repositories.accounts.get_by_email(account.email):
            raise Conflict("An account with this email already exists")
        account.id = new_entity_id("acc")
        if isinstance(account, Guide):
            account.expertise = self._expertise(expertise_site_ids or [])
        self.repositories.accounts.insert_or_replace(account)
        self.references.register("accounts", account)
        return account

    def list_accounts(self, role: Role | None) -> list[AccountRef]:
        return [account_ref(a) for a in self.repositories.accounts.list_by_role(role)]

    def list_guides(self, site_id: str | None) -> list[GuideRef]:
        return [guide_ref(g) for g in self.repositories.accounts.list_guides(site_id)]

    def get(self, id: str) -> Account:
        if (a := self.repositories.accounts.get(id)) is None:
            raise NotFound(f"Account '{id}' not found")
        return a

    def guide(self, id: str) -> Guide:
        if not isinstance(g := self.get(id), Guide):
            raise NotFound("Guide not found")
        return g

    def patch(self, id: str, patch: ProfilePatch, actor: Account) -> Account:
        if actor.id != id and not actor_has_role(actor, Role.ADMIN):
            raise Forbidden("You can only edit your own profile")
        account = self.get(id)
        changes = {k: v for k, v in patch if v is not None and k != "expertise_site_ids"}
        if patch.expertise_site_ids is not None:
            changes["expertise"] = self._expertise(patch.expertise_site_ids)
        if unknown := [k for k in changes if k not in type(account).model_fields]:
            raise Invalid(f"A {account.role} account has no field: {', '.join(unknown)}")
        updated = cast(
            Account,
            self.repositories.accounts.update_atomically(
                id, lambda stored: stored.model_copy(update=changes) if stored else None
            ),
        )
        if isinstance(updated, (Visitor, Guide)):
            self.references.propagate("accounts", updated)
            self.references.register("accounts", updated)
        return updated
