"""Settings from environment variables (and backend/.env)."""
from __future__ import annotations

import os
from dataclasses import dataclass

try:  # python-dotenv ships with uvicorn[standard]
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


@dataclass(frozen=True)
class Settings:
    seed_on_start: bool = True  # the mock repositories forget everything on restart
    cors_origins: tuple[str, ...] = ("http://localhost:3000",)
    pending_payment_ttl_minutes: int = 20
    full_refund_hours_before_start: int = 48
    sweep_interval_seconds: int = 30
    cache_retry_seconds: int = 10  # how long the cache stays skipped after a failure

    @classmethod
    def from_env(cls) -> "Settings":
        if load_dotenv:
            load_dotenv(override=False)
        e = os.environ.get
        return cls(
            seed_on_start=e("SEED_ON_START", "true").lower() in {"1", "true", "yes"},
            cors_origins=tuple(o.strip() for o in e("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()),
            pending_payment_ttl_minutes=int(e("PENDING_PAYMENT_TTL_MINUTES", "20")),
            full_refund_hours_before_start=int(e("FULL_REFUND_HOURS_BEFORE_START", "48")),
            sweep_interval_seconds=int(e("SWEEP_INTERVAL_SECONDS", "30")),
            cache_retry_seconds=int(e("CACHE_RETRY_SECONDS", "10")),
        )
