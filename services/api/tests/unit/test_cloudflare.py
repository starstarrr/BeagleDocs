"""Cloudflare Workers AI provider against a mocked OpenAI-compatible endpoint (no network)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from pydantic import BaseModel, ValidationError

from papertrail.core.config import Settings
from papertrail.core.errors import UpstreamError
from papertrail.llm.gateway import build_gateway
from papertrail.llm.providers.cloudflare import CloudflareProvider
from papertrail.llm.types import Message, ToolSpec

ACCOUNT = "0123456789abcdef0123456789abcdef"


class Deadline(BaseModel):
    title: str
    due: str


def _settings(**kw: Any) -> Settings:
    return Settings(
        llm_provider="cloudflare", cloudflare_account_id=ACCOUNT, cloudflare_api_token="test-token", **kw
    )


def _provider(handler: Any, **kw: Any) -> tuple[CloudflareProvider, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    p = CloudflareProvider(
        _settings(**kw), http_client=httpx.AsyncClient(transport=httpx.MockTransport(record))
    )
    p._client = p._client.with_options(max_retries=0)
    return p, seen


def _chat(message: dict[str, Any], finish: str = "stop") -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "id": "x",
            "object": "chat.completion",
            "created": 0,
            "model": "m",
            "choices": [{"index": 0, "message": {"role": "assistant", **message}, "finish_reason": finish}],
            "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18},
        },
    )


async def test_tool_call_round_trip_hits_account_endpoint() -> None:
    p, seen = _provider(
        lambda r: _chat(
            {
                "content": None,
                "tool_calls": [
                    {
                        "id": "c1",
                        "type": "function",
                        "function": {"name": "search", "arguments": '{"q": "tuition"}'},
                    }
                ],
            },
            finish="tool_calls",
        )
    )
    out = await p.complete(
        system="sys",
        messages=[Message("user", "when is tuition due?")],
        tools=[
            ToolSpec(
                "search",
                "Search documents",
                {"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]},
            )
        ],
        max_tokens=500,
        purpose="agent",
    )
    req = seen[0]
    assert str(req.url) == f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/ai/v1/chat/completions"
    assert req.headers["authorization"] == "Bearer test-token"
    body = json.loads(req.content)
    assert body["model"] == "@cf/openai/gpt-oss-120b" and body["reasoning_effort"] == "low"
    assert "strict" not in body["tools"][0]["function"]  # OpenAI-only flag not sent
    assert out.tool_calls[0].name == "search" and out.tool_calls[0].arguments == {"q": "tuition"}
    assert (out.tokens_in, out.tokens_out, out.model) == (11, 7, "@cf/openai/gpt-oss-120b")


async def test_structured_output_accepts_fenced_json_and_validates() -> None:
    p, seen = _provider(
        lambda r: _chat({"content": '```json\n{"title": "Tuition", "due": "2027-01-05"}\n```'})
    )
    parsed, tin, tout, _model = await p.structured(
        system="s", user="u", schema=Deadline, max_tokens=300, purpose="extraction"
    )
    assert parsed == Deadline(title="Tuition", due="2027-01-05") and (tin, tout) == (11, 7)
    rf = json.loads(seen[0].content)["response_format"]
    assert rf["type"] == "json_schema" and "strict" not in rf["json_schema"]
    assert rf["json_schema"]["schema"]["required"] == ["title", "due"]


async def test_structured_output_rejects_wrong_shape() -> None:
    p, _ = _provider(lambda r: _chat({"content": '{"title": "Tuition"}'}))
    with pytest.raises(UpstreamError) as e:
        await p.structured(system="s", user="u", schema=Deadline, max_tokens=300, purpose="extraction")
    assert e.value.code == "llm_invalid_output"


async def test_errors_map_to_upstream_codes() -> None:
    p, _ = _provider(
        lambda r: httpx.Response(429, json={"errors": [{"message": "daily free allocation used"}]})
    )
    with pytest.raises(UpstreamError) as e:
        await p.complete(
            system="s", messages=[Message("user", "q")], tools=[], max_tokens=50, purpose="agent"
        )
    assert e.value.code == "llm_rate_limited" and "Cloudflare" in e.value.message


ALLOWANCE_USED_UP = {
    "errors": [{"code": 4006, "message": "you have used up your daily free allocation of 10,000 neurons"}],
    "success": False,
    "result": None,
    "messages": [],
}


def _retrying_provider(handler: Any) -> tuple[CloudflareProvider, list[httpx.Request]]:
    """Like `_provider`, but keeps the SDK's default max_retries=2."""
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    p = CloudflareProvider(_settings(), http_client=httpx.AsyncClient(transport=httpx.MockTransport(record)))
    return p, seen


async def test_daily_allowance_used_up_is_not_retried() -> None:
    p, seen = _retrying_provider(lambda r: httpx.Response(429, json=ALLOWANCE_USED_UP))
    with pytest.raises(UpstreamError) as e:
        await p.complete(
            system="s", messages=[Message("user", "q")], tools=[], max_tokens=50, purpose="agent"
        )
    assert e.value.code == "llm_quota_exhausted" and len(seen) == 1


async def test_other_rate_limits_are_still_retried() -> None:
    p, seen = _retrying_provider(
        lambda r: httpx.Response(
            429, headers={"retry-after-ms": "1"}, json={"errors": [{"code": 3040, "message": "capacity"}]}
        )
    )
    with pytest.raises(UpstreamError) as e:
        await p.complete(
            system="s", messages=[Message("user", "q")], tools=[], max_tokens=50, purpose="agent"
        )
    assert e.value.code == "llm_rate_limited" and len(seen) == 3


async def test_gateway_goes_offline_until_utc_midnight_after_4006() -> None:
    from datetime import UTC, datetime

    p, seen = _retrying_provider(lambda r: httpx.Response(429, json=ALLOWANCE_USED_UP))
    gw = build_gateway(_settings(env="test"))
    gw.provider = p
    now = datetime(2026, 11, 29, 18, 30, tzinfo=UTC)
    gw.clock = lambda: now
    for _ in range(3):
        result, degraded = await gw.complete(
            system="s", messages=[Message("user", "q")], tools=[], purpose="agent"
        )
        assert degraded and result.model == "offline"
    assert len(seen) == 1  # one call total, not three per request
    assert not gw.available()  # what /api/meta reports as llm_available
    assert gw.quota_reset_at == datetime(2026, 11, 30, tzinfo=UTC)


async def test_llama_models_get_no_reasoning_parameter() -> None:
    p, seen = _provider(
        lambda r: _chat({"content": "hi"}), cloudflare_model="@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    )
    await p.complete(system="s", messages=[Message("user", "q")], tools=[], max_tokens=50, purpose="agent")
    assert "reasoning_effort" not in json.loads(seen[0].content)


def test_gateway_uses_cloudflare_for_chat_and_local_vectors() -> None:
    gw = build_gateway(_settings())
    assert gw.provider.name == "cloudflare" and gw.embedder is None and gw.embedding_space == "offline"


def test_prod_requires_cloudflare_credentials() -> None:
    with pytest.raises(ValidationError):
        Settings(env="prod", secret_key="x" * 40, cookie_secure=True, llm_provider="cloudflare")


def test_tool_only_assistant_turns_send_empty_string_content() -> None:
    from papertrail.llm.types import ToolCall

    msgs = [
        Message("user", "q"),
        Message("assistant", "", [ToolCall("c1", "f", {})]),
        Message("tool", "r", tool_call_id="c1"),
    ]
    assert CloudflareProvider._to_messages("s", msgs)[2]["content"] == ""
