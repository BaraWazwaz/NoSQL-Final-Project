"""Is each database answering? One route per database, for the admin."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from ..errors import RepositoryUnavailable
from ..repositories.abstract import Pingable
from .dependencies import Admin, AppServicesDep

router = APIRouter(prefix="/health", tags=["Admin: health"])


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
