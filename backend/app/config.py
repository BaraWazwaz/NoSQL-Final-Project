"""The settings of the app, read from environment variables. The scripts in backend/scripts load backend/.env into them first."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    seed_on_start: bool = True  # the mock repositories forget everything on restart
    cors_origins: tuple[str, ...] = ("http://localhost:3000",)
    pending_payment_ttl_minutes: int = 20
    full_refund_hours_before_start: int = 48
    cache_retry_seconds: int = 10  # how long the cache stays skipped after a failure
    trace_requests: bool = False  # log the journey of every request (app/tracing.py)

    @classmethod
    def from_env(cls) -> "Settings":
        e = os.environ.get
        return cls(
            seed_on_start=e("SEED_ON_START", "true").lower() in {"1", "true", "yes"},
            cors_origins=tuple(o.strip() for o in e("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()),
            pending_payment_ttl_minutes=int(e("PENDING_PAYMENT_TTL_MINUTES", "20")),
            full_refund_hours_before_start=int(e("FULL_REFUND_HOURS_BEFORE_START", "48")),
            cache_retry_seconds=int(e("CACHE_RETRY_SECONDS", "10")),
            trace_requests=e("TRACE_REQUESTS", "false").lower() in {"1", "true", "yes"},
        )
