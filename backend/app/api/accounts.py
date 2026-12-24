from __future__ import annotations

from fastapi import APIRouter, status

from ..errors import Forbidden, NotFound
from ..models.common import Page
from ..models.entities import Account, AccountIn, AccountPatch, Tour
from ..models.enums import ReviewTarget, Role, TourStatus
from ..services.base import has_role
from .deps import Actor, C, Desk, MaybeActor, Paging

router = APIRouter(tags=["accounts"])


@router.post("/accounts", response_model=Account, status_code=status.HTTP_201_CREATED,
             summary="Register. Visitors register themselves; creating other roles needs an ADMIN.")
def create_account(body: AccountIn, c: C, actor: MaybeActor):
    return c.accounts.create(body, actor)


@router.get("/accounts", response_model=Page[Account], summary="List accounts (desk)")
def list_accounts(c: C, actor: Desk, page: Paging, role: Role | None = None):
    return c.accounts.list(role, page.limit, page.offset)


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


# ---- public guide profiles (no email)
def _guide(c, g: Account) -> dict:
    d = g.model_dump(mode="json", include={"id", "name", "bio", "photos", "languages", "expertise_site_ids", "services"})
    d["rating"] = c.reviews.summary(ReviewTarget.GUIDE, g.id)
    return d


@router.get("/guides", tags=["guides"], summary="Public guide profiles, optionally those covering one site (search them with GET /search/guides)")
def list_guides(c: C, page: Paging, site_id: str | None = None) -> Page[dict]:
    p = c.accounts.guides(site_id, page.limit, page.offset)
    return Page(items=[_guide(c, g) for g in p.items], limit=p.limit, offset=p.offset, next_offset=p.next_offset)


@router.get("/guides/{id}", tags=["guides"])
def get_guide(id: str, c: C):
    g = c.accounts.get(id)
    if g.role != Role.GUIDE:
        raise NotFound("Guide not found")
    return _guide(c, g)


@router.get("/guides/{id}/tours", tags=["guides"], response_model=Page[Tour],
            summary="Tours a guide supervises (SCHEDULED, RUNNING) or supervised (COMPLETED). Leave `status` out for all of them.")
def guide_tours(id: str, c: C, page: Paging, status: TourStatus | None = None):
    guide = c.accounts.get(id)
    if guide.role != Role.GUIDE:
        raise NotFound("Guide not found")
    return c.tours.list(guide_id=id, status=status, limit=page.limit, offset=page.offset)
