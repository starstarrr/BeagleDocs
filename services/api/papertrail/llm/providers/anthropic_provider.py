"""Claude provider (official Anthropic SDK).

Notes for the current models (see docs/adr/0003-llm-providers.md):
- Thinking cannot be disabled on Claude Opus 5.5; depth is set with output_config.effort per purpose.
- Forced tool_choice returns 400, so tools are offered with tool_choice auto + strict schemas.
- Assistant content (including thinking blocks) is replayed unchanged on the next turn.
- Server-side refusal fallbacks are enabled (`fallbacks: "default"`); a final `refusal` is surfaced as an error.
- No temperature/top_p: rejected by the current API version.
"""

from __future__ import annotations

import json
from typing import Any

import anthropic
from pydantic import BaseModel, ValidationError

from papertrail.core.config import Settings
from papertrail.core.errors import UpstreamError
from papertrail.llm.types import Completion, Message, Purpose, ToolCall, ToolSpec, strict_schema

_FALLBACK_BETA = "server-side-fallback-2026-07-01"
_EFFORT: dict[str, str] = {
    "extract": "low",
    "critic": "low",
    "summary": "low",
    "classify": "low",
    "agent": "medium",
}


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, settings: Settings) -> None:
        key = settings.anthropic_api_key.get_secret_value() or None  # None -> SDK resolves env/profile
        self._client = anthropic.AsyncAnthropic(
            api_key=key, timeout=settings.llm_timeout_seconds, max_retries=2
        )
        self.model = settings.anthropic_model

    def _common(self, purpose: Purpose, system: str) -> dict[str, Any]:
        params: dict[str, Any] = {
            "model": self.model,
            # Stable system prompt first, cached; per-request content goes in messages.
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "output_config": {"effort": _EFFORT.get(purpose, "medium")},
        }
        if self.model in ("claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-opus-5"):
            params["betas"] = [_FALLBACK_BETA]
            params["fallbacks"] = "default"
        return params

    async def _create(self, **params: Any) -> Any:
        try:
            if "betas" in params:
                resp = await self._client.beta.messages.create(**params)
            else:
                resp = await self._client.messages.create(**params)
        except anthropic.RateLimitError as e:
            raise UpstreamError("Claude rate limit reached", code="llm_rate_limited") from e
        except anthropic.APIStatusError as e:
            raise UpstreamError(f"Claude API error {e.status_code}", code="llm_error") from e
        except anthropic.APIConnectionError as e:
            raise UpstreamError("Claude unreachable", code="llm_unreachable") from e
        if resp.stop_reason == "refusal":
            raise UpstreamError("The model declined this request", code="llm_refusal")
        return resp

    @staticmethod
    def _to_messages(messages: list[Message]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for m in messages:
            if m.role == "user":
                out.append({"role": "user", "content": m.content})
            elif m.role == "assistant":
                if m.raw is not None and m.raw_provider == "anthropic":
                    out.append({"role": "assistant", "content": m.raw})
                else:
                    blocks: list[dict[str, Any]] = []
                    if m.content:
                        blocks.append({"type": "text", "text": m.content})
                    blocks += [
                        {"type": "tool_use", "id": c.id, "name": c.name, "input": c.arguments}
                        for c in m.tool_calls
                    ]
                    out.append({"role": "assistant", "content": blocks})
            else:  # tool result: consecutive results are merged into one user turn
                block = {
                    "type": "tool_result",
                    "tool_use_id": m.tool_call_id,
                    "content": m.content,
                    "is_error": m.is_error,
                }
                if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                    out[-1]["content"].append(block)
                else:
                    out.append({"role": "user", "content": [block]})
        return out

    async def complete(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        max_tokens: int,
        purpose: Purpose,
    ) -> Completion:
        params = self._common(purpose, system)
        params.update(max_tokens=max_tokens, messages=self._to_messages(messages))
        if tools:
            params["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters, "strict": True}
                for t in tools
            ]
        resp = await self._create(**params)
        text = "".join(b.text for b in resp.content if b.type == "text")
        calls = [ToolCall(b.id, b.name, dict(b.input)) for b in resp.content if b.type == "tool_use"]
        return Completion(
            text=text,
            tool_calls=calls,
            tokens_in=resp.usage.input_tokens,
            tokens_out=resp.usage.output_tokens,
            model=resp.model,
            stop=str(resp.stop_reason),
            raw=resp.content,
        )

    async def structured[T: BaseModel](
        self, *, system: str, user: str, schema: type[T], max_tokens: int, purpose: Purpose
    ) -> tuple[T, int, int, str]:
        params = self._common(purpose, system)
        fmt = {"type": "json_schema", "schema": strict_schema(schema)}
        params["output_config"] = {**params["output_config"], "format": fmt}
        params.update(max_tokens=max_tokens, messages=[{"role": "user", "content": user}])
        resp = await self._create(**params)
        text = next((b.text for b in resp.content if b.type == "text"), "")
        try:
            parsed = schema.model_validate(json.loads(text))
        except (json.JSONDecodeError, ValidationError) as e:
            raise UpstreamError("Model returned invalid structured output", code="llm_invalid_output") from e
        return parsed, resp.usage.input_tokens, resp.usage.output_tokens, resp.model

    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError(
            "Claude has no embeddings endpoint; the gateway uses the embedding provider"
        )
