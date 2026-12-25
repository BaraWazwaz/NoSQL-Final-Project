from __future__ import annotations

from ..errors import Conflict, Forbidden, Invalid, NotFound
from ..models.entities import Account, AccountIn, AccountPatch
from ..models.enums import Role
from .base import Ctx, has_role, new_id


class AccountService:
    def __init__(self, ctx: Ctx):
        self.ctx, self.r = ctx, ctx.r

    def create(self, data: AccountIn, actor: Account | None) -> Account:
        """Visitors register themselves; every other role is created by an ADMIN."""
        if data.role != Role.VISITOR and not has_role(actor, Role.ADMIN):
            raise Forbidden("Only an ADMIN can create non-visitor accounts")
        if self.r.accounts.get_by_email(data.email):
            raise Conflict("An account with this email already exists")
        self._check_expertise(data.role, data.expertise_site_ids)
        account = Account(**data.model_dump(), id=new_id("acc"))
        self.r.accounts.save(account)
        return account

    def get(self, id: str) -> Account:
        if (a := self.r.accounts.get(id)) is None:
            raise NotFound(f"Account '{id}' not found")
        return a

    def guide(self, id: str) -> Account:
        g = self.get(id)
        if g.role != Role.GUIDE:
            raise NotFound("Guide not found")
        return g

    def patch(self, id: str, patch: AccountPatch, actor: Account) -> Account:
        if actor.id != id and not has_role(actor, Role.ADMIN):
            raise Forbidden("You can only edit your own profile")
        account = self.get(id)
        changes = patch.model_dump(exclude_unset=True)
        self._check_expertise(account.role, changes.get("expertise_site_ids", []))
        updated = Account.model_validate({**account.model_dump(), **changes})
        self.r.accounts.save(updated)
        return updated

    def _check_expertise(self, role: Role, site_ids: list[str]) -> None:
        if site_ids and role != Role.GUIDE:
            raise Invalid("Only guides have expertise_site_ids")
        if len(self.r.sites.get_many(site_ids)) != len(set(site_ids)):
            raise Invalid("Unknown site in expertise_site_ids")
