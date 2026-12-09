"""Provider-neutral LLM types shared by the gateway, the providers and the agent loop."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from pydantic import BaseModel

Purpose = Literal["extract", "agent", "critic", "summary", "embed", "ocr", "translate", "classify"]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON schema (object, additionalProperties false)


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class Message:
    role: Literal["user", "assistant", "tool"]
    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_call_id: str | None = None
    is_error: bool = False
    # Provider-native assistant content (e.g. Claude thinking blocks) replayed unchanged to the same provider.
    raw: Any = None
    raw_provider: str | None = None


@dataclass
class Completion:
    text: str
    tool_calls: list[ToolCall]
    tokens_in: int
    tokens_out: int
    model: str
    stop: str
    raw: Any = None


class Provider(Protocol):
    name: str

    async def complete(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        max_tokens: int,
        purpose: Purpose,
    ) -> Completion: ...

    async def structured[T: BaseModel](
        self, *, system: str, user: str, schema: type[T], max_tokens: int, purpose: Purpose
    ) -> tuple[T, int, int, str]: ...

    async def embed(self, texts: list[str]) -> list[list[float]]: ...


def strict_schema(model: type[BaseModel]) -> dict[str, Any]:
    """JSON schema accepted by strict structured-output modes (OpenAI and Claude):
    every object lists all properties as required and forbids additional properties; refs inlined."""
    schema = model.model_json_schema()
    defs = schema.pop("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                return walk(defs[node["$ref"].split("/")[-1]])
            out = {
                # "properties" maps field names to schemas: a field may be called "title" or "default"
                k: ({name: walk(sub) for name, sub in v.items()} if k == "properties" else walk(v))
                for k, v in node.items()
                if k not in ("title", "default")
            }
            if out.get("type") == "object" and "properties" in out:
                out["required"] = list(out["properties"].keys())
                out["additionalProperties"] = False
            return out
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    result: dict[str, Any] = walk(schema)
    return result
