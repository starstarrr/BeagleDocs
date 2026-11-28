"""Azure OpenAI provider (openai SDK). Supports API keys or keyless Entra ID auth (managed identity)."""

from __future__ import annotations

import json
from typing import Any

import openai
from pydantic import BaseModel, ValidationError

from papertrail.core.config import EMBEDDING_DIM, Settings
from papertrail.core.errors import UpstreamError
from papertrail.llm.types import Completion, Message, Purpose, ToolCall, ToolSpec, strict_schema


class AzureOpenAIProvider:
    name = "azure_openai"

    def __init__(self, settings: Settings) -> None:
        key = settings.azure_openai_api_key.get_secret_value()
        kwargs: dict[str, Any] = {
            "azure_endpoint": settings.azure_openai_endpoint,
            "api_version": settings.azure_openai_api_version,
            "timeout": settings.llm_timeout_seconds,
            "max_retries": 2,
        }
        if key:
            kwargs["api_key"] = key
        else:  # managed identity / workload identity: no secret anywhere
            from azure.identity import DefaultAzureCredential, get_bearer_token_provider

            kwargs["azure_ad_token_provider"] = get_bearer_token_provider(
                DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
            )
        self._client = openai.AsyncAzureOpenAI(**kwargs)
        self.model = settings.azure_openai_chat_deployment
        self.embedding_model = settings.azure_openai_embedding_deployment

    async def _call(self, coro: Any) -> Any:
        try:
            return await coro
        except openai.RateLimitError as e:
            raise UpstreamError("Azure OpenAI rate limit reached", code="llm_rate_limited") from e
        except openai.APIStatusError as e:
            raise UpstreamError(f"Azure OpenAI error {e.status_code}", code="llm_error") from e
        except openai.APIConnectionError as e:
            raise UpstreamError("Azure OpenAI unreachable", code="llm_unreachable") from e

    @staticmethod
    def _to_messages(system: str, messages: list[Message]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = [{"role": "system", "content": system}]
        for m in messages:
            if m.role == "user":
                out.append({"role": "user", "content": m.content})
            elif m.role == "assistant":
                item: dict[str, Any] = {"role": "assistant", "content": m.content or None}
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
                        "strict": True,
                    },
                }
                for t in tools
            ]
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
        resp = await self._call(
            self._client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                max_tokens=max_tokens,
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": schema.__name__, "schema": strict_schema(schema), "strict": True},
                },
            )
        )
        text = resp.choices[0].message.content or ""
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

    async def embed(self, texts: list[str]) -> list[list[float]]:
        resp = await self._call(
            self._client.embeddings.create(model=self.embedding_model, input=texts, dimensions=EMBEDDING_DIM)
        )
        return [d.embedding for d in resp.data]
