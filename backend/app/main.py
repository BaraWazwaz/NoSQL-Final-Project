from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fastapi.staticfiles import StaticFiles

from .api import accounts, analytics, bookings, catalog, photos, reviews, tours
from .api.errors import add_error_handlers
from .config import Settings
from .app_services import AppServices, build_app_services
from .repositories.factory import default_repositories
from .seed.loader import seed


MEDIA = "media"


def create_app(container: AppServices | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or (container.context.settings if container else Settings.from_env())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.services = container or build_app_services(default_repositories(settings), settings)
        if settings.seed_on_start:
            seed(app.state.services)
        yield

    app = FastAPI(
        title="Heritage Tourism Platform API",
        version="0.3.0",
        lifespan=lifespan,
        swagger_ui_parameters={"persistAuthorization": True},  # the account id stays after a page refresh
        description="Login happens in the frontend: send the signed-in account's id in the `X-Account-Id` header on every call (in /docs: press Authorize once) "
        "(only visitor sign-up works without it). Bodies are form fields; booking details are query parameters. Texts are bilingual (`_ar`, `_en`).",
    )
    app.add_middleware(
        CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"], allow_headers=["*"]
    )
    add_error_handlers(app)
    for module in (accounts, catalog, tours, bookings, reviews, photos, analytics):
        app.include_router(module.router)
    os.makedirs(MEDIA, exist_ok=True)
    app.mount(
        "/media", StaticFiles(directory=MEDIA), name="media"
    )  # mock photo storage; a real PhotoRepository serves its own urls
    return app


app = create_app()
