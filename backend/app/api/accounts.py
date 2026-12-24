from __future__ import annotations

from fastapi import APIRouter, status

from ..errors import Forbidden
from ..models.entities import Account, AccountIn, AccountPatch
from ..models.enums import ReviewTarget, Role
from ..services.base import has_role
from .deps import Actor, C, Desk, MaybeActor

router = APIRouter(tags=["accounts"])


@router.post("/accounts", response_model=Account, status_code=status.HTTP_201_CREATED,
             summary="Register. Visitors register themselves; creating other roles needs an ADMIN.")
def create_account(body: AccountIn, c: C, actor: MaybeActor):
    return c.accounts.create(body, actor)


@router.get("/accounts", response_model=list[Account], summary="List accounts (desk)")
def list_accounts(c: C, actor: Desk, role: Role | None = None, limit: int = 100):
    return c.accounts.list(role=role, limit=limit)


@router.get("/accounts/me", response_model=Account)
def me(actor: Actor):
    return actor


@router.get("/accounts/{id}", response_model=Account)
def get_account(id: str, c: C, actor: Actor):
    if id != actor.id and not has_role(actor, Role.DESK):
        raise Forbidden("Not your account")
    return c.accounts.get(id)


@router.patch("/accounts/{id}", response_model=Account)
def patch_account(id: str, body: AccountPatch, c: C, actor: Actor):
    return c.accounts.patch(id, body, actor)


# Public guide profiles (no email)
def _guide(c, g: Account) -> dict:
    d = g.model_dump(mode="json", include={"id", "name", "bio", "photos", "languages", "expertise_site_ids", "services"})
    d["rating"] = c.reviews.summary(ReviewTarget.GUIDE, g.id)
    return d


@router.get("/guides", tags=["guides"], summary="Public guide profiles, optionally those covering one site")
def list_guides(c: C, site_id: str | None = None):
    return [_guide(c, g) for g in c.accounts.list(role=Role.GUIDE, site_id=site_id)]


@router.get("/guides/{id}", tags=["guides"])
def get_guide(id: str, c: C):
    g = c.accounts.get(id)
    if g.role != Role.GUIDE:
        from ..errors import NotFound
        raise NotFound("Guide not found")
    return _guide(c, g)
