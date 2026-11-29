"""One way in for every document, whatever its source (upload, Gmail, demo): sniff, limit, dedupe, store, queue."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail.core.config import get_settings
from papertrail.core.errors import Conflict, PayloadTooLarge, UnsupportedMedia
from papertrail.core.storage import get_store
from papertrail.db.models import Document
from papertrail.ingestion.sniff import sniff
from papertrail.jobs.queue import enqueue


@dataclass(frozen=True)
class Intake:
    document: Document
    created: bool  # False when the same bytes were already in the workspace


def safe_filename(name: str | None, fallback: str = "document") -> str:
    cleaned = (name or fallback).replace("/", "_").replace("\\", "_").replace("\x00", "").strip()
    return (cleaned or fallback)[:255]


async def create_document(
    session: AsyncSession, workspace_id: uuid.UUID, user_id: uuid.UUID | None, filename: str, data: bytes
) -> Intake:
    """Must run inside scoped_session(workspace_id). Raises PayloadTooLarge / UnsupportedMedia / Conflict."""
    settings = get_settings()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise PayloadTooLarge(f"Files are limited to {settings.max_upload_mb} MB")
    if not data:
        raise UnsupportedMedia("Empty file")
    filename = safe_filename(filename)
    mime = sniff(data, filename)
    sha = hashlib.sha256(data).hexdigest()
    existing = (
        await session.execute(
            select(Document).where(Document.workspace_id == workspace_id, Document.sha256 == sha)
        )
    ).scalar_one_or_none()
    if existing is not None:
        return Intake(existing, False)
    count = (
        await session.execute(
            select(func.count()).select_from(Document).where(Document.workspace_id == workspace_id)
        )
    ).scalar_one()
    if count >= settings.max_documents_per_workspace:
        raise Conflict("Document limit reached for this workspace", code="document_limit")
    doc_id = uuid.uuid4()
    key = f"{workspace_id}/{doc_id}"
    await get_store().put(key, data, mime)
    doc = Document(
        id=doc_id,
        workspace_id=workspace_id,
        uploaded_by=user_id,
        filename=filename,
        mime=mime,
        size_bytes=len(data),
        sha256=sha,
        blob_key=key,
    )
    session.add(doc)
    await session.flush()
    enqueue(session, "ingest_document", workspace_id, {"document_id": str(doc_id)})
    return Intake(doc, True)
