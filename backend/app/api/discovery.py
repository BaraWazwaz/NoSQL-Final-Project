from __future__ import annotations

from fastapi import APIRouter, Query, status

from ..errors import Forbidden
from ..models.common import InModel
from ..models.enums import Role, SearchKind
from .deps import Actor, C

router = APIRouter(tags=["discovery"])


class SessionIn(InModel):
    account_id: str


@router.get("/search", summary="Semantic search over sites, tours, guesthouses and reviews, in Arabic or English")
def search(c: C, q: str = Query(min_length=2), kind: list[SearchKind] | None = Query(default=None), limit: int = 10):
    return c.discovery.search(q, kind, limit)


@router.get("/recommendations", summary="For the signed-in visitor: matches for their interests, and what similar visitors also visited")
def recommendations(c: C, actor: Actor, limit: int = 5):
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
