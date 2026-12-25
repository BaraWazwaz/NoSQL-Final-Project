from __future__ import annotations

from fastapi import APIRouter, Header, status
from typing import Annotated

from ..models.common import Page
from ..models.entities import Account, AccountIn, AccountPatch
from ..models.enums import Role
from ..services.base import page_of
from .deps import Actor, C, Desk, Paging

router = APIRouter(tags=["accounts"])


@router.post("/accounts", response_model=Account, status_code=status.HTTP_201_CREATED,
             summary="Register. Anyone may create a VISITOR; other roles need an ADMIN's X-Account-Id")
def create_account(body: AccountIn, c: C, x_account_id: Annotated[str | None, Header()] = None):
    actor = c.ctx.r.accounts.get(x_account_id) if x_account_id else None
    return c.accounts.create(body, actor)


@router.get("/accounts/me", response_model=Account)
def me(actor: Actor):
    return actor


@router.get("/accounts", response_model=Page[Account], summary="Desk: list accounts, optionally by role")
def list_accounts(c: C, _: Desk, page: Paging, role: Role | None = None):
    return page_of(lambda n, o: c.ctx.r.accounts.list(role, n, o), page.limit, page.offset)


@router.patch("/accounts/{id}", response_model=Account, summary="Edit your own profile (guides: also their expertise_site_ids)")
def patch_account(id: str, body: AccountPatch, c: C, actor: Actor):
    return c.accounts.patch(id, body, actor)


@router.get("/guides", response_model=Page[Account], summary="Guides, optionally filtered by `name` or by a site they know")
def list_guides(c: C, _: Actor, page: Paging, name: str | None = None, site_id: str | None = None):
    return page_of(lambda n, o: c.ctx.r.accounts.list_guides(site_id, name, n, o), page.limit, page.offset)


@router.get("/guides/{id}", response_model=Account)
def get_guide(id: str, c: C, _: Actor):
    return c.accounts.guide(id)
