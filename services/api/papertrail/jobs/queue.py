"""Postgres-backed job queue: enqueue in the same transaction as the data, claim with SKIP LOCKED,
retry with exponential backoff, dead-letter after max attempts."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail.db.models import Job

MAX_ATTEMPTS = 5
STALE_LOCK = timedelta(minutes=10)


def enqueue(
    session: AsyncSession, kind: str, workspace_id: uuid.UUID | None, payload: dict[str, Any]
) -> None:
    session.add(Job(kind=kind, workspace_id=workspace_id, payload=payload))


async def claim(session: AsyncSession) -> Job | None:
    """Claims one ready job (or one whose worker died holding the lock)."""
    row = (
        await session.execute(
            text(
                """
        UPDATE jobs SET status = 'running', locked_at = now(), attempts = attempts + 1
        WHERE id = (
            SELECT id FROM jobs
            WHERE (status = 'queued' AND run_after <= now())
               OR (status = 'running' AND locked_at < now() - make_interval(secs => :stale))
            ORDER BY id
            FOR UPDATE SKIP LOCKED
            LIMIT 1
        )
        RETURNING id
        """
            ),
            {"stale": STALE_LOCK.total_seconds()},
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    return await session.get(Job, row)


async def complete(session: AsyncSession, job: Job) -> None:
    job.status = "done"
    job.locked_at = None


async def fail(session: AsyncSession, job: Job, error_code: str) -> None:
    job.last_error = error_code[:200]
    job.locked_at = None
    if job.attempts >= MAX_ATTEMPTS:
        job.status = "dead"
    else:
        job.status = "queued"
        job.run_after = datetime.now(UTC) + timedelta(seconds=min(600, 5 * 2**job.attempts))
