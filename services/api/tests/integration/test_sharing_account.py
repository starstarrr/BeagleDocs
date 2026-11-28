"""Workspace sharing roles and account self-service (export, delete with re-auth), under RLS."""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest

pytestmark = pytest.mark.integration
PW = "correct horse battery"


async def _register(client: Any, tag: str) -> tuple[str, str]:
    email = f"{tag}-{uuid.uuid4().hex[:6]}@example.com"
    r = await client.post("/api/auth/register", json={"email": email, "password": PW, "display_name": tag})
    assert r.status_code == 201, r.text
    return email, str((await client.get("/api/workspaces")).json()[0]["id"])


async def _login(client: Any, email: str) -> None:
    client.cookies.clear()
    r = await client.post("/api/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text


async def test_viewer_can_read_but_not_write(client: Any) -> None:
    viewer_email, _ = await _register(client, "viewer")
    owner_email, ws = await _register(client, "owner")
    await client.post(
        f"/api/workspaces/{ws}/obligations", json={"title": "Shared task", "due_date": "2030-01-01"}
    )
    r = await client.post(f"/api/workspaces/{ws}/members", json={"email": viewer_email, "role": "viewer"})
    assert r.status_code == 201
    assert (
        await client.post(f"/api/workspaces/{ws}/members", json={"email": viewer_email})
    ).status_code == 409
    assert (await client.post(f"/api/workspaces/{ws}/members", json={"email": "nobody@example.com"})).json()[
        "error"
    ]["code"] == "user_not_found"

    await _login(client, viewer_email)
    workspaces = {w["id"]: w["role"] for w in (await client.get("/api/workspaces")).json()}
    assert workspaces[ws] == "viewer"
    plan = (await client.get(f"/api/workspaces/{ws}/plan")).json()
    assert [o["title"] for o in plan["obligations"]] == ["Shared task"]
    assert (await client.post(f"/api/workspaces/{ws}/obligations", json={"title": "x"})).status_code == 403
    r = await client.post(
        f"/api/workspaces/{ws}/documents", files={"file": ("a.txt", b"Pay rent by January 5, 2030.")}
    )
    assert r.status_code == 403
    assert (
        await client.post(f"/api/workspaces/{ws}/members", json={"email": owner_email})
    ).status_code == 403
    members = (await client.get(f"/api/workspaces/{ws}/members")).json()
    owner_row = next(m for m in members if m["role"] == "owner")
    assert owner_row["email"] == ""  # viewers do not see other members' emails
    # Viewer's agent gets read-only tools: asking for an email must not create an approval.
    r = await client.post(
        f"/api/workspaces/{ws}/agent/ask", json={"question": "Draft an email to my landlord"}
    )
    tools = [
        json.loads(line[6:])["tool"]
        for line in r.text.splitlines()
        if line.startswith("data: ") and '"tool_call"' in line
    ]
    assert "propose_email" not in tools
    assert (await client.get(f"/api/workspaces/{ws}/approvals")).json() == []
    # Viewer can leave.
    me = (await client.get("/api/auth/me")).json()["id"]
    assert (await client.delete(f"/api/workspaces/{ws}/members/{me}")).status_code == 204
    assert (await client.get(f"/api/workspaces/{ws}/plan")).status_code == 404


async def test_export_and_delete_account(client: Any) -> None:
    email, ws = await _register(client, "leaver")
    await client.post(
        f"/api/workspaces/{ws}/documents",
        files={"file": ("lease.txt", b"Please sign and return the lease renewal by March 3, 2030.")},
    )
    from papertrail.worker import run_one

    while await run_one():
        pass
    export = await client.get("/api/account/export")
    assert export.status_code == 200 and "attachment" in export.headers["content-disposition"]
    data = export.json()
    assert data["account"]["email"] == email
    assert data["workspaces"][0]["documents"][0]["filename"] == "lease.txt"
    assert data["workspaces"][0]["obligations"]

    assert (await client.request("DELETE", "/api/account", json={"password": "wrong"})).status_code == 403
    assert (await client.request("DELETE", "/api/account", json={"password": PW})).status_code == 204
    assert (await client.get("/api/auth/me")).status_code == 401
    client.cookies.clear()
    assert (await client.post("/api/auth/login", json={"email": email, "password": PW})).status_code == 401


async def test_workspace_delete_keeps_last_one(client: Any) -> None:
    _, ws = await _register(client, "ws")
    assert (await client.delete(f"/api/workspaces/{ws}")).json()["error"]["code"] == "last_workspace"
    r = await client.post("/api/workspaces", json={"name": "Personal", "pack": "personal"})
    second = r.json()["id"]
    assert (await client.delete(f"/api/workspaces/{second}")).status_code == 204
    assert (await client.get(f"/api/workspaces/{second}/plan")).status_code == 404
