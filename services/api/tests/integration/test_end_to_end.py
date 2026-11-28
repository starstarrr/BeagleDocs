"""End-to-end through the HTTP API with the offline provider: upload → worker → plan → agent → approval."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from papertrail.demo import rendered_fixtures

pytestmark = pytest.mark.integration


async def _register(client: Any, email: str) -> str:
    r = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "correct horse battery", "display_name": "Test"},
    )
    assert r.status_code == 201, r.text
    ws = (await client.get("/api/workspaces")).json()
    return str(ws[0]["id"])


async def _drain_jobs() -> int:
    from papertrail.worker import run_one

    n = 0
    while await run_one():
        n += 1
    return n


def _sse(body: str) -> list[dict[str, Any]]:
    return [json.loads(line[6:]) for line in body.splitlines() if line.startswith("data: ")]


async def test_full_flow(client: Any) -> None:
    ws = await _register(client, f"alex-{uuid.uuid4().hex[:6]}@example.com")
    today = datetime.now(UTC).date()
    for name, data in rendered_fixtures(today):
        r = await client.post(f"/api/workspaces/{ws}/documents", files={"file": (name, data)})
        assert r.status_code == 202, r.text
    assert await _drain_jobs() == 7

    docs = (await client.get(f"/api/workspaces/{ws}/documents")).json()
    assert all(d["status"] == "ready" for d in docs), docs
    dupes = [d for d in docs if d["duplicate_of"]]
    assert [d["filename"] for d in dupes] == ["tuition_statement_forwarded.txt"]

    plan = (await client.get(f"/api/workspaces/{ws}/plan")).json()
    titles = " | ".join(o["title"] for o in plan["obligations"])
    assert plan["stats"]["open"] >= 8, titles
    assert any(o["kind"] == "payment" and o["amount"] == 8420.5 for o in plan["obligations"]), titles
    for o in plan["obligations"]:  # evidence contract: every quote is real text at the stated offsets
        detail = (await client.get(f"/api/workspaces/{ws}/documents/{o['document_id']}")).json()
        assert detail["text"][o["evidence_start"] : o["evidence_end"]] == o["evidence_quote"]
    kinds = {c["kind"] for c in plan["conflicts"]}
    assert "overload" in kinds or "infeasible" in kinds, plan["conflicts"]

    r = await client.post(
        f"/api/workspaces/{ws}/agent/ask", json={"question": "What should I do in the next two weeks?"}
    )
    events = _sse(r.text)
    types = [e["type"] for e in events]
    assert types[0] == "start" and types[-1] == "done"
    assert "tool_call" in types
    answer = next(e for e in events if e["type"] == "answer")
    assert "Tuition" in answer["text"] or "tuition" in answer["text"]

    r = await client.post(
        f"/api/workspaces/{ws}/agent/ask", json={"question": "When is the scholarship due?"}
    )
    answer = next(e for e in _sse(r.text) if e["type"] == "answer")
    assert answer["citations"], answer

    graph = (await client.get(f"/api/workspaces/{ws}/graph")).json()
    assert {n["type"] for n in graph["nodes"]} >= {"document", "obligation"}

    ics = await client.get(f"/api/workspaces/{ws}/calendar.ics")
    assert ics.text.startswith("BEGIN:VCALENDAR")


async def test_approval_requires_user_decision(client: Any) -> None:
    ws = await _register(client, f"hitl-{uuid.uuid4().hex[:6]}@example.com")
    r = await client.post(
        f"/api/workspaces/{ws}/obligations",
        json={"title": "Pay rent", "kind": "payment", "due_date": "2030-01-01"},
    )
    oid = r.json()["id"]
    from papertrail.agent.tools import TOOL_BY_NAME, ToolContext
    from papertrail.db.session import scoped_session

    async with scoped_session(uuid.UUID(ws)) as s:
        me = (await client.get("/api/auth/me")).json()
        ctx = ToolContext(
            session=s,
            workspace_id=uuid.UUID(ws),
            user_id=uuid.UUID(me["id"]),
            run_id=None,  # type: ignore[arg-type]
            today=datetime.now(UTC).date(),
        )
        res = await TOOL_BY_NAME["propose_status_change"].handler(
            ctx, {"obligation_id": oid, "status": "done"}
        )
    assert "approval" in res.content.lower()
    pending = (await client.get(f"/api/workspaces/{ws}/approvals")).json()
    assert len(pending) == 1
    plan = (await client.get(f"/api/workspaces/{ws}/plan")).json()
    assert any(o["id"] == oid for o in plan["obligations"])  # not changed before approval
    r = await client.post(f"/api/workspaces/{ws}/approvals/{pending[0]['id']}/approve")
    assert r.json()["status"] == "executed"
    plan = (await client.get(f"/api/workspaces/{ws}/plan")).json()
    assert not any(o["id"] == oid for o in plan["obligations"])  # done items leave the open plan
    r = await client.post(f"/api/workspaces/{ws}/approvals/{pending[0]['id']}/approve")
    assert r.status_code == 409


async def test_tenant_isolation(client: Any) -> None:
    ws_a = await _register(client, f"a-{uuid.uuid4().hex[:6]}@example.com")
    await client.post(f"/api/workspaces/{ws_a}/obligations", json={"title": "Secret A task"})
    await client.post("/api/auth/logout")
    ws_b = await _register(client, f"b-{uuid.uuid4().hex[:6]}@example.com")
    # HTTP layer: B cannot see A's workspace (404, not 403, so existence is not revealed)
    assert (await client.get(f"/api/workspaces/{ws_a}/plan")).status_code == 404
    assert (await client.get(f"/api/workspaces/{ws_b}/plan")).status_code == 200
    # Database layer: even a query that forgets the WHERE clause only sees the bound workspace (RLS)
    from sqlalchemy import select

    from papertrail.db.models import Obligation
    from papertrail.db.session import global_session, scoped_session

    async with scoped_session(uuid.UUID(ws_b)) as s:
        titles = (await s.execute(select(Obligation.title))).scalars().all()
    assert "Secret A task" not in titles
    async with global_session() as s:  # no workspace bound at all: RLS returns nothing
        assert (await s.execute(select(Obligation.title))).scalars().all() == []


async def test_auth_hardening(client: Any) -> None:
    await _register(client, "dup@example.com")
    r = await client.post(
        "/api/auth/register", json={"email": "dup@example.com", "password": "x" * 12, "display_name": "D"}
    )
    assert r.status_code == 409
    r = await client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": "wrong-password"}
    )
    assert r.status_code == 401 and r.json()["error"]["code"] == "invalid_credentials"
    # CSRF: cookie-authenticated write without the header is refused
    r = await client.post("/api/workspaces", json={"name": "x"}, headers={"x-papertrail-csrf": "0"})
    assert r.status_code == 403
    # refresh rotation + reuse detection
    old = client.cookies.get("pt_refresh")
    assert (await client.post("/api/auth/refresh")).status_code == 204
    client.cookies.set("pt_refresh", old, path="/api/auth")
    assert (await client.post("/api/auth/refresh")).status_code == 401


async def test_upload_rejects_bad_files(client: Any) -> None:
    ws = await _register(client, f"up-{uuid.uuid4().hex[:6]}@example.com")
    r = await client.post(
        f"/api/workspaces/{ws}/documents", files={"file": ("x.exe", b"MZ\x90\x00\x03\x00binary")}
    )
    assert r.status_code == 415
    r = await client.post(f"/api/workspaces/{ws}/documents", files={"file": ("e.txt", b"")})
    assert r.status_code == 415


async def test_metrics_endpoint_exposes_bounded_route_labels(client: Any) -> None:
    await _register(client, f"m-{uuid.uuid4().hex[:6]}@example.com")
    body = (await client.get("/metrics")).text
    assert "papertrail_http_requests_total" in body
    assert 'route="/api/workspaces/{workspace_id}/plan"' in body or 'route="/api/workspaces"' in body
    assert "papertrail_jobs_total" in body or "papertrail_agent_runs_total" in body
    # raw ids never become label values (cardinality + privacy)
    import re

    assert not re.search(r'route="[^"]*[0-9a-f]{8}-[0-9a-f]{4}', body)
