from __future__ import annotations

import logging
import time
import uuid
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware


from .api import accounts, analytics, bookings, catalog, health, photos, reviews, tours
from . import tracing
from .api.errors import add_error_handlers
from .config import Settings
from .errors import RepositoryUnavailable
from .app_services import AppServices, build_app_services
from .repositories.factory import default_repositories
from .seed.loader import seed

log = logging.getLogger(__name__)


def add_request_tracing(app: FastAPI) -> None:
    """TRACE_REQUESTS=true: one line when a request arrives and one when it is answered; the lines in between come from @traced."""
    tracing.turn_on()

    @app.middleware("http")
    async def trace_request(request: Request, call_next):
        tracing.request_id.set(uuid.uuid4().hex[:6])
        tracing.write(f"{request.method} {request.url.path}")
        started = time.perf_counter()
        response = await call_next(request)
        tracing.write(f"{response.status_code} {(time.perf_counter() - started) * 1000:.1f} ms")
        return response


def create_app(container: AppServices | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or (container.context.settings if container else Settings.from_env())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.services = container or build_app_services(default_repositories(settings), settings)
        try:
            app.state.services.context.repositories.search.prepare()
        except RepositoryUnavailable as error:  # the API starts anyway; the collections are also made on first use
            log.warning("Search store not prepared: %s", error)
        if settings.seed_on_start and not os.getenv(
            "FIRESTORE_PROJECT_ID"
        ):  # Firestore is cloud: only scripts/seed.sh fills it
            seed(app.state.services)
        yield

    app = FastAPI(
        title="Heritage Tourism Platform API",
        version="0.3.0",
        lifespan=lifespan,
        openapi_tags=[
            {"name": "Accounts", "description": "Visitor sign-up, the signed-in account, editing your own profile"},
            {"name": "Sites", "description": "Browse, search and open heritage sites"},
            {"name": "Guesthouses", "description": "Browse, search and open guesthouses"},
            {"name": "Guides", "description": "Public guide profiles"},
            {"name": "Tours", "description": "Browse tours; guides create and run them"},
            {"name": "Bookings", "description": "Reserve, pay, cancel, and mark attendance"},
            {"name": "Reviews", "description": "Read reviews; attended visitors write them"},
            {"name": "Photos", "description": "Upload an image, then use its url in a form"},
            {"name": "Analytics", "description": "Analyst and admin dashboards"},
            {"name": "Admin: catalog", "description": "Create, edit and delete sites, guesthouses, rooms and contacts"},
            {"name": "Admin: health", "description": "Is each database answering"},
            {"name": "Admin: accounts", "description": "Create staff accounts and list accounts"},
        ],
        swagger_ui_parameters={"persistAuthorization": True},  # the account id stays after a page refresh
        description="Login happens in the frontend: send the signed-in account's id in the `X-Account-Id` header on every call (in /docs: press Authorize once) "
        "(only visitor sign-up works without it). Bodies are form fields; booking details are query parameters. Texts are bilingual (`_ar`, `_en`).",
    )
    app.add_middleware(
        CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"], allow_headers=["*"]
    )
    add_error_handlers(app)
    if settings.trace_requests:
        add_request_tracing(app)
    for module in (accounts, catalog, tours, bookings, reviews, photos, analytics, health):
        app.include_router(module.router)
    return app


app = create_app()
