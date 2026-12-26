from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query, Request, Security
from fastapi.security import APIKeyHeader

from ..app_services import AppServices
from ..errors import Forbidden, Unauthorized
from ..models.entities import Account
from ..models.enums import Role
from ..services.helpers import actor_has_role


def get_app_services(request: Request) -> AppServices:
    return request.app.state.services


AppServicesDep = Annotated[AppServices, Depends(get_app_services)]


account_id_header = APIKeyHeader(
    name="X-Account-Id",
    auto_error=False,
    description="Id of the signed-in account. Login happens in the frontend; the backend trusts this header. "
    "In /docs press Authorize and enter it once for every request.",
)


def require_actor(
    services: AppServicesDep, x_account_id: Annotated[str | None, Security(account_id_header)]
) -> Account:
    """Everything except POST /accounts needs an account: there is no anonymous browsing."""
    if not x_account_id:
        raise Unauthorized("Send the X-Account-Id header")
    if (account := services.context.repositories.accounts.get(x_account_id)) is None:
        raise Unauthorized(f"Unknown account '{x_account_id}'")
    return account


def require(role: Role):
    def dep(actor: Annotated[Account, Depends(require_actor)]) -> Account:
        if not actor_has_role(actor, role):
            raise Forbidden(f"Requires role {role.value}")
        return actor

    return dep


Actor = Annotated[Account, Depends(require_actor)]
Desk = Annotated[Account, Depends(require(Role.DESK))]
AnalystUser = Annotated[Account, Depends(require(Role.ANALYST))]
Admin = Annotated[Account, Depends(require(Role.ADMIN))]


@dataclass
class PageQuery:
    """?limit=20&offset=0 on every list endpoint. The response carries `next_offset` (null on the last page)."""

    limit: int = Query(20, ge=1, le=100)
    offset: int = Query(0, ge=0)


Paging = Annotated[PageQuery, Depends()]
