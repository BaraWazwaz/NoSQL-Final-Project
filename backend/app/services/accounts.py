from __future__ import annotations

from ..controllers.document_store import Filter
from ..errors import Conflict, Forbidden, Invalid
from ..models.common import Page
from ..models.entities import Account, AccountIn, AccountPatch
from ..models.enums import BookableType, BookingStatus, Role
from . import indexing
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
        account = self.repo.save(Account(**data.model_dump(), id=new_id("acc")))
        self.reindex(account)
        return account

    def get(self, id: str) -> Account:
        return self.repo.get(id)

    def list(self, role: Role | None, limit: int, offset: int) -> Page[Account]:
        filters = [Filter("role", "==", role.value)] if role else []
        return self.repo.page(*filters, limit=limit, offset=offset)

    def guides(self, site_id: str | None, limit: int, offset: int) -> Page[Account]:
        filters = [Filter("role", "==", Role.GUIDE.value)]
        if site_id:
            filters.append(Filter("expertise_site_ids", "array-contains", site_id))
        return self.repo.page(*filters, limit=limit, offset=offset)

    def patch(self, id: str, patch: AccountPatch, actor: Account) -> Account:
        if actor.id != id and not has_role(actor, Role.ADMIN):
            raise Forbidden("You can only edit your own profile")
        account = self.repo.get(id)
        changes = patch.model_dump(exclude_unset=True)
        if "expertise_site_ids" in changes:
            if account.role != Role.GUIDE:
                raise Invalid("Only guides have expertise_site_ids")
            self._check_sites(changes["expertise_site_ids"])
        updated = self.repo.save(Account.model_validate({**account.model_dump(), **changes}))
        self.reindex(updated)
        return updated

    def forget_site(self, site_id: str) -> None:
        """A site was deleted: guides stop listing it as expertise."""
        for g in self.repo.query(Filter("expertise_site_ids", "array-contains", site_id)):
            g.expertise_site_ids = [s for s in g.expertise_site_ids if s != site_id]
            self.repo.save(g)
            self.reindex(g)

    # ---- search index: guides are searchable; visitors are indexed (privately) for recommendations
    def visited_sites(self, account_id: str) -> list[str]:
        sites: list[str] = []
        for b in self.ctx.store.query("bookings", [Filter("account_id", "==", account_id), Filter("status", "==", BookingStatus.ATTENDED.value)]):
            if b["listing_type"] == BookableType.TOUR:
                tour = self.ctx.store.get("tours", b["listing_id"])
                sites += [s for s in (tour or {}).get("site_ids", []) if s not in sites]
        return sites

    def reindex(self, account: Account) -> None:
        if account.role == Role.GUIDE:
            self.ctx.index([indexing.guide_doc(account)])
        elif account.role == Role.VISITOR:
            self.ctx.index([indexing.visitor_doc(account, self.visited_sites(account.id))])

    def _check_sites(self, ids: list[str]) -> None:
        for sid in ids:
            if not self.ctx.store.get("sites", sid):
                raise Invalid(f"Unknown site '{sid}'")
