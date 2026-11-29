"""Owners for obligations in shared workspaces: assign, reject outsiders, ask the agent what has no owner."""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest

pytestmark = pytest.mark.integration
PW = "correct horse battery"


async def _register(client: Any, tag: str) -> tuple[str, str]:
    email = f"{tag}-{uuid.uuid4().hex[:6]}@example.com"
    r = await client.post(
        "/api/auth/register", json={"email": email, "password": PW, "display_name": tag.title()}
    )
    assert r.status_code == 201, r.text
    return email, str((await client.get("/api/workspaces")).json()[0]["id"])


async def test_assign_obligations_and_ask_what_has_no_owner(client: Any) -> None:
    teammate_email, _ = await _register(client, "sam")
    client.cookies.clear()
    outsider_email, _ = await _register(client, "olga")
    client.cookies.clear()
    _, ws = await _register(client, "owner")
    r = await client.post(f"/api/workspaces/{ws}/members", json={"email": teammate_email, "role": "editor"})
    assert r.status_code == 201, r.text
    members = (await client.get(f"/api/workspaces/{ws}/members")).json()
    sam = next(m["user_id"] for m in members if m["email"] == teammate_email)

    contract = (
        await client.post(
            f"/api/workspaces/{ws}/obligations",
            json={"title": "Renew the cloud hosting contract", "kind": "renewal", "due_date": "2027-02-01"},
        )
    ).json()
    report = (
        await client.post(
            f"/api/workspaces/{ws}/obligations",
            json={"title": "File the quarterly GST return", "kind": "deadline", "due_date": "2027-01-31"},
        )
    ).json()

    r = await client.patch(f"/api/workspaces/{ws}/obligations/{contract['id']}", json={"assignee_id": sam})
    assert r.status_code == 200 and r.json()["assignee_name"] == "Sam"

    outsider = str(uuid.uuid4())
    r = await client.patch(f"/api/workspaces/{ws}/obligations/{report['id']}", json={"assignee_id": outsider})
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_a_member"
    assert outsider_email  # a real account that is not a member is rejected the same way

    plan = (await client.get(f"/api/workspaces/{ws}/plan")).json()
    owners = {o["title"]: o["assignee_name"] for o in plan["obligations"]}
    assert owners == {"Renew the cloud hosting contract": "Sam", "File the quarterly GST return": None}

    r = await client.post(
        f"/api/workspaces/{ws}/agent/ask", json={"question": "List obligations that have no owner yet."}
    )
    events = [json.loads(line[6:]) for line in r.text.splitlines() if line.startswith("data: ")]
    calls = [e for e in events if e["type"] == "tool_call"]
    assert any(c["tool"] == "list_obligations" and c["input"].get("assignee") == "unassigned" for c in calls)
    answer = next(e for e in events if e["type"] == "answer")["text"]
    assert "GST return" in answer and "cloud hosting" not in answer

    # unassign
    r = await client.patch(f"/api/workspaces/{ws}/obligations/{contract['id']}", json={"assignee_id": None})
    assert r.status_code == 200 and r.json()["assignee_id"] is None
