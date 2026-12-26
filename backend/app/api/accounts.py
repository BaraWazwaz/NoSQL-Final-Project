from __future__ import annotations

from fastapi import APIRouter, status

from ..models.common import Page
from ..models.entities import Account, Guide
from ..models.enums import Role
from ..services.helpers import paged
from .dependencies import Actor, Admin, AppServicesDep, Desk, Paging
from .forms import GuideFormData, ProfileFormData, StaffFormData, VisitorFormData

router = APIRouter(tags=["accounts"])


@router.post(
    "/accounts/visitors", response_model=Account, status_code=status.HTTP_201_CREATED, summary="Visitor sign-up (open)"
)
def create_visitor(body: VisitorFormData, services: AppServicesDep):
    return services.accounts.create(body.to_account(), None)


@router.post(
    "/accounts/guides", response_model=Account, status_code=status.HTTP_201_CREATED, summary="Admin: create a guide"
)
def create_guide(body: GuideFormData, services: AppServicesDep, admin: Admin):
    return services.accounts.create(body.to_account(), admin, body.expertise_site_ids)


@router.post(
    "/accounts/desk",
    response_model=Account,
    status_code=status.HTTP_201_CREATED,
    summary="Admin: create a desk account",
)
def create_desk(body: StaffFormData, services: AppServicesDep, admin: Admin):
    return services.accounts.create(body.desk(), admin)


@router.post(
    "/accounts/analysts",
    response_model=Account,
    status_code=status.HTTP_201_CREATED,
    summary="Admin: create an analyst",
)
def create_analyst(body: StaffFormData, services: AppServicesDep, admin: Admin):
    return services.accounts.create(body.analyst(), admin)


@router.post(
    "/accounts/admins", response_model=Account, status_code=status.HTTP_201_CREATED, summary="Admin: create an admin"
)
def create_admin(body: StaffFormData, services: AppServicesDep, admin: Admin):
    return services.accounts.create(body.admin(), admin)


@router.get("/accounts/me", response_model=Account)
def me(actor: Actor):
    return actor


@router.get("/accounts", response_model=Page[Account], summary="Desk and admin: list accounts, optionally of one role")
def list_accounts(services: AppServicesDep, _: Desk, page: Paging, role: Role | None = None):
    return paged(lambda n, o: services.context.repositories.accounts.list_page(role, n, o), page.limit, page.offset)


@router.patch("/accounts/{id}", response_model=Account, summary="Edit your own profile")
def patch_account(id: str, body: ProfileFormData, services: AppServicesDep, actor: Actor):
    return services.accounts.patch(id, body.to_in(), actor)


@router.get(
    "/guides",
    response_model=Page[Guide],
    response_model_exclude={"items": {"__all__": {"email"}}},
    summary="Guides, filtered by name or by a site they know",
)
def list_guides(services: AppServicesDep, _: Actor, page: Paging, name: str | None = None, site_id: str | None = None):
    return paged(
        lambda n, o: services.context.repositories.accounts.list_guides(site_id, name, n, o), page.limit, page.offset
    )


@router.get(
    "/guides/{id}",
    response_model=Guide,
    response_model_exclude={"email"},
    summary="A guide's public profile (no email)",
)
def get_guide(id: str, services: AppServicesDep, _: Actor):
    return services.accounts.guide(id)
