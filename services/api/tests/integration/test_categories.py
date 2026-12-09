"""Categories: items are sorted automatically, users can add, rename and delete categories and move items, a
moved item stays put through re-sorting and re-processing, and conflicts can be filtered by category."""

from __future__ import annotations

import uuid
from typing import Any

import pytest

from papertrail.categories.service import Assignment, Assignments
from papertrail.core.config import Settings
from papertrail.extraction.schemas import ExtractedItem, Extraction
from papertrail.llm import gateway as gw_module
from papertrail.llm.gateway import LlmGateway
from papertrail.llm.providers.offline import OfflineProvider

pytestmark = pytest.mark.integration


async def _drain() -> None:
    from papertrail.worker import run_one

    while await run_one():
        pass


async def _demo(client: Any) -> dict[str, Any]:
    from papertrail.core import ratelimit

    ratelimit.demo_limiter._hits.clear()
    assert (await client.post("/api/auth/demo")).status_code == 201
    await _drain()
    return {w["pack"]: w for w in (await client.get("/api/workspaces")).json()}


async def _categories(client: Any, ws: str) -> tuple[dict[str, str], dict[str, Any]]:
    body = (await client.get(f"/api/workspaces/{ws}/categories")).json()
    return {c["name"]: c["id"] for c in body["categories"]}, body


async def _plan(client: Any, ws: str, *cats: str) -> dict[str, Any]:
    q = f"?categories={','.join(cats)}" if cats else ""
    r = await client.get(f"/api/workspaces/{ws}/plan{q}")
    assert r.status_code == 200, r.text
    return r.json()  # type: ignore[no-any-return]


async def test_demo_items_are_sorted_and_conflicts_filter_by_category(client: Any) -> None:
    spaces = await _demo(client)
    ws = spaces["student"]["id"]
    ids, body = await _categories(client, ws)
    assert list(ids) == ["Study", "Billing", "Work", "Immigration", "Other"]
    assert body["unsorted"] == 0

    plan = await _plan(client, ws)
    by_title = {o["title"]: o for o in plan["obligations"]}
    assert by_title["Pay spring term tuition of $8,420.50"]["category_id"] == ids["Billing"]
    assert by_title["Study permit expires"]["category_id"] == ids["Immigration"]
    assert by_title["Sign and return this offer letter to accept the position"]["category_id"] == ids["Work"]
    chain = next(c for c in plan["conflicts"] if c["kind"] == "infeasible")
    assert chain["category_ids"] == [ids["Study"]]
    assert any(len(c["category_ids"]) > 1 for c in plan["conflicts"])  # a week overloaded across categories

    study = await _plan(client, ws, ids["Study"])
    assert study["obligations"] and {o["category_id"] for o in study["obligations"]} == {ids["Study"]}
    assert any(c["kind"] == "infeasible" for c in study["conflicts"])
    assert study["stats"]["conflicts"] == len(study["conflicts"])

    billing = await _plan(client, ws, ids["Billing"])
    assert [o["title"] for o in billing["obligations"]] == ["Pay spring term tuition of $8,420.50"]
    assert billing["conflicts"] == []

    graph = (await client.get(f"/api/workspaces/{ws}/graph?categories={ids['Billing']}")).json()
    docs = [n["label"] for n in graph["nodes"] if n["type"] == "document"]
    assert docs == ["tuition_statement.html"]

    assert (await client.get(f"/api/workspaces/{ws}/plan?categories=nope")).status_code == 400


