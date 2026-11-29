"""The only entry point for model calls: budget gate, circuit breaker, timeout, usage log, fallback.

Feature code calls `get_gateway()` and never touches a provider SDK. When a real provider is unavailable
(over budget, breaker open, misconfigured) the gateway reports `degraded=True` and callers use their
deterministic rule-based path, so an AI outage never blocks the user.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel
from sqlalchemy import func, select

from papertrail import metrics
from papertrail.core.config import Settings, get_settings
from papertrail.core.errors import BudgetExceeded, UpstreamError
from papertrail.db.models import LlmUsage
from papertrail.db.session import global_session
from papertrail.llm.pricing import cost_usd
from papertrail.llm.providers.offline import OfflineProvider, hash_embed
from papertrail.llm.types import Completion, Message, Provider, Purpose, ToolSpec
from papertrail.metrics import span

log = logging.getLogger(__name__)

QUOTA_EXHAUSTED = "llm_quota_exhausted"  # provider allowance used up until its daily reset (00:00 UTC)


def next_utc_midnight(now: datetime) -> datetime:
    return datetime.combine(now.astimezone(UTC).date() + timedelta(days=1), datetime.min.time(), tzinfo=UTC)


@dataclass
class CircuitBreaker:
    """Opens after `threshold` consecutive failures; half-opens after `cooldown` seconds."""

    threshold: int = 4
    cooldown: float = 60.0
    failures: int = 0
    opened_at: float | None = None

    def allow(self) -> bool:
        if self.opened_at is None:
            return True
        return time.monotonic() - self.opened_at >= self.cooldown  # half-open: let one call probe

    def success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def failure(self) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = time.monotonic()


class LlmGateway:
    def __init__(self, settings: Settings, provider: Provider, embedder: Provider | None) -> None:
        self.settings = settings
        self.provider = provider
        self.embedder = embedder
        self.offline = OfflineProvider()
        self.breaker = CircuitBreaker()
        self.record_usage = settings.env != "test"
        self.clock: Callable[[], datetime] = lambda: datetime.now(UTC)
        self.quota_reset_at: datetime | None = None  # per process; the API and the worker each learn it once

    @property
    def is_offline(self) -> bool:
        return self.provider.name == "offline"

    # ---- budget -------------------------------------------------------------------------------------
    async def _check_budget(self, user_id: uuid.UUID | None) -> None:
        if self.is_offline or not self.record_usage:
            return
        await self._check_budget_any(user_id)

    async def _check_budget_any(self, user_id: uuid.UUID | None) -> None:
        since = datetime.now(UTC) - timedelta(days=1)
        async with global_session() as s:
            total_usd = (
                await s.execute(
                    select(func.coalesce(func.sum(LlmUsage.cost_usd), 0.0)).where(
                        LlmUsage.created_at >= since
                    )
                )
            ).scalar_one()
            if float(total_usd) >= self.settings.global_daily_usd_cap:
                raise BudgetExceeded("Daily AI budget reached; using offline mode", code="ai_global_budget")
            if user_id is not None:
                used = (
                    await s.execute(
                        select(func.coalesce(func.sum(LlmUsage.tokens_in + LlmUsage.tokens_out), 0)).where(
                            LlmUsage.user_id == user_id, LlmUsage.created_at >= since
                        )
                    )
                ).scalar_one()
                if int(used) >= self.settings.user_daily_token_budget:
                    raise BudgetExceeded("Your daily AI allowance is used up; using offline mode")

    async def _log(
        self,
        *,
        user_id: uuid.UUID | None,
        workspace_id: uuid.UUID | None,
        model: str,
        purpose: Purpose,
        tokens_in: int,
        tokens_out: int,
        ok: bool,
    ) -> None:
        metrics.LLM_CALLS.labels(self.provider.name, purpose, "ok" if ok else "error").inc()
        metrics.LLM_TOKENS.labels(self.provider.name, "in").inc(tokens_in)
        metrics.LLM_TOKENS.labels(self.provider.name, "out").inc(tokens_out)
        if self.is_offline or not self.record_usage:
            return
        try:
            async with global_session() as s:
                s.add(
                    LlmUsage(
                        user_id=user_id,
                        workspace_id=workspace_id,
                        provider=self.provider.name,
                        model=model,
                        purpose=purpose,
                        tokens_in=tokens_in,
                        tokens_out=tokens_out,
                        cost_usd=cost_usd(model, tokens_in, tokens_out),
                        ok=ok,
                    )
                )
                await s.commit()
        except Exception:  # usage logging must never break the user's request
            log.warning("llm_usage_log_failed", exc_info=True)

    async def charge(
        self,
        *,
        user_id: uuid.UUID | None,
        workspace_id: uuid.UUID | None,
        model: str,
        purpose: Purpose,
        tokens_in: int,
    ) -> None:
        """Budget-check and record a non-chat AI cost (e.g. OCR pages). Raises BudgetExceeded when over."""
        if not self.record_usage:
            return
        await self._check_budget_any(user_id)
        if self.record_usage:
            try:
                async with global_session() as s:
                    s.add(
                        LlmUsage(
                            user_id=user_id,
                            workspace_id=workspace_id,
                            provider="azure",
                            model=model,
                            purpose=purpose,
                            tokens_in=tokens_in,
                            tokens_out=0,
                            cost_usd=cost_usd(model, tokens_in, 0),
                            ok=True,
                        )
                    )
                    await s.commit()
            except Exception:
                log.warning("usage_log_failed", exc_info=True)

    async def _timed[R](self, coro: Awaitable[R], purpose: Purpose) -> R:
        """Provider call with timeout, a tracing span and a latency histogram."""
        started = time.monotonic()
        try:
            with span("llm.call", provider=self.provider.name, purpose=purpose):
                return await asyncio.wait_for(coro, timeout=self.settings.llm_timeout_seconds)
        finally:
            metrics.LLM_LATENCY.labels(self.provider.name, purpose).observe(time.monotonic() - started)
            metrics.BREAKER_OPEN.set(1 if self.breaker.opened_at is not None else 0)

    def _quota_exhausted(self) -> bool:
        if self.quota_reset_at is not None and self.clock() >= self.quota_reset_at:
            self.quota_reset_at = None
        return self.quota_reset_at is not None

    def _failed(self, e: Exception) -> None:
        """A used-up daily allowance turns the provider off until the reset; anything else feeds the breaker."""
        if isinstance(e, UpstreamError) and e.code == QUOTA_EXHAUSTED:
            self.quota_reset_at = next_utc_midnight(self.clock())
            log.warning(
                "llm_quota_exhausted",
                extra={"provider": self.provider.name, "until": self.quota_reset_at.isoformat()},
            )
        else:
            self.breaker.failure()

    def available(self) -> bool:
        return not self.is_offline and not self._quota_exhausted() and self.breaker.allow()

    # ---- calls --------------------------------------------------------------------------------------
    async def complete(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        purpose: Purpose,
        user_id: uuid.UUID | None = None,
        workspace_id: uuid.UUID | None = None,
        max_tokens: int = 4096,
    ) -> tuple[Completion, bool]:
        """Returns (completion, degraded). Degraded means the offline policy answered instead."""
        if self.available():
            try:
                await self._check_budget(user_id)
                result = await self._timed(
                    self.provider.complete(
                        system=system, messages=messages, tools=tools, max_tokens=max_tokens, purpose=purpose
                    ),
                    purpose,
                )
                self.breaker.success()
                await self._log(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    model=result.model,
                    purpose=purpose,
                    tokens_in=result.tokens_in,
                    tokens_out=result.tokens_out,
                    ok=True,
                )
                return result, False
            except BudgetExceeded:
                log.info("llm_budget_exceeded")
            except (UpstreamError, TimeoutError) as e:
                self._failed(e)
                log.warning(
                    "llm_call_failed", extra={"code": getattr(e, "code", "timeout"), "purpose": purpose}
                )
                await self._log(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    model=getattr(self.provider, "model", "?"),
                    purpose=purpose,
                    tokens_in=0,
                    tokens_out=0,
                    ok=False,
                )
        result = await self.offline.complete(
            system=system, messages=messages, tools=tools, max_tokens=max_tokens, purpose=purpose
        )
        return result, not self.is_offline

    async def structured[T: BaseModel](
        self,
        *,
        system: str,
        user: str,
        schema: type[T],
        purpose: Purpose,
        user_id: uuid.UUID | None = None,
        workspace_id: uuid.UUID | None = None,
        max_tokens: int = 4096,
    ) -> T | None:
        """Validated structured output, or None when no model is available (caller uses rules)."""
        if not self.available():
            return None
        try:
            await self._check_budget(user_id)
            for attempt in range(2):  # one retry on invalid output
                try:
                    parsed, tin, tout, model = await self._timed(
                        self.provider.structured(
                            system=system, user=user, schema=schema, max_tokens=max_tokens, purpose=purpose
                        ),
                        purpose,
                    )
                    self.breaker.success()
                    await self._log(
                        user_id=user_id,
                        workspace_id=workspace_id,
                        model=model,
                        purpose=purpose,
                        tokens_in=tin,
                        tokens_out=tout,
                        ok=True,
                    )
                    return parsed
                except UpstreamError as e:
                    if e.code != "llm_invalid_output" or attempt == 1:
                        raise
        except BudgetExceeded:
            return None
        except (UpstreamError, TimeoutError) as e:
            self._failed(e)
            log.warning("llm_structured_failed", extra={"purpose": purpose})
        return None

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Embeds with the configured embedder. Never silently mixes vector spaces: if a real embedder
        is configured and fails, this raises UpstreamError (ingestion retries; search falls back to BM25)."""
        if not texts:
            return []
        if self.embedder is None or self.embedder.name == "offline":
            return [hash_embed(t) for t in texts]
        if not self.breaker.allow():
            raise UpstreamError("Embedding provider temporarily unavailable", code="embedding_unavailable")
        try:
            out: list[list[float]] = []
            for i in range(0, len(texts), 64):
                out += await asyncio.wait_for(
                    self.embedder.embed(texts[i : i + 64]), timeout=self.settings.llm_timeout_seconds
                )
            self.breaker.success()
            return out
        except TimeoutError as e:
            self.breaker.failure()
            raise UpstreamError("Embedding timed out", code="embedding_timeout") from e
        except UpstreamError:
            self.breaker.failure()
            raise

    @property
    def embedding_space(self) -> str:
        """Vectors from different embedders are not comparable; stored with each chunk set."""
        return self.embedder.name if self.embedder is not None else "offline"


_gateway: LlmGateway | None = None


def build_gateway(settings: Settings) -> LlmGateway:
    provider: Provider
    embedder: Provider | None = None
    if settings.llm_provider == "azure_openai":
        from papertrail.llm.providers.azure_openai import AzureOpenAIProvider

        provider = AzureOpenAIProvider(settings)
        embedder = provider
    elif settings.llm_provider == "anthropic":
        from papertrail.llm.providers.anthropic_provider import AnthropicProvider

        provider = AnthropicProvider(settings)
        if settings.azure_openai_endpoint:
            from papertrail.llm.providers.azure_openai import AzureOpenAIProvider

            embedder = AzureOpenAIProvider(settings)
    elif settings.llm_provider == "cloudflare":
        from papertrail.llm.providers.cloudflare import CloudflareProvider

        provider = CloudflareProvider(settings)  # embeddings stay local (embedder None)
    else:
        provider = OfflineProvider()
    return LlmGateway(settings, provider, embedder)


def get_gateway() -> LlmGateway:
    global _gateway
    if _gateway is None:
        _gateway = build_gateway(get_settings())
    return _gateway


def set_gateway(gw: LlmGateway | None) -> None:
    global _gateway
    _gateway = gw
