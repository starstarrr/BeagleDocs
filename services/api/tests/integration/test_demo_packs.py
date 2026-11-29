"""The demo gives every visitor three workspaces (Student, Personal, Business) built from fixed documents."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

pytestmark = pytest.mark.integration


async def test_demo_has_personal_and_business_workspaces(client: Any) -> None:
    from papertrail.core import ratelimit
    from papertrail.worker import run_one

    ratelimit.demo_limiter._hits.clear()
    assert (await client.post("/api/auth/demo")).status_code == 201
    while await run_one():
        pass
    spaces = {w["pack"]: w for w in (await client.get("/api/workspaces")).json()}
    assert set(spaces) == {"student", "personal", "business"}

    personal = (await client.get(f"/api/workspaces/{spaces['personal']['id']}/plan")).json()
    today = datetime.now(UTC).date()  # demo documents are dated from the UTC day they were created
    by_title = {o["title"]: o for o in personal["obligations"]}
    lease = by_title["Last day to give notice to end the tenancy"]
    end = today + timedelta(days=75)
    assert date.fromisoformat(lease["due_date"]) < end - timedelta(
        days=58
    )  # two months before the lease ends
    stream = by_title["Last day to give notice to cancel before it renews"]
    assert date.fromisoformat(stream["due_date"]) == today + timedelta(days=33)
    assert any(o["kind"] == "payment" and o["amount"] == 86.4 for o in personal["obligations"])

    business = (await client.get(f"/api/workspaces/{spaces['business']['id']}/plan")).json()
    titles = {o["title"] for o in business["obligations"]}
    assert {
        "Last day to give notice to stop the renewal",
        "File your GST/HST return for the quarter",
    } <= titles
    infeasible = [c for c in business["conflicts"] if c["kind"] == "infeasible"]
    assert infeasible and "acceptance testing" in infeasible[0]["message"]

    members = (await client.get(f"/api/workspaces/{spaces['business']['id']}/members")).json()
    assert any("teammate" in m["display_name"] for m in members)
    starters = spaces["business"]["starter_questions"]
    assert any("no owner" in q for q in starters)
