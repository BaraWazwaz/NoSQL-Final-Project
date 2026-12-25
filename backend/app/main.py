from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import accounts, analytics, bookings, catalog, reviews, tours
from .config import Settings
from .container import Container, build_container
from .errors import AppError
from .repositories.abstract import Repositories
from .repositories.cache_guard import GuardedCache
from .repositories.mock import mock_repositories

log = logging.getLogger("app")


def default_repositories(settings: Settings) -> Repositories:
    """THE switch point. Today everything is the in-memory mock. When Khalid (Firestore, Chroma) and Ameer (Redis, InfluxDB)
    deliver, replace the matching fields, e.g.  repos.accounts = FirestoreAccountRepository(...)  and
    repos.cache = RedisCacheRepository(...). The cache is always wrapped so a Redis outage never breaks a request."""
    repos = mock_repositories()
    repos.cache = GuardedCache(repos.cache, settings.cache_retry_seconds)
    return repos


def create_app(container: Container | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or (container.ctx.settings if container else Settings.from_env())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        c = container or build_container(default_repositories(settings), settings)
        app.state.container = c
        if settings.seed_on_start:
            from .seed.loader import seed
            await run_in_threadpool(seed, c)

        async def sweeper():
            while True:
                await asyncio.sleep(settings.sweep_interval_seconds)
                try:
                    if n := await run_in_threadpool(c.bookings.sweep):
                        log.info("expired %d unpaid bookings", n)
                except Exception:  # noqa: BLE001
                    log.exception("booking sweep failed")

        task = asyncio.create_task(sweeper())
        yield
        task.cancel()

    app = FastAPI(
        title="Heritage Tourism Platform API", version="0.2.0",
        description="Login happens in the frontend: send the signed-in account's id in the `X-Account-Id` header on every call "
                    "(only POST /accounts works without it). All text is bilingual {ar, en}.",
        lifespan=lifespan,
    )
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"],
                       allow_headers=["*"], expose_headers=["Idempotent-Replayed"])

    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status, content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}})

    for module in (accounts, catalog, tours, bookings, reviews, analytics):
        app.include_router(module.router)
    return app


app = create_app()
