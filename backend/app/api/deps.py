from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, Query, Request

from ..container import Container
from ..errors import Forbidden, Unauthorized
from ..models.entities import Account
from ..models.enums import Role
from ..services.base import has_role


def get_container(request: Request) -> Container:
    return request.app.state.container


C = Annotated[Container, Depends(get_container)]


def optional_actor(c: C, x_account_id: Annotated[str | None, Header(description="Id of the signed-in account. Authentication is done by the frontend; the backend trusts this header.")] = None) -> Account | None:
    if not x_account_id:
        return None
    account = c.accounts.repo.find(x_account_id)
    if account is None:
        raise Unauthorized(f"Unknown account '{x_account_id}'")
    return account


def require_actor(actor: Annotated[Account | None, Depends(optional_actor)]) -> Account:
    if actor is None:
        raise Unauthorized("Send the X-Account-Id header")
    return actor


def require(*roles: Role):
    def dep(actor: Annotated[Account, Depends(require_actor)]) -> Account:
        if not any(has_role(actor, r) for r in roles):
            raise Forbidden(f"Requires role: {' or '.join(r.value for r in roles)}")
        return actor
    return dep


Actor = Annotated[Account, Depends(require_actor)]
MaybeActor = Annotated[Account | None, Depends(optional_actor)]
Desk = Annotated[Account, Depends(require(Role.DESK))]
AnalyticUser = Annotated[Account, Depends(require(Role.ANALYTIC))]
AdminUser = Annotated[Account, Depends(require(Role.ADMIN))]


@dataclass
class PageQuery:
    """?limit=20&offset=0 on every list endpoint. The response carries `next_offset` (null on the last page)."""
    limit: int = Query(20, ge=1, le=100)
    offset: int = Query(0, ge=0)


Paging = Annotated[PageQuery, Depends()]
