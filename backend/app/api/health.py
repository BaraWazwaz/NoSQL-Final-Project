from __future__ import annotations

from fastapi import APIRouter

from .deps import C

router = APIRouter(tags=["system"])


@router.get("/health", summary="Which implementation backs each database and whether it answers")
def health(c: C):
    out, ok = {}, True
    for label, ctrl in (("document_store", c.ctx.store), ("cache", c.ctx.cache), ("analytics", c.ctx.analytics), ("search", c.ctx.search)):
        try:
            up = bool(ctrl.ping())
        except Exception as e:  # noqa: BLE001
            up = False
            out[label] = {"implementation": type(ctrl).__name__, "up": False, "error": str(e)}
            ok = False
            continue
        out[label] = {"implementation": type(ctrl).__name__, "up": up}
        ok = ok and up
    return {"status": "ok" if ok else "degraded", "controllers": out}
