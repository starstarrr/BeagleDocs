"""Workspaces, documents, profile facts."""

from __future__ import annotations

import hashlib
import uuid

from fastapi import APIRouter, File, UploadFile
from sqlalchemy import delete, func, select, update

from papertrail.api.deps import UserDep, WorkspaceDep
from papertrail.api.schemas import DocumentDetail, DocumentOut, FactIn, FactOut, WorkspaceIn, WorkspaceOut
from papertrail.audit import audit
from papertrail.core.config import get_settings
from papertrail.core.errors import Conflict, NotFound, PayloadTooLarge, UnsupportedMedia
from papertrail.core.ratelimit import upload_limiter
from papertrail.core.storage import get_store
from papertrail.db.models import Document, Membership, MemoryFact, Obligation, Workspace
from papertrail.db.session import global_session, scoped_session
from papertrail.ingestion.sniff import sniff
from papertrail.jobs.queue import enqueue
from papertrail.packs import get_pack

router = APIRouter(tags=["workspaces"])


@router.get("/workspaces", response_model=list[WorkspaceOut])
async def list_workspaces(user: UserDep) -> list[WorkspaceOut]:
    async with global_session() as s:
        rows = (
            await s.execute(
                select(Workspace, Membership.role)
                .join(Membership, Membership.workspace_id == Workspace.id)
                .where(Membership.user_id == user.id)
                .order_by(Workspace.created_at)
            )
        ).all()
    return [
        WorkspaceOut(
            id=w.id,
            name=w.name,
            pack=w.pack,
            timezone=w.timezone,
            role=r,
            starter_questions=list(get_pack(w.pack).starter_questions),
        )
        for w, r in rows
    ]


@router.post("/workspaces", response_model=WorkspaceOut, status_code=201)
async def create_workspace(body: WorkspaceIn, user: UserDep) -> WorkspaceOut:
    async with global_session() as s:
        count = (
            await s.execute(select(func.count()).select_from(Membership).where(Membership.user_id == user.id))
        ).scalar_one()
        if count >= 10:
            raise Conflict("Workspace limit reached", code="workspace_limit")
        ws = Workspace(name=body.name, pack=body.pack, timezone=body.timezone, owner_id=user.id)
        s.add(ws)
        await s.flush()
        s.add(Membership(user_id=user.id, workspace_id=ws.id, role="owner"))
        await s.commit()
    return WorkspaceOut(
        id=ws.id,
        name=ws.name,
        pack=ws.pack,
        timezone=ws.timezone,
        role="owner",
        starter_questions=list(get_pack(ws.pack).starter_questions),
    )


def _doc_out(d: Document, count: int = 0) -> DocumentOut:
    return DocumentOut(
        id=d.id,
        filename=d.filename,
        mime=d.mime,
        size_bytes=d.size_bytes,
        status=d.status,
        error_code=d.error_code,
        page_count=d.page_count,
        summary=d.summary,
        duplicate_of=d.duplicate_of,
        created_at=d.created_at,
        obligation_count=count,
    )


@router.get("/workspaces/{workspace_id}/documents", response_model=list[DocumentOut])
async def list_documents(access: WorkspaceDep) -> list[DocumentOut]:
    async with scoped_session(access.workspace_id) as s:
        counts = dict(
            (
                await s.execute(
                    select(Obligation.document_id, func.count())
                    .where(Obligation.workspace_id == access.workspace_id)
                    .group_by(Obligation.document_id)
                )
            ).all()
        )
        docs = (
            (
                await s.execute(
                    select(Document)
                    .where(Document.workspace_id == access.workspace_id)
                    .order_by(Document.created_at.desc())
                )
            )
            .scalars()
            .all()
        )
        return [_doc_out(d, counts.get(d.id, 0)) for d in docs]


