"""ingest_document job: parse → dedup → chunk → embed → extract (+verify) → bump index version."""

from __future__ import annotations

import asyncio
import io
import logging
import time
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select, update

from papertrail import engine, metrics
from papertrail.categories.service import classify
from papertrail.core.config import get_settings
from papertrail.core.errors import AppError, UpstreamError
from papertrail.core.storage import get_store
from papertrail.db.models import Chunk, Document, User, Workspace
from papertrail.db.session import global_session, scoped_session
from papertrail.extraction.service import persist_extraction, run_extraction
from papertrail.ingestion.chunker import chunk_pages
from papertrail.ingestion.ocr import get_ocr
from papertrail.ingestion.parsers import ParsedDocument, ParseError, from_ocr_pages, parse
from papertrail.ingestion.sniff import PDF
from papertrail.llm.gateway import get_gateway
from papertrail.metrics import span

log = logging.getLogger(__name__)
DUPLICATE_HAMMING = 3  # certain duplicate
CANDIDATE_HAMMING = 14  # possible duplicate: confirmed with shingle containment
CONTAINMENT = 0.8


def _shingles(text: str) -> set[str]:
    toks = engine.tokenize(text)
    return {" ".join(toks[i : i + 3]) for i in range(max(1, len(toks) - 2))}


def is_near_duplicate(fp_a: int, text_a: str, fp_b: int, text_b: str) -> bool:
    """SimHash prefilter, then containment of word 3-shingles (handles short docs and forwarded copies,
    where a few changed words flip many SimHash bits)."""
    mask = (1 << 64) - 1
    dist = engine.hamming(fp_a & mask, fp_b & mask)
    if dist <= DUPLICATE_HAMMING:
        return True
    if dist > CANDIDATE_HAMMING:
        return False
    a, b = _shingles(text_a), _shingles(text_b)
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= CONTAINMENT


PARSE_TIMEOUT_S = 60


class PermanentFailure(AppError):
    """Not worth retrying (bad file); the document is marked failed with this code."""


def _to_signed64(n: int) -> int:
    return n - (1 << 64) if n >= (1 << 63) else n


async def _uploaded_by_demo(user_id: uuid.UUID | None) -> bool:
    if user_id is None:
        return False
    async with global_session() as s:
        user = await s.get(User, user_id)
    return bool(user and user.is_demo)


