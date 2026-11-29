"""Morning reminder emails built from each workspace's digest (no model call, so free and deterministic).

Each account gets at most one email a local day, after its chosen hour, and only when something needs it:
overdue items, items to start today, items due this week or conflicts.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import uuid
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select

from papertrail.core.config import get_settings
from papertrail.core.errors import AppError
from papertrail.db.models import Membership, User, Workspace
from papertrail.db.session import global_session, scoped_session
from papertrail.digest import build_digest, render_html, render_text
from papertrail.notify import templates
from papertrail.notify.email import get_sender
from papertrail.planner.service import build_plan

log = logging.getLogger(__name__)


def unsubscribe_signature(user_id: uuid.UUID) -> str:
    key = get_settings().secret_key.get_secret_value().encode()
    return hmac.new(key, f"unsubscribe:{user_id}".encode(), hashlib.sha256).hexdigest()[:32]


def unsubscribe_link(user_id: uuid.UUID) -> str:
    base = get_settings().public_base_url.rstrip("/")
    return f"{base}/api/notifications/unsubscribe?u={user_id}&t={unsubscribe_signature(user_id)}"


def _local_now(tz: str, now: datetime) -> datetime:
    try:
        return now.astimezone(ZoneInfo(tz))
    except (KeyError, ValueError):
        return now.astimezone(UTC)


async def digest_sections(user_id: uuid.UUID, today: date, lang: str = "en") -> list[tuple[str, str, str]]:
    async with global_session() as s:
        workspaces = (
            (
                await s.execute(
                    select(Workspace)
                    .join(Membership, Membership.workspace_id == Workspace.id)
                    .where(Membership.user_id == user_id)
                    .order_by(Workspace.created_at)
                )
            )
            .scalars()
            .all()
        )
    sections: list[tuple[str, str, str]] = []
    for ws in workspaces:
        async with scoped_session(ws.id) as s:
            plan = await build_plan(s, ws.id, today)
        digest = build_digest(plan)
        if not digest.is_empty:
            sections.append((ws.name, render_text(digest, lang), render_html(digest, lang)))
    return sections


async def send_reminder(user: User, today: date) -> bool:
    sections = await digest_sections(user.id, today, user.language)
    if not sections:
        return False
    app_url = get_settings().public_base_url.rstrip("/")
    await get_sender().send(
        templates.reminder(
            user.email, user.display_name, sections, app_url, unsubscribe_link(user.id), lang=user.language
        )
    )
    return True


async def send_due_reminders(now: datetime | None = None) -> int:
    """Called by the worker every few minutes. Returns how many emails went out."""
    if not get_settings().reminders_enabled:
        return 0
    now = now or datetime.now(UTC)
    sent = 0
    async with global_session() as s:
        rows = (
            await s.execute(
                select(User, Workspace.timezone)
                .join(Workspace, Workspace.owner_id == User.id)
                .where(User.is_demo.is_(False), User.reminders_enabled.is_(True))
                .order_by(User.id, Workspace.created_at)
                .distinct(User.id)
            )
        ).all()
    for user, tz in rows:
        local = _local_now(tz, now)
        if local.hour < user.reminder_hour or user.last_reminder_on == local.date():
            continue
        try:
            if await send_reminder(user, local.date()):
                sent += 1
        except AppError:
            log.warning("reminder_failed", extra={"user": str(user.id)})
            continue  # retried on the next pass; last_reminder_on stays unset
        async with global_session() as s:
            row = await s.get(User, user.id)
            if row is not None:
                row.last_reminder_on = local.date()
                await s.commit()
    if sent:
        log.info("reminders_sent", extra={"count": sent})
    return sent
