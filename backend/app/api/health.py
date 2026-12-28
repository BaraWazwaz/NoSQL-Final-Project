"""Is each database answering? One route per database, for the admin."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from .. import monitor
from ..errors import RepositoryUnavailable
from ..repositories.abstract import Pingable
from .dependencies import Admin, AppServicesDep


async def stay_quiet() -> None:
    """Runs first: the calls this request makes (the admin's own account lookup, the pings) are not noted for the System page."""
    monitor.quiet.set(True)


router = APIRouter(prefix="/health", tags=["Admin: health"], dependencies=[Depends(stay_quiet)])


class Health(BaseModel):
    database: str
    status: Literal["UP", "DOWN"]
    detail: str


def check(database: str, repository: Pingable) -> Health:
    """Ping once. A database that does not answer is a normal answer here (DOWN), not an error."""
    try:
        return Health(database=database, status="UP", detail=repository.ping())
    except RepositoryUnavailable as error:
        return Health(database=database, status="DOWN", detail=str(error))


@router.get("/firestore", response_model=Health, summary="Admin: does Firestore answer?")
def firestore(services: AppServicesDep, _: Admin):
    return check("firestore", services.context.repositories.accounts)


@router.get("/redis", response_model=Health, summary="Admin: does Redis answer? Also shows the circuit breaker's state")
def redis(services: AppServicesDep, _: Admin):
    return check("redis", services.context.repositories.cache)


@router.get("/influxdb", response_model=Health, summary="Admin: does InfluxDB answer?")
def influxdb(services: AppServicesDep, _: Admin):
    return check("influxdb", services.context.repositories.analytics)


@router.get("/chromadb", response_model=Health, summary="Admin: does ChromaDB answer?")
def chromadb(services: AppServicesDep, _: Admin):
    return check("chromadb", services.context.repositories.search)


class Call(BaseModel):
    at: datetime
    what: str
    ms: float
    ok: bool


class CacheStats(BaseModel):
    hits: int
    misses: int
    state: str


class Monitor(BaseModel):
    cache: CacheStats
    last_call: dict[str, Call | None]


@router.get(
    "/monitor",
    response_model=Monitor,
    summary="Admin: the cache's hits and misses, and the last call to each database with its time",
)
def watch(services: AppServicesDep, _: Admin):
    """Reads only the backend's own memory (no database is called)."""
    cache = services.context.repositories.cache
    return Monitor(
        cache=CacheStats(**monitor.cache, state=getattr(cache, "state", "closed")),
        last_call={name: last_call(call) for name, call in monitor.snapshot().items()},
    )


def last_call(call) -> Call | None:
    if call is None:
        return None
    at, what, ms, ok = call
    return Call(at=datetime.fromtimestamp(at, timezone.utc), what=what, ms=ms, ok=ok)
