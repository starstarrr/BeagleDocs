"""sync_email job: pull matching Gmail messages into a workspace as documents (the email plus PDF/Word attachments).

Read-only, bounded (max messages per run, size limits, workspace document cap), idempotent (ImportedMessage).
Mail content is untrusted input like any upload: it goes through the same sniffing and the same pipeline.
"""

from __future__ import annotations

import email
import email.errors
import email.policy
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage

from sqlalchemy import select, update

from papertrail.connectors import google
from papertrail.core.config import get_settings
from papertrail.core.crypto import DecryptionError, decrypt
from papertrail.core.errors import Conflict, PayloadTooLarge, UnsupportedMedia
from papertrail.db.models import EmailConnection, ImportedMessage, Job, Workspace
from papertrail.db.session import global_session, scoped_session
from papertrail.ingestion.intake import create_document, safe_filename
from papertrail.jobs.queue import enqueue

log = logging.getLogger(__name__)

DEFAULT_QUERY = (
    "newer_than:60d -category:promotions -category:social "
    '(deadline OR due OR "no later than" OR application OR offer OR invoice OR tuition OR scholarship OR renewal '
    "OR permit OR appointment OR has:attachment)"
)
_ATTACHMENT_TYPES = (
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
)


@dataclass(frozen=True)
class SplitMessage:
    subject: str
    eml: bytes  # headers that matter + the readable body; attachments become their own documents
    attachments: list[tuple[str, bytes]]


def split_message(raw: bytes) -> SplitMessage:
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    compact = EmailMessage()
    for h in ("From", "To", "Date", "Subject", "Message-ID"):
        try:
            if msg[h]:
                compact[h] = str(msg[h]).replace("\r", " ").replace("\n", " ")
        except (ValueError, TypeError, IndexError, email.errors.MessageError):
            continue  # malformed header: drop it, keep the message
    body = msg.get_body(preferencelist=("plain", "html"))
    if body is not None:
        try:
            content = str(body.get_content())
        except (LookupError, ValueError):
            content = ""
        compact.set_content(content, subtype="html" if body.get_content_type() == "text/html" else "plain")
    else:
        compact.set_content("")
    attachments: list[tuple[str, bytes]] = []
    for part in msg.iter_attachments():
        name = part.get_filename()
        ctype = part.get_content_type()
        if not name or (ctype not in _ATTACHMENT_TYPES and not name.lower().endswith((".pdf", ".docx"))):
            continue
        payload = part.get_payload(decode=True)
        if isinstance(payload, bytes) and payload:
            attachments.append((name, payload))
    return SplitMessage(
        str(msg["Subject"] or "Email")[:120], compact.as_bytes(policy=email.policy.SMTP), attachments
    )


async def _mark(connection_id: uuid.UUID, workspace_id: uuid.UUID, **values: object) -> None:
    async with scoped_session(workspace_id) as s:
        conn = await s.get(EmailConnection, connection_id)
        if conn is not None:
            for k, v in values.items():
                setattr(conn, k, v)


async def sync_connection(workspace_id: uuid.UUID, connection_id: uuid.UUID) -> dict[str, int]:
    settings = get_settings()
    async with scoped_session(workspace_id) as s:
        conn = await s.get(EmailConnection, connection_id)
        if conn is None or conn.status == "revoked":
            return {"skipped": 1}
        enc, query, user_id = conn.refresh_token_enc, conn.query, conn.user_id
        seen = set(
            (
                await s.execute(
                    select(ImportedMessage.provider_message_id).where(
                        ImportedMessage.connection_id == connection_id
                    )
                )
            )
            .scalars()
            .all()
        )
    try:
        access = await google.refresh(decrypt(enc, context=str(connection_id)))
        ids = await google.list_message_ids(access, query, settings.email_sync_max_messages)
    except (google.ReauthRequired, DecryptionError):
        await _mark(
            connection_id, workspace_id, status="error", last_error="Reconnect Gmail to keep importing"
        )
        return {"reconnect": 1}

    imported = documents = 0
    for mid in [m for m in ids if m not in seen]:
        try:
            raw = await google.get_raw_message(access, mid)
        except google.ReauthRequired:
            await _mark(
                connection_id, workspace_id, status="error", last_error="Reconnect Gmail to keep importing"
            )
            break
        created = 0
        async with scoped_session(workspace_id) as s:
            split = split_message(raw)
            parts = [(f"{safe_filename(split.subject, 'Email')}.eml", split.eml), *split.attachments]
            for name, data in parts:
                try:
                    if (await create_document(s, workspace_id, user_id, name, data)).created:
                        created += 1
                except (PayloadTooLarge, UnsupportedMedia):
                    continue  # skip this part, keep the rest of the message
                except Conflict:
                    break  # workspace document cap reached
            s.add(
                ImportedMessage(
                    workspace_id=workspace_id,
                    connection_id=connection_id,
                    provider_message_id=mid,
                    documents=created,
                )
            )
        imported += 1
        documents += created
    async with scoped_session(workspace_id) as s:
        conn = await s.get(EmailConnection, connection_id)
        if conn is not None:
            conn.last_sync_at = datetime.now(UTC)
            conn.imported_count += documents
            if conn.status == "active":
                conn.last_error = None
    log.info("email_sync_done", extra={"messages": imported, "documents": documents})
    return {"messages": imported, "documents": documents}


async def enqueue_due_syncs() -> int:
    """Queue a sync for every active connection not synced in the last N hours and not already queued."""
    cutoff = datetime.now(UTC) - timedelta(hours=get_settings().email_sync_every_hours)
    queued = 0
    async with global_session() as s:
        pending = set(
            (
                await s.execute(
                    select(Job.payload["connection_id"].astext).where(
                        Job.kind == "sync_email", Job.status.in_(["queued", "running"])
                    )
                )
            )
            .scalars()
            .all()
        )
        workspaces = (
            (await s.execute(select(Workspace.id).where(Workspace.email_sync.is_(True)))).scalars().all()
        )
    for ws in workspaces:
        async with scoped_session(ws) as s:
            conns = (
                (await s.execute(select(EmailConnection).where(EmailConnection.workspace_id == ws)))
                .scalars()
                .all()
            )
            for c in conns:
                if (
                    c.status != "active"
                    or str(c.id) in pending
                    or (c.last_sync_at and c.last_sync_at > cutoff)
                ):
                    continue
                enqueue(s, "sync_email", ws, {"connection_id": str(c.id)})
                queued += 1
        if not conns:
            async with global_session() as s:
                await s.execute(update(Workspace).where(Workspace.id == ws).values(email_sync=False))
                await s.commit()
    return queued


async def revoke_and_delete(
    workspace_id: uuid.UUID, connection_id: uuid.UUID | None = None, user_id: uuid.UUID | None = None
) -> int:
    """Revoke at Google, then delete: one connection, a user's connections, or every connection in the workspace."""
    async with scoped_session(workspace_id) as s:
        q = select(EmailConnection).where(EmailConnection.workspace_id == workspace_id)
        if connection_id is not None:
            q = q.where(EmailConnection.id == connection_id)
        if user_id is not None:
            q = q.where(EmailConnection.user_id == user_id)
        conns = (await s.execute(q)).scalars().all()
        for c in conns:
            try:
                await google.revoke(decrypt(c.refresh_token_enc, context=str(c.id)))
            except DecryptionError:
                pass
            await s.delete(c)
    return len(conns)
