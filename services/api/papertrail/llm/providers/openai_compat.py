"""Shared logic for OpenAI-compatible chat APIs (Azure OpenAI, Cloudflare Workers AI): messages, tool calls,
JSON-schema structured output and error mapping. Subclasses only build the client."""

from __future__ import annotations

import json
from typing import Any

import openai
from pydantic import BaseModel, ValidationError

from papertrail.core.errors import UpstreamError
from papertrail.llm.types import Completion, Message, Purpose, ToolCall, ToolSpec, strict_schema


def _strip_fence(text: str) -> str:
    """Some open models wrap JSON in a ```json fence even in JSON mode."""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = t.rsplit("```", 1)[0]
    return t.strip()


class OpenAICompatProvider:
    name = "openai_compat"
    label = "Model provider"  # used in error messages
    strict = True  # OpenAI strict mode for tools and JSON schema
    null_content_ok = True  # assistant turns that only call tools may carry content: null
    _client: openai.AsyncOpenAI
    model: str

    def extra_body(self) -> dict[str, Any]:
        return {}

    @staticmethod
    def quota_exhausted(body: object) -> bool:
        """True when a 429 body means the allowance is gone until a reset, not a short rate limit."""
        return False

    async def _call(self, coro: Any) -> Any:
        try:
            return await coro
        except openai.RateLimitError as e:
            if self.quota_exhausted(e.body):
                raise UpstreamError(
                    f"{self.label} daily allowance used up", code="llm_quota_exhausted"
                ) from e
            raise UpstreamError(f"{self.label} rate limit reached", code="llm_rate_limited") from e
        except openai.APIStatusError as e:
            raise UpstreamError(f"{self.label} error {e.status_code}", code="llm_error") from e
        except openai.APIConnectionError as e:
            raise UpstreamError(f"{self.label} unreachable", code="llm_unreachable") from e

    @classmethod
    def _to_messages(cls, system: str, messages: list[Message]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = [{"role": "system", "content": system}]
        for m in messages:
            if m.role == "user":
                out.append({"role": "user", "content": m.content})
            elif m.role == "assistant":
                content = m.content or (None if cls.null_content_ok else "")
                item: dict[str, Any] = {"role": "assistant", "content": content}
                if m.tool_calls:
                    item["tool_calls"] = [
                        {
                            "id": c.id,
                            "type": "function",
                            "function": {"name": c.name, "arguments": json.dumps(c.arguments)},
                        }
                        for c in m.tool_calls
                    ]
                out.append(item)
            else:
                out.append({"role": "tool", "tool_call_id": m.tool_call_id, "content": m.content})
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
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": self._to_messages(system, messages),
            "max_tokens": max_tokens,
        }
        if tools:
            kwargs["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                        **({"strict": True} if self.strict else {}),
                    },
                }
                for t in tools
            ]
        kwargs.update(self.extra_body())
        resp = await self._call(self._client.chat.completions.create(**kwargs))
        choice = resp.choices[0]
        calls: list[ToolCall] = []
        for tc in choice.message.tool_calls or []:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {"_invalid_json": tc.function.arguments}
            calls.append(ToolCall(tc.id, tc.function.name, args))
        usage = resp.usage
        return Completion(
            text=choice.message.content or "",
            tool_calls=calls,
            tokens_in=usage.prompt_tokens if usage else 0,
            tokens_out=usage.completion_tokens if usage else 0,
            model=self.model,
            stop=choice.finish_reason or "",
        )

    async def structured[T: BaseModel](
        self, *, system: str, user: str, schema: type[T], max_tokens: int, purpose: Purpose
    ) -> tuple[T, int, int, str]:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "schema": strict_schema(schema),
                    **({"strict": True} if self.strict else {}),
                },
            },
            **self.extra_body(),
        }
        resp = await self._call(self._client.chat.completions.create(**kwargs))
        text = _strip_fence(resp.choices[0].message.content or "")
        try:
            parsed = schema.model_validate(json.loads(text))
        except (json.JSONDecodeError, ValidationError) as e:
            raise UpstreamError("Model returned invalid structured output", code="llm_invalid_output") from e
        usage = resp.usage
        return (
            parsed,
            usage.prompt_tokens if usage else 0,
            usage.completion_tokens if usage else 0,
            self.model,
        )
