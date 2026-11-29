"""Language preference, cached translations (one model call per passage), offline fallback, workspace isolation."""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest

from papertrail.core.config import Settings
from papertrail.llm import gateway as gw_module
from papertrail.llm.gateway import LlmGateway
from papertrail.llm.providers.offline import OfflineProvider
from papertrail.translate import TranslationBatch

pytestmark = pytest.mark.integration


class FakeTranslator(OfflineProvider):
    name = "fake-translator"
    model = "fake-translator"
    calls: list[list[str]] = []

    async def structured(self, *, schema: type, user: str, **_: Any) -> tuple[Any, int, int, str]:
        items = json.loads(user)["items"]
        FakeTranslator.calls.append(items)
        return TranslationBatch(translations=[f"中文：{i}" for i in items]), 10, 10, "fake-translator"


async def _register(client: Any, tag: str) -> str:
    r = await client.post(
        "/api/auth/register",
        json={
            "email": f"{tag}-{uuid.uuid4().hex[:6]}@example.com",
            "password": "correct horse battery",
            "display_name": tag,
        },
    )
    assert r.status_code == 201
    return str((await client.get("/api/workspaces")).json()[0]["id"])


async def test_language_preference_and_cached_translation(client: Any) -> None:
    from papertrail.api import translations

    translations.translate_limiter._hits.clear()
    ws = await _register(client, "liu")
    assert (await client.get("/api/auth/me")).json()["language"] == "en"
    r = await client.patch("/api/auth/me", json={"language": "zh"})
    assert r.status_code == 200 and r.json()["language"] == "zh"
    assert (await client.patch("/api/auth/me", json={"language": "fr"})).status_code == 422

    texts = ["Tuition of $8,420.50 is due on December 8, 2026.", "Bring two passport photos.", ""]
    offline = await client.post(f"/api/workspaces/{ws}/translate", json={"texts": texts, "lang": "zh"})
    assert offline.json() == {"translations": [None, None, ""], "available": False}

    fake = LlmGateway(Settings(env="test"), FakeTranslator(), None)
    fake.record_usage = False
    gw_module.set_gateway(fake)
    FakeTranslator.calls = []
    try:
        first = (
            await client.post(f"/api/workspaces/{ws}/translate", json={"texts": texts, "lang": "zh"})
        ).json()
        assert first["available"] is True
        assert first["translations"][0] == "中文：Tuition of $8,420.50 is due on December 8, 2026."
        assert first["translations"][2] == ""
        again = (
            await client.post(f"/api/workspaces/{ws}/translate", json={"texts": texts[:2], "lang": "zh"})
        ).json()
        assert again["translations"] == first["translations"][:2]
        assert len(FakeTranslator.calls) == 1 and len(FakeTranslator.calls[0]) == 2  # cached after one batch

        # another account's workspace cannot see this cache: it translates again for itself
        client.cookies.clear()
        other = await _register(client, "chen")
        await client.post(f"/api/workspaces/{other}/translate", json={"texts": texts[:1], "lang": "zh"})
        assert len(FakeTranslator.calls) == 2
        assert (
            await client.post(f"/api/workspaces/{ws}/translate", json={"texts": texts, "lang": "zh"})
        ).status_code == 404
    finally:
        gw_module.set_gateway(None)


async def test_agent_offline_answers_in_chinese_for_chinese_questions(client: Any) -> None:
    ws = await _register(client, "wang")
    await client.post(
        f"/api/workspaces/{ws}/obligations",
        json={"title": "Pay tuition", "kind": "payment", "due_date": "2027-01-05"},
    )
    r = await client.post(f"/api/workspaces/{ws}/agent/ask", json={"question": "我接下来两周要做什么？"})
    answer = next(
        json.loads(line[6:])
        for line in r.text.splitlines()
        if line.startswith("data: ") and json.loads(line[6:])["type"] == "answer"
    )["text"]
    assert "重点事项" in answer or "没有冲突" in answer or "未完成" in answer


async def test_calendar_feed_uses_cached_chinese_titles(client: Any) -> None:
    from papertrail.api import calendar_feed, translations

    translations.translate_limiter._hits.clear()
    calendar_feed.feed_limiter._hits.clear()
    ws = await _register(client, "zhao")
    await client.post(
        f"/api/workspaces/{ws}/obligations",
        json={"title": "Pay tuition", "kind": "payment", "due_date": "2027-01-05"},
    )
    url = (await client.post(f"/api/workspaces/{ws}/calendar-feed")).json()["url"]
    path = "/api" + url.split("/api", 1)[1]
    assert "SUMMARY:Pay tuition" in (await client.get(path + "?lang=zh")).text  # nothing cached yet: original
    fake = LlmGateway(Settings(env="test"), FakeTranslator(), None)
    fake.record_usage = False
    gw_module.set_gateway(fake)
    try:
        await client.post(f"/api/workspaces/{ws}/translate", json={"texts": ["Pay tuition"], "lang": "zh"})
    finally:
        gw_module.set_gateway(None)
    body = (await client.get(path + "?lang=zh")).text
    assert "SUMMARY:中文：Pay tuition · Pay tuition" in body
    assert "SUMMARY:Pay tuition" in (await client.get(path)).text


async def test_failed_translation_is_reported_as_unavailable(client: Any) -> None:
    from papertrail.api import translations

    class Failing(OfflineProvider):
        name = "failing"
        model = "failing"

        async def structured(self, **_: Any) -> tuple[Any, int, int, str]:
            from papertrail.core.errors import UpstreamError

            raise UpstreamError("daily allowance used up", code="llm_rate_limited")

    translations.translate_limiter._hits.clear()
    ws = await _register(client, "sun")
    gw = LlmGateway(Settings(env="test"), Failing(), None)
    gw.record_usage = False
    gw_module.set_gateway(gw)
    try:
        r = await client.post(
            f"/api/workspaces/{ws}/translate", json={"texts": ["Pay tuition"], "lang": "zh"}
        )
    finally:
        gw_module.set_gateway(None)
    assert r.json() == {"translations": [None], "available": False}
