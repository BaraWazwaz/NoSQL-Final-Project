from __future__ import annotations

from ..controllers.document_store import Filter
from ..errors import Forbidden, Invalid, Conflict
from ..models.entities import Account, AccountIn, AccountPatch
from ..models.enums import Role
from .base import Ctx, Repo, has_role, new_id


class AccountService:
    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        self.repo = Repo(ctx, "accounts", Account)

    def create(self, data: AccountIn, actor: Account | None) -> Account:
        # Visitors register themselves. Every other role is created by an ADMIN.
        if data.role != Role.VISITOR and not has_role(actor, Role.ADMIN):
            raise Forbidden("Only an ADMIN can create non-visitor accounts")
        if self.repo.query(Filter("email", "==", data.email), limit=1):
            raise Conflict("An account with this email already exists")
        if data.role == Role.GUIDE:
            self._check_sites(data.expertise_site_ids)
        elif data.expertise_site_ids:
            raise Invalid("Only guides have expertise_site_ids")
        account = Account(**data.model_dump(), id=new_id("acc"), metadata=self.ctx.new_metadata(actor.id if actor else None))
        return self.repo.save(account)

    def get(self, id: str) -> Account:
        return self.repo.get(id)

    def list(self, role: Role | None = None, site_id: str | None = None, limit: int = 100) -> list[Account]:
        filters = []
        if role:
            filters.append(Filter("role", "==", role.value))
        if site_id:
            filters.append(Filter("expertise_site_ids", "array-contains", site_id))
        return self.repo.query(*filters, limit=limit)

    def patch(self, id: str, patch: AccountPatch, actor: Account) -> Account:
        if actor.id != id and not has_role(actor, Role.ADMIN):
            raise Forbidden("You can only edit your own profile")
        account = self.repo.get(id)
        changes = patch.model_dump(exclude_unset=True)
        if "expertise_site_ids" in changes:
            if account.role != Role.GUIDE:
                raise Invalid("Only guides have expertise_site_ids")
            self._check_sites(changes["expertise_site_ids"])
        updated = account.model_copy(update=changes)
        updated = Account.model_validate(updated.model_dump())
        return self.repo.save(self.ctx.touched(updated))

    def _check_sites(self, ids: list[str]) -> None:
        for sid in ids:
            if not self.ctx.store.get("sites", sid):
                raise Invalid(f"Unknown site '{sid}'")
