from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import accounts, analytics, bookings, catalog, reviews, tours
from .api.errors import add_error_handlers
from .config import Settings
from .container import Container, build_container
from .repositories.factory import default_repositories
from .seed.loader import seed


def create_app(container: Container | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or (container.ctx.settings if container else Settings.from_env())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.container = container or build_container(default_repositories(settings), settings)
        if settings.seed_on_start:
            seed(app.state.container)
        yield

    app = FastAPI(
        title="Heritage Tourism Platform API", version="0.3.0", lifespan=lifespan,
        description="Login happens in the frontend: send the signed-in account's id in the `X-Account-Id` header on every call "
                    "(only visitor sign-up works without it). Bodies are form fields. All text is bilingual (`_ar`, `_en`).",
    )
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"], allow_headers=["*"],
                       expose_headers=["Idempotent-Replayed"])
    add_error_handlers(app)
    for module in (accounts, catalog, tours, bookings, reviews, analytics):
        app.include_router(module.router)
    return app


app = create_app()
