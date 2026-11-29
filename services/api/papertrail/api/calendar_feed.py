"""Calendar subscription: a secret per-workspace URL that Google/Apple/Outlook calendars poll for open deadlines."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel
from sqlalchemy import select

from papertrail.api.deps import WorkspaceDep
from papertrail.api.obligations import ics_calendar
from papertrail.audit import audit
from papertrail.core.config import get_settings
from papertrail.core.errors import NotFound
from papertrail.core.ratelimit import RateLimiter
from papertrail.db.models import Obligation, Workspace
from papertrail.db.session import global_session, scoped_session
from papertrail.translate import cached, source_hash

router = APIRouter(tags=["calendar"])
feed_limiter = RateLimiter(limit=60, window_seconds=3600)


class FeedOut(BaseModel):
    url: str | None


def _url(token: str | None) -> str | None:
    return f"{get_settings().public_base_url.rstrip('/')}/api/calendar/{token}.ics" if token else None


@router.get("/workspaces/{workspace_id}/calendar-feed", response_model=FeedOut)
async def get_feed(access: WorkspaceDep) -> FeedOut:
    async with global_session() as s:
        ws = await s.get(Workspace, access.workspace_id)
    return FeedOut(url=_url(ws.calendar_token if ws else None))


@router.post("/workspaces/{workspace_id}/calendar-feed", response_model=FeedOut)
async def create_feed(access: WorkspaceDep) -> FeedOut:
    """Creates the link, or replaces it (the old link stops working)."""
    access.require_write()
    token = secrets.token_urlsafe(32)
    async with global_session() as s:
        ws = await s.get(Workspace, access.workspace_id)
        if ws is None:
            raise NotFound("Workspace not found")
        ws.calendar_token = token
        await s.commit()
    await audit("calendar_feed.create", user_id=access.user.id, workspace_id=access.workspace_id)
    return FeedOut(url=_url(token))


@router.delete("/workspaces/{workspace_id}/calendar-feed", status_code=204)
async def delete_feed(access: WorkspaceDep) -> None:
    access.require_write()
    async with global_session() as s:
        ws = await s.get(Workspace, access.workspace_id)
        if ws is not None:
            ws.calendar_token = None
            await s.commit()
    await audit("calendar_feed.delete", user_id=access.user.id, workspace_id=access.workspace_id)


@router.get("/calendar/{token}.ics", include_in_schema=False)
async def feed(token: str, request: Request, lang: str = "en") -> Response:
    """Public by design (calendar apps cannot sign in); the 43-character random token is the credential."""
    ip = request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "-")
    feed_limiter.hit(f"feed:{ip}")
    if not 20 <= len(token) <= 64:
        raise NotFound("Calendar not found")
    async with global_session() as s:
        ws = (
            await s.execute(select(Workspace).where(Workspace.calendar_token == token))
        ).scalar_one_or_none()
    if ws is None or not secrets.compare_digest(ws.calendar_token or "", token):
        raise NotFound("Calendar not found")
    titles: dict[str, str] = {}
    async with scoped_session(ws.id) as s:
        obs = (
            (
                await s.execute(
                    select(Obligation).where(Obligation.workspace_id == ws.id, Obligation.status == "open")
                )
            )
            .scalars()
            .all()
        )
        if lang == "zh":  # cached translations only: the feed never calls a model
            known = await cached(s, ws.id, [o.title for o in obs], "zh")
            titles = {o.title: f"{known[h]} · {o.title}" for o in obs if (h := source_hash(o.title)) in known}
    return Response(
        ics_calendar(list(obs), ws.timezone, name=f"BeagleDocs: {ws.name}", titles=titles),
        media_type="text/calendar; charset=utf-8",
        headers={"Cache-Control": "private, max-age=900", "X-Robots-Tag": "noindex"},
    )