@router.post("/workspaces/{workspace_id}/documents", response_model=DocumentOut, status_code=202)
async def upload_document(access: WorkspaceDep, file: UploadFile = File(...)) -> DocumentOut:
    access.require_write()
    upload_limiter.hit(f"upload:{access.user.id}")
    settings = get_settings()
    limit = settings.max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise PayloadTooLarge(f"Files are limited to {settings.max_upload_mb} MB")
    if not data:
        raise UnsupportedMedia("Empty file")
    filename = (file.filename or "document").replace("/", "_").replace("\\", "_")[:255]
    mime = sniff(data, filename)
    sha = hashlib.sha256(data).hexdigest()
    async with scoped_session(access.workspace_id) as s:
        count = (
            await s.execute(
                select(func.count()).select_from(Document).where(Document.workspace_id == access.workspace_id)
            )
        ).scalar_one()
        if count >= settings.max_documents_per_workspace:
            raise Conflict("Document limit reached for this workspace", code="document_limit")
        existing = (
            await s.execute(
                select(Document).where(Document.workspace_id == access.workspace_id, Document.sha256 == sha)
            )
        ).scalar_one_or_none()
        if existing is not None:
            return _doc_out(existing)
        doc_id = uuid.uuid4()
        key = f"{access.workspace_id}/{doc_id}"
        await get_store().put(key, data, mime)
        doc = Document(
            id=doc_id,
            workspace_id=access.workspace_id,
            uploaded_by=access.user.id,
            filename=filename,
            mime=mime,
            size_bytes=len(data),
            sha256=sha,
            blob_key=key,
        )
        s.add(doc)
        await s.flush()
        enqueue(s, "ingest_document", access.workspace_id, {"document_id": str(doc_id)})
        out = _doc_out(doc)
    await audit(
        "document.upload",
        user_id=access.user.id,
        workspace_id=access.workspace_id,
        target=str(doc_id),
        meta={"mime": mime, "bytes": len(data)},
    )
    return out


@router.get("/workspaces/{workspace_id}/documents/{document_id}", response_model=DocumentDetail)
async def get_document(access: WorkspaceDep, document_id: uuid.UUID) -> DocumentDetail:
    async with scoped_session(access.workspace_id) as s:
        doc = await s.get(Document, document_id)
        if doc is None or doc.workspace_id != access.workspace_id:
            raise NotFound("Document not found")
        obs = (
            (
                await s.execute(
                    select(Obligation)
                    .where(Obligation.document_id == document_id)
                    .order_by(Obligation.evidence_start)
                )
            )
            .scalars()
            .all()
        )
        base = _doc_out(doc, len(obs)).model_dump()
        return DocumentDetail(
            **base,
            text=doc.text,
            highlights=[
                {
                    "obligation_id": str(o.id),
                    "start": o.evidence_start,
                    "end": o.evidence_end,
                    "title": o.title,
                    "kind": o.kind,
                    "due_date": o.due_date.isoformat() if o.due_date else None,
                }
                for o in obs
                if o.evidence_start is not None
            ],
        )


@router.delete("/workspaces/{workspace_id}/documents/{document_id}", status_code=204)
async def delete_document(access: WorkspaceDep, document_id: uuid.UUID) -> None:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        doc = await s.get(Document, document_id)
        if doc is None or doc.workspace_id != access.workspace_id:
            raise NotFound("Document not found")
        key = doc.blob_key
        await s.delete(doc)
        await s.execute(
            update(Workspace)
            .where(Workspace.id == access.workspace_id)
            .values(index_version=Workspace.index_version + 1)
        )
    await get_store().delete(key)
    await audit(
        "document.delete", user_id=access.user.id, workspace_id=access.workspace_id, target=str(document_id)
    )


@router.post("/workspaces/{workspace_id}/documents/{document_id}/reprocess", status_code=202)
async def reprocess(access: WorkspaceDep, document_id: uuid.UUID) -> dict[str, str]:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        doc = await s.get(Document, document_id)
        if doc is None or doc.workspace_id != access.workspace_id:
            raise NotFound("Document not found")
        doc.status = "queued"
        await s.execute(
            delete(Obligation).where(Obligation.document_id == document_id, Obligation.source != "user")
        )
        enqueue(s, "ingest_document", access.workspace_id, {"document_id": str(document_id)})
    return {"status": "queued"}


@router.get("/workspaces/{workspace_id}/facts", response_model=list[FactOut])
async def list_facts(access: WorkspaceDep) -> list[FactOut]:
    async with scoped_session(access.workspace_id) as s:
        rows = (
            (
                await s.execute(
                    select(MemoryFact)
                    .where(MemoryFact.workspace_id == access.workspace_id)
                    .order_by(MemoryFact.created_at.desc())
                )
            )
            .scalars()
            .all()
        )
        return [FactOut(id=f.id, text=f.text, source=f.source, created_at=f.created_at) for f in rows]


@router.post("/workspaces/{workspace_id}/facts", response_model=FactOut, status_code=201)
async def add_fact(access: WorkspaceDep, body: FactIn) -> FactOut:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        f = MemoryFact(workspace_id=access.workspace_id, text=body.text.strip(), source="user")
        s.add(f)
        await s.flush()
        await s.refresh(f)
        return FactOut(id=f.id, text=f.text, source=f.source, created_at=f.created_at)


@router.delete("/workspaces/{workspace_id}/facts/{fact_id}", status_code=204)
async def delete_fact(access: WorkspaceDep, fact_id: uuid.UUID) -> None:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        await s.execute(
            delete(MemoryFact).where(MemoryFact.id == fact_id, MemoryFact.workspace_id == access.workspace_id)
        )
