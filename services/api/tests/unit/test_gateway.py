"""Gateway behaviour with fake providers: fallback, circuit breaker, structured retries, embeddings."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import pytest
from pydantic import BaseModel

from papertrail.core.config import Settings
from papertrail.core.errors import UpstreamError
from papertrail.llm.gateway import CircuitBreaker, LlmGateway, next_utc_midnight
from papertrail.llm.types import Completion, Message, ToolSpec


class Answer(BaseModel):
    value: int


class FakeProvider:
    name = "fake"
    model = "fake-model"

    def __init__(self, fail: int = 0, invalid_first: bool = False) -> None:
        self.fail = fail
        self.calls = 0
        self.invalid_first = invalid_first

    async def complete(self, **_: Any) -> Completion:
        self.calls += 1
        if self.calls <= self.fail:
            raise UpstreamError("boom", code="llm_error")
        return Completion("real answer", [], 10, 5, "fake-model", "end_turn")

    async def structured(self, *, schema: type[BaseModel], **_: Any) -> tuple[Any, int, int, str]:
        self.calls += 1
        if self.invalid_first and self.calls == 1:
            raise UpstreamError("bad json", code="llm_invalid_output")
        if self.calls <= self.fail:
            raise UpstreamError("boom", code="llm_error")
        return schema.model_validate({"value": 42}), 3, 2, "fake-model"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if self.fail:
            raise UpstreamError("down", code="llm_error")
        return [[1.0] + [0.0] * 511 for _ in texts]


def gateway(provider: FakeProvider) -> LlmGateway:
    gw = LlmGateway(Settings(env="test"), provider, provider)
    gw.record_usage = False
    return gw


async def test_falls_back_to_offline_policy_when_provider_fails() -> None:
    gw = gateway(FakeProvider(fail=99))
    tools = [ToolSpec("search_documents", "search", {"type": "object", "properties": {}})]
    result, degraded = await gw.complete(
        system="s", messages=[Message("user", "hello")], tools=tools, purpose="agent"
    )
    assert degraded and result.model == "offline"
    assert result.tool_calls[0].name == "search_documents"


async def test_breaker_opens_after_repeated_failures_then_skips_provider() -> None:
    provider = FakeProvider(fail=99)
    gw = gateway(provider)
    for _ in range(4):
        await gw.complete(system="s", messages=[Message("user", "x")], tools=[], purpose="agent")
    calls = provider.calls
    await gw.complete(system="s", messages=[Message("user", "x")], tools=[], purpose="agent")
    assert provider.calls == calls  # open breaker: provider not called
    assert not gw.available()


async def test_structured_retries_once_on_invalid_output() -> None:
    provider = FakeProvider(invalid_first=True)
    out = await gateway(provider).structured(system="s", user="u", schema=Answer, purpose="extract")
    assert out is not None and out.value == 42 and provider.calls == 2


async def test_structured_returns_none_when_unavailable() -> None:
    assert (
        await gateway(FakeProvider(fail=99)).structured(
            system="s", user="u", schema=Answer, purpose="extract"
        )
        is None
    )


async def test_embedding_failure_is_explicit_not_mixed() -> None:
    with pytest.raises(UpstreamError):
        await gateway(FakeProvider(fail=1)).embed(["a"])


class QuotaProvider(FakeProvider):
    """Allowance used up on the first call; works again after the reset."""

    exhausted = True

    async def complete(self, **kw: Any) -> Completion:
        self.calls += 1
        if self.exhausted:
            raise UpstreamError("allowance used up", code="llm_quota_exhausted")
        return Completion("real answer", [], 10, 5, "fake-model", "end_turn")

    async def structured(self, *, schema: type[BaseModel], **_: Any) -> tuple[Any, int, int, str]:
        self.calls += 1
        raise UpstreamError("allowance used up", code="llm_quota_exhausted")


async def test_used_up_allowance_skips_provider_until_next_utc_midnight() -> None:
    provider = QuotaProvider()
    gw = gateway(provider)
    now = [datetime(2026, 11, 29, 23, 59, tzinfo=UTC)]
    gw.clock = lambda: now[0]

    await gw.complete(system="s", messages=[Message("user", "x")], tools=[], purpose="agent")
    assert provider.calls == 1 and not gw.available()
    assert gw.breaker.failures == 0  # not a breaker failure: the outage has a known end
    await gw.complete(system="s", messages=[Message("user", "x")], tools=[], purpose="agent")
    assert await gw.structured(system="s", user="u", schema=Answer, purpose="extract") is None
    assert provider.calls == 1

    provider.exhausted = False
    now[0] = datetime(2026, 11, 30, 0, 0, tzinfo=UTC)
    assert gw.available()
    result, degraded = await gw.complete(
        system="s", messages=[Message("user", "x")], tools=[], purpose="agent"
    )
    assert not degraded and result.text == "real answer" and provider.calls == 2


async def test_structured_call_also_detects_used_up_allowance() -> None:
    gw = gateway(QuotaProvider())
    gw.clock = lambda: datetime(2026, 11, 29, 9, 0, tzinfo=UTC)
    assert await gw.structured(system="s", user="u", schema=Answer, purpose="extract") is None
    assert gw.quota_reset_at == datetime(2026, 11, 30, tzinfo=UTC)


def test_next_utc_midnight_converts_from_other_timezones() -> None:
    pacific = timezone(timedelta(hours=-8))
    # 17:00 PT on Nov 29 is 01:00 UTC on Nov 30, so the reset is Dec 1 00:00 UTC
    assert next_utc_midnight(datetime(2026, 11, 29, 17, 0, tzinfo=pacific)) == datetime(
        2026, 12, 1, tzinfo=UTC
    )


def test_circuit_breaker_half_opens_after_cooldown() -> None:
    b = CircuitBreaker(threshold=2, cooldown=0.0)
    b.failure()
    b.failure()
    assert b.opened_at is not None
    assert b.allow()  # cooldown elapsed → half-open probe allowed
    b.success()
    assert b.opened_at is None and b.failures == 0
