"""LLM extraction path with a fake provider: verified items are stored, hallucinated ones are dropped."""

from __future__ import annotations

import uuid
from typing import Any

import pytest

from papertrail.core.config import Settings
from papertrail.extraction.schemas import ExtractedEntity, ExtractedItem, Extraction
from papertrail.llm import gateway as gw_module
from papertrail.llm.gateway import LlmGateway
from papertrail.llm.providers.offline import OfflineProvider

pytestmark = pytest.mark.integration

DOC = (
    "Northwind Analytics Inc.\n\nPlease sign and return this offer letter by January 15, 2027 to accept the position.\n\n"
    "Your hourly wage will be $28.50."
)


class FakeLLM(OfflineProvider):
    name = "fake-llm"
    model = "fake-llm"

    async def structured(self, *, schema: type, **_: Any) -> tuple[Any, int, int, str]:
        result = Extraction(
            items=[
                ExtractedItem(
                    title="Sign and return the offer letter",
                    kind="deadline",
                    quote="Please sign and return this offer letter by January 15, 2027 to accept the position.",
                    due_text="January 15, 2027",
                    duration_days=1,
                    amount=None,
                    currency=None,
                    depends_on=[],
                    confidence=0.9,
                ),
                ExtractedItem(
                    title="Pay a $500 deposit",
                    kind="payment",  # not in the document: hallucinated
                    quote="A $500 security deposit is due by January 10, 2027.",
                    due_text="January 10, 2027",
                    duration_days=1,
                    amount=500.0,
                    currency="CAD",
                    depends_on=[],
                    confidence=0.8,
                ),
            ],
            entities=[ExtractedEntity(name="Northwind Analytics Inc.", kind="organization")],
            summary="A co-op offer letter.",
        )
        return result, 100, 50, "fake-llm"


async def test_hallucinated_items_are_rejected(client: Any) -> None:
    r = await client.post(
        "/api/auth/register",
        json={
            "email": f"llm-{uuid.uuid4().hex[:6]}@example.com",
            "password": "correct horse battery",
            "display_name": "L",
        },
    )
    assert r.status_code == 201
    ws = (await client.get("/api/workspaces")).json()[0]["id"]
    fake = LlmGateway(Settings(env="test"), FakeLLM(), None)
    fake.record_usage = False
    gw_module.set_gateway(fake)
    try:
        r = await client.post(f"/api/workspaces/{ws}/documents", files={"file": ("offer.txt", DOC.encode())})
        assert r.status_code == 202
        from papertrail.worker import run_one

        while await run_one():
            pass
    finally:
        gw_module.set_gateway(None)
    plan = (await client.get(f"/api/workspaces/{ws}/plan")).json()
    titles = [o["title"] for o in plan["obligations"]]
    assert titles == ["Sign and return the offer letter"]
    o = plan["obligations"][0]
    assert o["source"] == "llm" and o["due_date"] == "2027-01-15"