async def test_user_categories_and_moves_stick(client: Any) -> None:
    spaces = await _demo(client)
    ws = spaces["student"]["id"]
    ids, _ = await _categories(client, ws)

    r = await client.post(f"/api/workspaces/{ws}/categories", json={"name": "Scholarships"})
    assert r.status_code == 201
    mine = r.json()["id"]
    assert (
        await client.post(f"/api/workspaces/{ws}/categories", json={"name": "scholarships"})
    ).status_code == 409
    assert (await client.post(f"/api/workspaces/{ws}/categories", json={"name": "   "})).status_code == 422

    plan = await _plan(client, ws)
    submit = next(o for o in plan["obligations"] if o["title"].startswith("Submit applications through"))
    r = await client.patch(f"/api/workspaces/{ws}/obligations/{submit['id']}", json={"category_id": mine})
    assert r.status_code == 200 and r.json()["category_source"] == "user"

    # Only the new category: the chain that ends at the submission is still found, because the work it depends
    # on (in Study) is counted even though Study is not selected.
    only = await _plan(client, ws, mine)
    assert [o["id"] for o in only["obligations"]] == [submit["id"]]
    chain = next(c for c in only["conflicts"] if c["kind"] == "infeasible")
    assert set(chain["category_ids"]) == {ids["Study"], mine}

    # Re-sorting everything leaves the hand-placed item alone.
    r = await client.post(f"/api/workspaces/{ws}/categories/auto", json={"reset": True})
    assert r.status_code == 200 and r.json()["rules"] > 0
    after = {o["id"]: o for o in (await _plan(client, ws))["obligations"]}
    assert after[submit["id"]]["category_id"] == mine

    # Re-processing the document recreates its items; the user's choice comes back through the pin.
    r = await client.post(f"/api/workspaces/{ws}/documents/{submit['document_id']}/reprocess")
    assert r.status_code == 202
    await _drain()
    redone = next(
        o
        for o in (await _plan(client, ws))["obligations"]
        if o["title"].startswith("Submit applications through")
    )
    assert redone["id"] != submit["id"] and redone["category_id"] == mine

    # Rename, then delete: items go back to unsorted and can be sorted again.
    r = await client.patch(f"/api/workspaces/{ws}/categories/{mine}", json={"name": "奖学金"})
    assert r.status_code == 200 and r.json()["name"] == "奖学金" and r.json()["count"] == 1
    assert (await client.delete(f"/api/workspaces/{ws}/categories/{ids['Billing']}")).status_code == 204
    _, body = await _categories(client, ws)
    assert body["unsorted"] == 1
    unsorted = await _plan(client, ws, "none")
    assert [o["title"] for o in unsorted["obligations"]] == ["Pay spring term tuition of $8,420.50"]
    await client.post(f"/api/workspaces/{ws}/categories/auto", json={"reset": False})
    _, body = await _categories(client, ws)
    assert body["unsorted"] == 0  # tuition now goes to Other (no Billing any more)

    # Deleted defaults are not recreated, and another workspace's category cannot be used here.
    names, _ = await _categories(client, ws)
    assert "Billing" not in names
    personal_cats, _ = await _categories(client, spaces["personal"]["id"])
    r = await client.patch(
        f"/api/workspaces/{ws}/obligations/{redone['id']}", json={"category_id": personal_cats["Billing"]}
    )
    assert r.status_code == 404
    r = await client.delete(f"/api/workspaces/{spaces['personal']['id']}/categories/{mine}")
    assert r.status_code == 404


DOC = (
    "Westbridge University Student Accounts\n\n"
    "Please pay the residence fee of $1,200.00 by January 20, 2027 to keep your room.\n\n"
    "Submit your thesis proposal to the graduate office by January 25, 2027."
)


class FakeLLM(OfflineProvider):
    name = "fake-llm"
    model = "fake-llm"

    async def structured(self, *, schema: type, user: str, **_: Any) -> tuple[Any, int, int, str]:
        if schema is Assignments:
            # Deliberately the opposite of the keyword rules, plus an unknown name that must be ignored.
            return (
                Assignments(
                    assignments=[
                        Assignment(index=0, category="study"),
                        Assignment(index=1, category="Made-up category"),
                    ]
                ),
                10,
                10,
                "fake-llm",
            )
        items = [
            ExtractedItem(
                title="Pay the residence fee",
                kind="payment",
                quote="Please pay the residence fee of $1,200.00 by January 20, 2027 to keep your room.",
                due_text="January 20, 2027",
                duration_days=1,
                amount=1200.0,
                currency="CAD",
                depends_on=[],
                confidence=0.9,
            ),
            ExtractedItem(
                title="Submit your thesis proposal",
                kind="deadline",
                quote="Submit your thesis proposal to the graduate office by January 25, 2027.",
                due_text="January 25, 2027",
                duration_days=3,
                amount=None,
                currency=None,
                depends_on=[],
                confidence=0.9,
            ),
        ]
        return Extraction(items=items, entities=[], summary="A student account notice."), 10, 10, "fake-llm"


async def test_model_sorts_when_available_and_rules_fill_gaps(client: Any) -> None:
    r = await client.post(
        "/api/auth/register",
        json={
            "email": f"cat-{uuid.uuid4().hex[:6]}@example.com",
            "password": "correct horse battery",
            "display_name": "C",
        },
    )
    assert r.status_code == 201
    ws = (await client.get("/api/workspaces")).json()[0]["id"]
    fake = LlmGateway(Settings(env="test"), FakeLLM(), None)
    fake.record_usage = False
    gw_module.set_gateway(fake)
    try:
        r = await client.post(f"/api/workspaces/{ws}/documents", files={"file": ("notice.txt", DOC.encode())})
        assert r.status_code == 202
        await _drain()
    finally:
        gw_module.set_gateway(None)
    ids, _ = await _categories(client, ws)
    by_title = {o["title"]: o for o in (await _plan(client, ws))["obligations"]}
    fee = by_title["Pay the residence fee"]
    assert (fee["category_id"], fee["category_source"]) == (ids["Study"], "llm")
    thesis = by_title["Submit your thesis proposal"]
    assert (thesis["category_id"], thesis["category_source"]) == (ids["Study"], "rule")
