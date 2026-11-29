"""Hourly housekeeping deletes only dead rows: expired tokens and old finished jobs."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import select

from papertrail.db.models import Job, PasswordResetToken, RefreshToken, User
from papertrail.db.session import global_session

pytestmark = pytest.mark.integration


async def test_housekeeping_removes_only_expired_rows(client: Any) -> None:
    from papertrail.worker import housekeeping

    r = await client.post(
        "/api/auth/register",
        json={
            "email": f"hk-{uuid.uuid4().hex[:6]}@example.com",
            "password": "correct horse battery",
            "display_name": "H",
        },
    )
    assert r.status_code == 201
    now = datetime.now(UTC)
    async with global_session() as s, s.begin():
        user = (await s.execute(select(User).order_by(User.created_at.desc()).limit(1))).scalar_one()

        def token(**kw: Any) -> RefreshToken:
            return RefreshToken(
                user_id=user.id,
                family_id=uuid.uuid4(),
                token_hash=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
                **kw,
            )

        expired = token(expires_at=now - timedelta(days=3))
        rotated = token(
            expires_at=now + timedelta(days=5), revoked_at=now - timedelta(hours=2)
        )  # reuse detection
        s.add_all([expired, rotated])
        old_reset = PasswordResetToken(
            user_id=user.id,
            token_hash=hashlib.sha256(b"r" + uuid.uuid4().bytes).hexdigest(),
            expires_at=now - timedelta(days=2),
        )
        s.add(old_reset)
        old_done = Job(kind="ingest_document", payload={}, status="done", created_at=now - timedelta(days=20))
        recent_done = Job(
            kind="ingest_document", payload={}, status="done", created_at=now - timedelta(days=1)
        )
        old_queued = Job(
            kind="ingest_document", payload={}, status="queued", created_at=now - timedelta(days=40)
        )
        s.add_all([old_done, recent_done, old_queued])
        await s.flush()
        ids = {
            "expired": expired.id,
            "rotated": rotated.id,
            "reset": old_reset.id,
            "old_done": old_done.id,
            "recent_done": recent_done.id,
            "old_queued": old_queued.id,
        }

    counts = await housekeeping(now)
    assert counts["refresh_tokens"] >= 1 and counts["reset_tokens"] >= 1 and counts["done_jobs"] >= 1

    async with global_session() as s:
        assert await s.get(RefreshToken, ids["expired"]) is None
        assert await s.get(RefreshToken, ids["rotated"]) is not None
        assert await s.get(PasswordResetToken, ids["reset"]) is None
        assert await s.get(Job, ids["old_done"]) is None
        assert await s.get(Job, ids["recent_done"]) is not None
        assert await s.get(Job, ids["old_queued"]) is not None  # unfinished work is never deleted
    assert (await client.get("/api/auth/me")).status_code == 200  # the live session survives
    async with global_session() as s, s.begin():  # leave no fake work behind for later tests' workers
        for key in ("recent_done", "old_queued"):
            job = await s.get(Job, ids[key])
            if job is not None:
                await s.delete(job)
