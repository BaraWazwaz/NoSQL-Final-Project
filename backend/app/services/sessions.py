from __future__ import annotations

import uuid

from ..errors import NotFound
from ..models.common import Page, paginate
from ..models.entities import Account
from .base import SESSION_PREFIX, Ctx, Repo


class SessionService:
    """Active sessions live only in the cache (Redis) with a TTL. Authentication itself happens
    in the frontend; the session is the 'who is online' record the assignment's caching layer asks for."""

    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        self.accounts = Repo(ctx, "accounts", Account)

    def start(self, account_id: str) -> dict:
        account = self.accounts.get(account_id)
        sid = uuid.uuid4().hex
        record = {"session_id": sid, "account_id": account.id, "role": account.role,
                  "started_at": self.ctx.now().isoformat()}
        self.ctx.cache.set(SESSION_PREFIX + sid, record, self.ctx.settings.session_ttl_seconds)
        return record

    def touch(self, sid: str) -> dict:
        record = self.ctx.cache.get(SESSION_PREFIX + sid)
        if record is None:
            raise NotFound("Session expired or unknown")
        self.ctx.cache.set(SESSION_PREFIX + sid, record, self.ctx.settings.session_ttl_seconds)
        return record

    def end(self, sid: str) -> None:
        self.ctx.cache.delete(SESSION_PREFIX + sid)

    def active(self, limit: int, offset: int) -> Page[dict]:
        rows = [r for k in self.ctx.cache.keys(SESSION_PREFIX) if (r := self.ctx.cache.get(k))]
        rows.sort(key=lambda r: r["started_at"])
        return paginate(rows, limit, offset)
