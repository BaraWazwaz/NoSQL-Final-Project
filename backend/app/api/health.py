"""Is each database answering? One route per database, for the admin."""

from __future__ import annotations

from typing import Literal

import time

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
    seconds_ago: float
    what: str
    ms: float
    ok: bool


class CacheStats(BaseModel):
    hits: int
    misses: int
    state: str


class Monitor(BaseModel):
    cache: CacheStats
    calls: dict[str, list[Call]]


@router.get(
    "/monitor",
    response_model=Monitor,
    summary="Admin: the cache's hits and misses, and the last 3 calls to each database (shown for 10 seconds)",
)
def watch(services: AppServicesDep, _: Admin):
    """Reads only the backend's own memory (no database is called), so the page can ask every second."""
    now = time.time()
    cache = services.context.repositories.cache
    return Monitor(
        cache=CacheStats(**monitor.cache, state=getattr(cache, "state", "closed")),
        calls={
            name: [Call(seconds_ago=now - at, what=what, ms=ms, ok=ok) for at, what, ms, ok in found]
            for name, found in monitor.snapshot().items()
        },
    )
