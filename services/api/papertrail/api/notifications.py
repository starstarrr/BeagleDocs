"""Reminder preferences, a test send, and one-click unsubscribe (works without signing in)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from papertrail.api.deps import UserDep
from papertrail.audit import audit
from papertrail.core.errors import AppError, NotFound
from papertrail.core.ratelimit import auth_limiter
from papertrail.core.security import constant_time_equals
from papertrail.db.models import User
from papertrail.db.session import global_session
from papertrail.notify.reminders import send_reminder, unsubscribe_signature

router = APIRouter(prefix="/notifications", tags=["notifications"])


class Prefs(BaseModel):
    reminders_enabled: bool
    reminder_hour: int = Field(ge=0, le=23)


@router.get("", response_model=Prefs)
async def get_prefs(user: UserDep) -> Prefs:
    async with global_session() as s:
        row = await s.get(User, user.id)
    if row is None:
        raise NotFound("Account not found")
    return Prefs(reminders_enabled=row.reminders_enabled, reminder_hour=row.reminder_hour)


@router.put("", response_model=Prefs)
async def put_prefs(user: UserDep, body: Prefs) -> Prefs:
    async with global_session() as s:
        row = await s.get(User, user.id)
        if row is None:
            raise NotFound("Account not found")
        row.reminders_enabled = body.reminders_enabled
        row.reminder_hour = body.reminder_hour
        await s.commit()
    return body


@router.post("/test")
async def send_test(user: UserDep) -> dict[str, object]:
    auth_limiter.hit(f"test-email:{user.id}")
    async with global_session() as s:
        row = await s.get(User, user.id)
    if row is None or row.is_demo:
        return {"sent": False, "reason": "Demo accounts do not receive email."}
    try:
        sent = await send_reminder(row, datetime.now(UTC).date())
    except AppError as e:
        return {"sent": False, "reason": e.message}
    return {"sent": sent, "reason": "" if sent else "Nothing needs attention today, so no email was sent."}


async def _unsubscribe(u: uuid.UUID, t: str) -> bool:
    if not constant_time_equals(t, unsubscribe_signature(u)):
        return False
    async with global_session() as s:
        row = await s.get(User, u)
        if row is None:
            return False
        row.reminders_enabled = False
        await s.commit()
    await audit("notifications.unsubscribe", user_id=u)
    return True


_PAGE = (
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<title>PaperTrail</title><body style="font:16px/1.6 system-ui;max-width:32rem;margin:15vh auto;padding:0 1.5rem">'
    '<h1 style="font-size:24px">{title}</h1><p>{body}</p></body>'
)


@router.get("/unsubscribe", response_class=HTMLResponse, include_in_schema=False)
async def unsubscribe_page(u: uuid.UUID = Query(...), t: str = Query(..., max_length=64)) -> HTMLResponse:
    if await _unsubscribe(u, t):
        return HTMLResponse(
            _PAGE.format(
                title="You won’t get reminder emails any more",
                body="You can turn them back on in Settings at any time.",
            )
        )
    return HTMLResponse(
        _PAGE.format(title="This link is not valid", body="Turn reminders off in Settings instead."),
        status_code=400,
    )


@router.post("/unsubscribe", status_code=204, include_in_schema=False)
async def unsubscribe_one_click(u: uuid.UUID = Query(...), t: str = Query(..., max_length=64)) -> None:
    """RFC 8058 one-click unsubscribe from mail clients."""
    await _unsubscribe(u, t)
