"""Account self-service: export everything you own, delete your account, delete a workspace."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy import select

from papertrail.api.deps import ACCESS_COOKIE, REFRESH_COOKIE, UserDep, WorkspaceDep
from papertrail.audit import audit
from papertrail.connectors.sync import revoke_and_delete
from papertrail.core.errors import Forbidden, Unauthorized
from papertrail.core.ratelimit import auth_limiter
from papertrail.core.security import verify_password
from papertrail.core.storage import get_store
from papertrail.db.models import AgentRun, Document, Membership, MemoryFact, Obligation, User, Workspace
from papertrail.db.session import global_session, scoped_session

router = APIRouter(tags=["account"])


class DeleteAccountIn(BaseModel):
    password: str = ""


async def _owned_workspaces(user_id: uuid.UUID) -> list[Workspace]:
    async with global_session() as s:
        return list((await s.execute(select(Workspace).where(Workspace.owner_id == user_id))).scalars().all())


async def _delete_workspace_data(workspace_id: uuid.UUID) -> None:
    await revoke_and_delete(workspace_id)  # give back Gmail access before the rows cascade away
    async with scoped_session(workspace_id) as s:
        keys = (
            (await s.execute(select(Document.blob_key).where(Document.workspace_id == workspace_id)))
            .scalars()
            .all()
        )
    store = get_store()
    for key in keys:
        await store.delete(key)
    async with global_session() as s:
        ws = await s.get(Workspace, workspace_id)
        if ws is not None:
            await s.delete(ws)  # cascades to every tenant row
            await s.commit()


@router.get("/account/export")
async def export_account(user: UserDep) -> Response:
    """Everything this account owns, as one JSON file (documents' extracted text, obligations, facts, runs)."""
    auth_limiter.hit(f"export:{user.id}")
    data: dict[str, Any] = {
        "exported_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "account": {"id": str(user.id), "email": user.email, "display_name": user.display_name},
        "workspaces": [],
    }
    for ws in await _owned_workspaces(user.id):
        async with scoped_session(ws.id) as s:
            docs = (await s.execute(select(Document).where(Document.workspace_id == ws.id))).scalars().all()
            obs = (
                (await s.execute(select(Obligation).where(Obligation.workspace_id == ws.id))).scalars().all()
            )
            facts = (
                (await s.execute(select(MemoryFact).where(MemoryFact.workspace_id == ws.id))).scalars().all()
            )
            runs = (await s.execute(select(AgentRun).where(AgentRun.workspace_id == ws.id))).scalars().all()
            data["workspaces"].append(
                {
                    "id": str(ws.id),
                    "name": ws.name,
                    "pack": ws.pack,
                    "documents": [
                        {
                            "id": str(d.id),
                            "filename": d.filename,
                            "mime": d.mime,
                            "uploaded": d.created_at,
                            "status": d.status,
                            "text": d.text,
                        }
                        for d in docs
                    ],
                    "obligations": [
                        {
                            "title": o.title,
                            "kind": o.kind,
                            "due_date": o.due_date,
                            "status": o.status,
                            "evidence": o.evidence_quote,
                            "document_id": str(o.document_id) if o.document_id else None,
                        }
                        for o in obs
                    ],
                    "facts": [f.text for f in facts],
                    "agent_runs": [
                        {"question": r.question, "answer": r.answer, "at": r.created_at} for r in runs
                    ],
                }
            )
    await audit("account.export", user_id=user.id)
    body = json.dumps(data, default=str, indent=2)
    return Response(
        body,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="papertrail-export.json"'},
    )


@router.delete("/account", status_code=204)
async def delete_account(user: UserDep, body: DeleteAccountIn, response: Response) -> None:
    """Permanently deletes the account, its workspaces, documents (including stored files) and sessions."""
    auth_limiter.hit(f"delete:{user.id}")
    async with global_session() as s:
        row = await s.get(User, user.id)
    if row is None:
        raise Unauthorized("Account not found")
    if not row.is_demo and not verify_password(body.password, row.password_hash):
        raise Forbidden("Password is incorrect", code="reauth_failed")
    for ws in await _owned_workspaces(user.id):
        await _delete_workspace_data(ws.id)
    async with global_session() as s:
        shared = (
            (await s.execute(select(Membership.workspace_id).where(Membership.user_id == user.id)))
            .scalars()
            .all()
        )
    for ws_id in shared:  # workspaces owned by others: revoke only this user's own mail connections
        await revoke_and_delete(ws_id, user_id=user.id)
    async with global_session() as s:
        row = await s.get(User, user.id)
        if row is not None:
            await s.delete(row)
            await s.commit()
    await audit("account.delete", user_id=user.id)
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth")


@router.delete("/workspaces/{workspace_id}", status_code=204)
async def delete_workspace(access: WorkspaceDep) -> None:
    if access.role != "owner":
        raise Forbidden("Only the owner can delete a workspace")
    async with global_session() as s:
        remaining = (
            (await s.execute(select(Membership).where(Membership.user_id == access.user.id))).scalars().all()
        )
    if len(remaining) <= 1:
        raise Forbidden("You need at least one workspace", code="last_workspace")
    await _delete_workspace_data(access.workspace_id)
    await audit("workspace.delete", user_id=access.user.id, workspace_id=access.workspace_id)
