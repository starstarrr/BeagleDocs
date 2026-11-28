"""OCR intake with a fake client: photos are read, missing OCR config fails clearly, transient errors retry."""

from __future__ import annotations

import uuid
from typing import Any

import pytest

from papertrail.core.errors import UpstreamError
from papertrail.ingestion import ocr

pytestmark = pytest.mark.integration
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


class FakeOcr:
    name = "fake-ocr"

    def __init__(self, fail_times: int = 0) -> None:
        self.fail_times = fail_times
        self.calls = 0

    async def read(self, data: bytes, mime: str) -> list[str]:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise UpstreamError("busy", code="ocr_error")
        return ["City of Vancouver", "Your parking permit renewal must be paid by January 20, 2027."]


async def _setup(client: Any) -> str:
    r = await client.post(
        "/api/auth/register",
        json={
            "email": f"ocr-{uuid.uuid4().hex[:6]}@example.com",
            "password": "correct horse battery",
            "display_name": "O",
        },
    )
    assert r.status_code == 201
    return str((await client.get("/api/workspaces")).json()[0]["id"])


async def _drain() -> None:
    from papertrail.worker import run_one

    while await run_one():
        pass


async def test_photo_is_ocred_and_extracted(client: Any) -> None:
    ws = await _setup(client)
    fake = FakeOcr()
    ocr.set_ocr(fake)
    try:
        r = await client.post(f"/api/workspaces/{ws}/documents", files={"file": ("permit.png", PNG)})
        assert r.status_code == 202 and r.json()["mime"] == "image/png"
        await _drain()
    finally:
        ocr.set_ocr(None)
    docs = (await client.get(f"/api/workspaces/{ws}/documents")).json()
    assert docs[0]["status"] == "ready" and docs[0]["page_count"] == 2
    plan = (await client.get(f"/api/workspaces/{ws}/plan")).json()
    assert any(o["due_date"] == "2027-01-20" and o["page"] == 2 for o in plan["obligations"]), plan[
        "obligations"
    ]


async def test_scan_without_ocr_config_fails_with_clear_code(client: Any) -> None:
    ws = await _setup(client)
    await client.post(f"/api/workspaces/{ws}/documents", files={"file": ("scan.png", PNG)})
    await _drain()
    doc = (await client.get(f"/api/workspaces/{ws}/documents")).json()[0]
    assert doc["status"] == "failed" and doc["error_code"] == "ocr_not_configured"


async def test_transient_ocr_error_is_retried(client: Any) -> None:
    ws = await _setup(client)
    fake = FakeOcr(fail_times=1)
    ocr.set_ocr(fake)
    try:
        await client.post(f"/api/workspaces/{ws}/documents", files={"file": ("p.png", PNG)})
        from sqlalchemy import update

        from papertrail.db.models import Job
        from papertrail.db.session import global_session

        await _drain()  # first attempt fails and is re-queued with backoff
        async with global_session() as s:  # skip the backoff wait
            await s.execute(update(Job).where(Job.status == "queued").values(run_after=Job.created_at))
            await s.commit()
        await _drain()
    finally:
        ocr.set_ocr(None)
    assert fake.calls == 2
    doc = (await client.get(f"/api/workspaces/{ws}/documents")).json()[0]
    assert doc["status"] == "ready"
