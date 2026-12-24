from __future__ import annotations

from fastapi import APIRouter, Query, status

from ..errors import Forbidden
from ..models.common import FORBID_UNKNOWN, Page
from ..models.enums import Role, SearchKind
from pydantic import BaseModel
from .deps import Actor, C, Paging

router = APIRouter(tags=["discovery"])

Q = Query(min_length=2, description="Free text in Arabic or English; matched by meaning, not keywords")


class SessionIn(BaseModel):
    model_config = FORBID_UNKNOWN
    account_id: str


# One endpoint per kind on purpose: a search never mixes sites, tours, guides and reviews.
@router.get("/search/sites", summary="Semantic search over site descriptions")
def search_sites(c: C, page: Paging, q: str = Q) -> Page[dict]:
    return c.discovery.search(SearchKind.SITE, q, page.limit, page.offset)


@router.get("/search/tours", summary="Semantic search over tours")
def search_tours(c: C, page: Paging, q: str = Q) -> Page[dict]:
    return c.discovery.search(SearchKind.TOUR, q, page.limit, page.offset)


@router.get("/search/guesthouses", summary="Semantic search over guesthouses")
def search_guesthouses(c: C, page: Paging, q: str = Q) -> Page[dict]:
    return c.discovery.search(SearchKind.GUESTHOUSE, q, page.limit, page.offset)


@router.get("/search/guides", summary="Semantic search over guide profiles")
def search_guides(c: C, page: Paging, q: str = Q) -> Page[dict]:
    return c.discovery.search(SearchKind.GUIDE, q, page.limit, page.offset)


@router.get("/search/reviews", summary="Semantic search over review texts; each hit has its deduced sentiment")
def search_reviews(c: C, page: Paging, q: str = Q) -> Page[dict]:
    return c.discovery.search(SearchKind.REVIEW, q, page.limit, page.offset)


@router.get("/recommendations", summary="For the signed-in visitor, from the vector database: sites and tours matching their taste, and what visitors like them also visited")
def recommendations(c: C, actor: Actor, limit: int = Query(5, ge=1, le=20)):
    if actor.role != Role.VISITOR:
        raise Forbidden("Recommendations are for visitors")
    return c.discovery.recommendations(actor, limit)


@router.post("/sessions", status_code=status.HTTP_201_CREATED, tags=["sessions"],
             summary="Call after the frontend signs a user in; stores the active session in the cache")
def start_session(body: SessionIn, c: C):
    return c.sessions.start(body.account_id)


@router.put("/sessions/{session_id}", tags=["sessions"], summary="Heartbeat: extends the session")
def touch_session(session_id: str, c: C):
    return c.sessions.touch(session_id)


@router.delete("/sessions/{session_id}", status_code=204, tags=["sessions"])
def end_session(session_id: str, c: C):
    c.sessions.end(session_id)
