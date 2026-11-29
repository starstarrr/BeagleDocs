"""Background worker: claims jobs from the Postgres queue and runs them. Same image as the API."""

from __future__ import annotations

import asyncio
import logging
import signal
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete

from papertrail import metrics
from papertrail.core.config import get_settings
from papertrail.core.errors import AppError
from papertrail.db.models import User
from papertrail.db.session import dispose, global_session
from papertrail.ingestion.pipeline import PermanentFailure, ingest_document
from papertrail.jobs import queue
from papertrail.observability import setup

log = logging.getLogger("papertrail.worker")
IDLE_SLEEP = 1.0
REMINDER_EVERY = timedelta(minutes=10)


async def maybe_send_reminders(state: dict[str, datetime]) -> None:
    """Every 10 minutes: due morning reminders, and periodic mail syncs."""
    from papertrail.connectors.sync import enqueue_due_syncs
    from papertrail.notify.reminders import send_due_reminders

    now = datetime.now(UTC)
    if now - state.get("last", datetime.min.replace(tzinfo=UTC)) < REMINDER_EVERY:
        return
    state["last"] = now
    try:
        await send_due_reminders(now)
    except Exception:
        log.warning("reminder_pass_failed", exc_info=True)
    try:
        await enqueue_due_syncs()
    except Exception:
        log.warning("email_sync_enqueue_failed", exc_info=True)


DEMO_TTL = timedelta(hours=24)


async def run_one() -> bool:
    """Claims and runs one job. Returns False when the queue is empty."""
    async with global_session() as s, s.begin():
        job = await queue.claim(s)
        if job is None:
            return False
        job_id, kind, ws, payload = job.id, job.kind, job.workspace_id, dict(job.payload)
    error: str | None = None
    permanent = False
    try:
        if kind == "ingest_document" and ws is not None:
            await ingest_document(ws, uuid.UUID(payload["document_id"]))
        elif kind == "sync_email" and ws is not None:
            from papertrail.connectors.sync import sync_connection

            await sync_connection(ws, uuid.UUID(payload["connection_id"]))
        else:
            error, permanent = f"unknown job kind {kind}", True
    except PermanentFailure as e:
        error, permanent = e.code, True
    except AppError as e:
        error = e.code
    except Exception as e:
        log.exception("job_failed", extra={"job_id": job_id, "kind": kind})
        error = type(e).__name__
    async with global_session() as s, s.begin():
        from papertrail.db.models import Job

        job = await s.get(Job, job_id)
        if job is not None:
            if error is None:
                await queue.complete(s, job)
            elif permanent:
                job.status, job.last_error, job.locked_at = "dead", error[:200], None
            else:
                await queue.fail(s, job, error)
    metrics.JOBS.labels(kind, "ok" if error is None else ("dead" if permanent else "retry")).inc()
    log.info("job_finished", extra={"job_id": job_id, "kind": kind, "ok": error is None, "error": error})
    return True


async def cleanup_demo_accounts() -> None:
    async with global_session() as s, s.begin():
        await s.execute(
            delete(User).where(User.is_demo.is_(True), User.created_at < datetime.now(UTC) - DEMO_TTL)
        )


async def housekeeping(now: datetime | None = None) -> dict[str, int]:
    """Hourly: expired demo accounts, expired sign-in and reset tokens, finished jobs. Rotated refresh tokens
    are kept until they expire, because reuse detection needs them to recognise a stolen token."""
    from papertrail.db.models import Job, PasswordResetToken, RefreshToken

    now = now or datetime.now(UTC)
    grace = timedelta(days=1)
    counts: dict[str, int] = {}
    await cleanup_demo_accounts()
    async with global_session() as s, s.begin():
        for name, stmt in (
            ("refresh_tokens", delete(RefreshToken).where(RefreshToken.expires_at < now - grace)),
            ("reset_tokens", delete(PasswordResetToken).where(PasswordResetToken.expires_at < now - grace)),
            ("done_jobs", delete(Job).where(Job.status == "done", Job.created_at < now - timedelta(days=14))),
            ("dead_jobs", delete(Job).where(Job.status == "dead", Job.created_at < now - timedelta(days=30))),
        ):
            counts[name] = (await s.execute(stmt)).rowcount or 0  # type: ignore[attr-defined]
    log.info("housekeeping_done", extra=counts)
    return counts


async def maybe_housekeep(state: dict[str, datetime]) -> None:
    now = datetime.now(UTC)
    if now - state.get("housekeeping", datetime.min.replace(tzinfo=UTC)) < timedelta(hours=1):
        return
    state["housekeeping"] = now
    try:
        await housekeeping(now)
    except Exception:
        log.warning("housekeeping_failed", exc_info=True)


async def main_async() -> None:
    setup(get_settings())
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:  # pragma: no cover - Windows
            pass
    log.info("worker_started")
    reminder_state: dict[str, datetime] = {}
    while not stop.is_set():
        await maybe_send_reminders(reminder_state)
        try:
            busy = await run_one()
        except Exception:
            log.exception("worker_loop_error")
            busy = False
        await maybe_housekeep(reminder_state)
        if not busy:
            try:
                await asyncio.wait_for(stop.wait(), IDLE_SLEEP)
            except TimeoutError:
                pass
    await dispose()
    log.info("worker_stopped")


async def embedded_loop() -> None:
    """Worker loop running inside the API process; cancelled on shutdown."""
    log.info("embedded_worker_started")
    reminder_state: dict[str, datetime] = {}
    while True:
        await maybe_send_reminders(reminder_state)
        await maybe_housekeep(reminder_state)
        try:
            busy = await run_one()
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("embedded_worker_error")
            busy = False
        if not busy:
            await asyncio.sleep(IDLE_SLEEP)


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