async def ingest_document(workspace_id: uuid.UUID, document_id: uuid.UUID) -> dict[str, object]:
    settings = get_settings()
    started = time.perf_counter()
    async with scoped_session(workspace_id) as s:
        doc = await s.get(Document, document_id)
        if doc is None:
            return {"skipped": "missing"}
        ws = await s.get(Workspace, workspace_id)
        doc.status = "processing"
        blob_key, mime, uploaded_by = doc.blob_key, doc.mime, doc.uploaded_by
        pack = ws.pack if ws else "student"

    try:
        data = await get_store().get(blob_key)
        parsed = await asyncio.wait_for(
            asyncio.to_thread(parse, data, mime, settings.max_pages), PARSE_TIMEOUT_S
        )
    except ParseError as e:
        if e.code != "no_text":
            await _mark_failed(workspace_id, document_id, e.code)
            raise PermanentFailure(e.message, code=e.code) from e
        parsed = await _ocr(workspace_id, document_id, data, mime, uploaded_by)
    except TimeoutError as e:
        await _mark_failed(workspace_id, document_id, "parse_timeout")
        raise PermanentFailure("Parsing took too long", code="parse_timeout") from e

    text = parsed.text
    fingerprint = _to_signed64(engine.simhash(text))
    with span("ingest.chunk", pages=len(parsed.pages)):
        chunks = chunk_pages(parsed.pages)
    try:
        vectors: list[list[float] | None] = list(await get_gateway().embed([c.text for c in chunks]))
    except UpstreamError:
        vectors: list[list[float] | None] = [None] * len(chunks)  # type: ignore[no-redef]  # BM25 still works; a re-embed job can fill these later
    anchor = parsed.doc_date or datetime.now(UTC).date()

    async with scoped_session(workspace_id) as s:
        doc = await s.get(Document, document_id)
        if doc is None:
            return {"skipped": "deleted"}
        others = (
            await s.execute(
                select(Document.id, Document.simhash, Document.text).where(
                    Document.workspace_id == workspace_id,
                    Document.id != document_id,
                    Document.status == "ready",
                    Document.simhash.is_not(None),
                    Document.duplicate_of.is_(None),
                )
            )
        ).all()
        duplicate_of = next(
            (oid for oid, h, t in others if h is not None and is_near_duplicate(fingerprint, text, h, t)),
            None,
        )
        doc.text = text
        doc.page_count = len(parsed.pages)
        doc.simhash = fingerprint
        doc.doc_date = parsed.doc_date
        doc.duplicate_of = duplicate_of
        await s.execute(delete(Chunk).where(Chunk.document_id == document_id))
        for i, (c, v) in enumerate(zip(chunks, vectors, strict=True)):
            s.add(
                Chunk(
                    workspace_id=workspace_id,
                    document_id=document_id,
                    ordinal=i,
                    page=c.page,
                    char_start=c.start,
                    char_end=c.end,
                    text=c.text,
                    embedding=v,
                )
            )
        await s.flush()

    stats = None
    if duplicate_of is None:
        with span("ingest.extract", chars=len(text)):
            extraction, source = await run_extraction(
                text,
                anchor,
                pack,
                user_id=uploaded_by,
                workspace_id=workspace_id,
                use_model=settings.demo_uses_model or not await _uploaded_by_demo(uploaded_by),
            )
        async with scoped_session(workspace_id) as s:
            doc = await s.get(Document, document_id)
            if doc is None:
                return {"skipped": "deleted"}
            stats = await persist_extraction(s, doc, extraction, source, anchor)
        with span("ingest.classify"):
            try:
                # Sort this document's new items (and anything else still unsorted) into categories.
                await classify(
                    workspace_id,
                    use_model=settings.demo_uses_model or not await _uploaded_by_demo(uploaded_by),
                    user_id=uploaded_by,
                )
            except Exception:  # a failed sort leaves items unsorted; the document is still ready
                log.warning("classify_failed", exc_info=True)

    async with scoped_session(workspace_id) as s:
        await s.execute(
            update(Document).where(Document.id == document_id).values(status="ready", error_code=None)
        )
        await s.execute(
            update(Workspace)
            .where(Workspace.id == workspace_id)
            .values(index_version=Workspace.index_version + 1)
        )
    result: dict[str, object] = {
        "chunks": len(chunks),
        "duplicate_of": str(duplicate_of) if duplicate_of else None,
        "ms": round((time.perf_counter() - started) * 1000),
    }
    if stats:
        result.update(
            proposed=stats.proposed,
            kept=stats.kept,
            rejected_evidence=stats.rejected_evidence,
            source=stats.source,
        )
    metrics.INGEST_SECONDS.observe(time.perf_counter() - started)
    log.info("document_ingested", extra=result)
    return result


async def _ocr(
    workspace_id: uuid.UUID, document_id: uuid.UUID, data: bytes, mime: str, user_id: uuid.UUID | None
) -> ParsedDocument:
    """Scanned PDF or photo: OCR it if configured. Transient OCR errors propagate so the job retries."""
    settings = get_settings()
    client = get_ocr()
    if client is None:
        await _mark_failed(workspace_id, document_id, "ocr_not_configured")
        raise PermanentFailure("This looks like a scan; OCR is not configured", code="ocr_not_configured")
    pages = 1
    if mime == PDF:
        from pypdf import PdfReader

        pages = len(PdfReader(io.BytesIO(data)).pages)
        if pages > settings.ocr_max_pages:
            await _mark_failed(workspace_id, document_id, "too_many_pages")
            raise PermanentFailure("Too many pages to OCR", code="too_many_pages")
    await get_gateway().charge(
        user_id=user_id,
        workspace_id=workspace_id,
        model="docintel-read",
        purpose="ocr",
        tokens_in=1000 * (pages if mime == PDF else 1),
    )
    try:
        return from_ocr_pages(await client.read(data, mime))
    except ParseError as e:
        await _mark_failed(workspace_id, document_id, e.code)
        raise PermanentFailure(e.message, code=e.code) from e


async def _mark_failed(workspace_id: uuid.UUID, document_id: uuid.UUID, code: str) -> None:
    async with scoped_session(workspace_id) as s:
        await s.execute(
            update(Document).where(Document.id == document_id).values(status="failed", error_code=code)
        )
