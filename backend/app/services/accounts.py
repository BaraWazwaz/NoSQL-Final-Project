from __future__ import annotations

from ..errors import Conflict, Forbidden, Invalid, NotFound
from ..models.entities import Account, Guide, Visitor
from ..models.inputs import ProfilePatch
from .base import Ctx, has_role, new_id
from .references import References, site_ref
from ..models.enums import Role


class AccountService:
    def __init__(self, ctx: Ctx, refs: References):
        self.ctx, self.r, self.refs = ctx, ctx.r, refs

    def _expertise(self, site_ids: list[str]):
        sites = self.r.sites.get_many(list(dict.fromkeys(site_ids)))
        if len(sites) != len(set(site_ids)):
            raise Invalid("Unknown site in expertise_site_ids")
        return [site_ref(s) for s in sites]

    def create(self, account: Account, actor: Account | None, expertise_site_ids: list[str] | None = None) -> Account:
        """Visitors sign themselves up; every other type is created by an ADMIN."""
        if account.role != Role.VISITOR and not has_role(actor, Role.ADMIN):
            raise Forbidden("Only an admin can create this type of account")
        if self.r.accounts.get_by_email(account.email):
            raise Conflict("An account with this email already exists")
        account.id = new_id("acc")
        if isinstance(account, Guide):
            account.expertise = self._expertise(expertise_site_ids or [])
        self.r.accounts.save(account)
        self.refs.register("accounts", account)
        return account

    def get(self, id: str) -> Account:
        if (a := self.r.accounts.get(id)) is None:
            raise NotFound(f"Account '{id}' not found")
        return a

    def guide(self, id: str) -> Guide:
        if not isinstance(g := self.get(id), Guide):
            raise NotFound("Guide not found")
        return g

    def patch(self, id: str, patch: ProfilePatch, actor: Account) -> Account:
        if actor.id != id and not has_role(actor, Role.ADMIN):
            raise Forbidden("You can only edit your own profile")
        account = self.get(id)
        changes = {k: v for k, v in patch if v is not None and k != "expertise_site_ids"}
        if patch.expertise_site_ids is not None:
            changes["expertise"] = self._expertise(patch.expertise_site_ids)
        if unknown := [k for k in changes if k not in type(account).model_fields]:
            raise Invalid(f"A {account.role} account has no field: {', '.join(unknown)}")
        updated = self.r.accounts.change(id, lambda stored: stored.model_copy(update=changes))
        if isinstance(updated, (Visitor, Guide)):
            self.refs.propagate("accounts", updated)
            self.refs.register("accounts", updated)
        self.ctx.invalidate()
        return updated
