from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import accounts, analytics, bookings, catalog, discovery, health, reviews
from .config import Settings
from .container import Container, build_container
from .errors import AppError

log = logging.getLogger("app")


def create_app(container: Container | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or (container.ctx.settings if container else Settings.from_env())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        c = container or build_container(settings)
        app.state.container = c
        if settings.seed_on_start:
            from .seed.loader import seed
            await run_in_threadpool(seed, c)

        async def sweeper():
            while True:
                await asyncio.sleep(settings.sweep_interval_seconds)
                try:
                    n = await run_in_threadpool(c.bookings.sweep)
                    if n:
                        log.info("expired %d unpaid bookings", n)
                    await run_in_threadpool(c.tours.advance_statuses)
                except Exception:  # noqa: BLE001
                    log.exception("booking sweep failed")

        task = asyncio.create_task(sweeper())
        yield
        task.cancel()
        c.close()

    app = FastAPI(
        title="Heritage Tourism Platform API",
        version="0.1.0",
        description="Backend for the Palestine heritage tourism platform. Authentication happens in the frontend: "
                    "send the signed-in account's id in the `X-Account-Id` header. All text is bilingual {ar, en}.",
        lifespan=lifespan,
    )
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"],
                       allow_headers=["*"], expose_headers=["Idempotent-Replayed"])

    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status, content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}})

    for module in (health, accounts, catalog, bookings, reviews, discovery, analytics):
        app.include_router(module.router)
    return app


app = create_app()
