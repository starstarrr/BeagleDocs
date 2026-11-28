"""Agent endpoint (Server-Sent Events) and human-in-the-loop approvals."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from urllib.parse import quote

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail.agent.loop import run_agent
from papertrail.api.deps import WorkspaceDep
from papertrail.api.obligations import ics_calendar, local_today
from papertrail.api.schemas import ApprovalOut, AskIn
from papertrail.audit import audit
from papertrail.core.errors import Conflict, NotFound
from papertrail.core.ratelimit import agent_limiter
from papertrail.db.models import AgentRun, Approval, Obligation
from papertrail.db.session import scoped_session

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["agent"])


@router.post("/agent/ask")
async def ask(access: WorkspaceDep, body: AskIn) -> StreamingResponse:
    agent_limiter.hit(f"agent:{access.user.id}")
    today = local_today(access.timezone)

    async def stream() -> AsyncIterator[str]:
        async for event in run_agent(
            access.workspace_id,
            access.user.id,
            body.question,
            body.history,
            today,
            read_only=access.role == "viewer",
        ):
            yield f"event: {event['type']}\ndata: {json.dumps(event, default=str)}\n\n"

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.get("/agent/runs")
async def runs(access: WorkspaceDep) -> list[dict[str, object]]:
    async with scoped_session(access.workspace_id) as s:
        rows = (
            (
                await s.execute(
                    select(AgentRun)
                    .where(AgentRun.workspace_id == access.workspace_id)
                    .order_by(AgentRun.created_at.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        return [
            {
                "id": str(r.id),
                "question": r.question,
                "answer": r.answer,
                "status": r.status,
                "citations": r.citations,
                "steps": r.steps,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]


def _approval_out(a: Approval) -> ApprovalOut:
    return ApprovalOut(
        id=a.id,
        action=a.action,
        title=a.title,
        payload=a.payload,
        status=a.status,
        result=a.result,
        created_at=a.created_at,
    )


@router.get("/approvals", response_model=list[ApprovalOut])
async def list_approvals(access: WorkspaceDep, status: str = "pending") -> list[ApprovalOut]:
    async with scoped_session(access.workspace_id) as s:
        rows = (
            (
                await s.execute(
                    select(Approval)
                    .where(Approval.workspace_id == access.workspace_id, Approval.status == status)
                    .order_by(Approval.created_at.desc())
                    .limit(50)
                )
            )
            .scalars()
            .all()
        )
        return [_approval_out(a) for a in rows]


@router.post("/approvals/{approval_id}/{decision}", response_model=ApprovalOut)
async def decide(access: WorkspaceDep, approval_id: uuid.UUID, decision: str) -> ApprovalOut:
    """Only an authenticated workspace editor can approve; the agent can never call this."""
    access.require_write()
    if decision not in ("approve", "reject"):
        raise NotFound("Unknown decision")
    async with scoped_session(access.workspace_id) as s:
        a = (
            await s.execute(
                select(Approval)
                .where(Approval.id == approval_id, Approval.workspace_id == access.workspace_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if a is None:
            raise NotFound("Approval not found")
        if a.status != "pending":
            raise Conflict("Already decided")
        a.decided_by = access.user.id
        a.decided_at = datetime.now(UTC)
        if decision == "reject":
            a.status = "rejected"
        else:
            a.result = await _execute(s, access.workspace_id, access.timezone, a)
            a.status = "executed"
        out = _approval_out(a)
    await audit(
        f"approval.{decision}",
        user_id=access.user.id,
        workspace_id=access.workspace_id,
        target=str(approval_id),
        meta={"action": out.action},
    )
    return out


async def _execute(s: AsyncSession, workspace_id: uuid.UUID, tz: str, a: Approval) -> dict[str, object]:
    """Executes an approved action. Nothing here sends data to third parties on its own: emails become a
    mailto: link the user opens in their mail app, calendar exports become a downloadable .ics."""
    session = s  # AsyncSession
    if a.action == "send_email":
        p = a.payload
        link = (
            f"mailto:{quote(str(p.get('to', '')))}?subject={quote(str(p.get('subject', '')))}"
            f"&body={quote(str(p.get('body', '')))}"
        )
        return {"mailto": link[:8000]}
    if a.action == "export_calendar":
        ids = [uuid.UUID(i) for i in a.payload.get("obligation_ids", [])]
        obs = (
            (
                await session.execute(
                    select(Obligation).where(Obligation.workspace_id == workspace_id, Obligation.id.in_(ids))
                )
            )
            .scalars()
            .all()
        )
        return {"ics": ics_calendar(list(obs), tz), "count": len(obs)}
    if a.action == "update_obligation":
        o = await session.get(Obligation, uuid.UUID(str(a.payload["obligation_id"])))
        if o is None or o.workspace_id != workspace_id:
            return {"error": "obligation no longer exists"}
        o.status = str(a.payload["status"])
        return {"obligation_id": str(o.id), "status": o.status}
    return {"error": "unknown action"}
