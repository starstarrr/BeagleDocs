"""Provider message mapping (no network): Claude replays native content; tool results merge into one turn."""

from __future__ import annotations

from papertrail.llm.providers.anthropic_provider import AnthropicProvider
from papertrail.llm.providers.azure_openai import AzureOpenAIProvider
from papertrail.llm.types import Message, ToolCall


def test_anthropic_mapping_merges_tool_results_and_replays_raw() -> None:
    raw = [
        {"type": "thinking", "thinking": "", "signature": "sig"},
        {"type": "tool_use", "id": "t1", "name": "a", "input": {}},
    ]
    msgs = [
        Message("user", "q"),
        Message(
            "assistant",
            "",
            [ToolCall("t1", "a", {}), ToolCall("t2", "b", {})],
            raw=raw,
            raw_provider="anthropic",
        ),
        Message("tool", "r1", tool_call_id="t1"),
        Message("tool", "r2", tool_call_id="t2", is_error=True),
    ]
    out = AnthropicProvider._to_messages(msgs)
    assert out[1] == {"role": "assistant", "content": raw}  # thinking blocks passed back unchanged
    assert out[2]["role"] == "user" and len(out[2]["content"]) == 2
    assert out[2]["content"][1]["is_error"] is True


def test_anthropic_mapping_rebuilds_foreign_assistant_turns() -> None:
    msgs = [Message("user", "q"), Message("assistant", "hi", [ToolCall("t1", "a", {"x": 1})])]
    out = AnthropicProvider._to_messages(msgs)
    assert out[1]["content"][0] == {"type": "text", "text": "hi"}
    assert out[1]["content"][1]["type"] == "tool_use"


def test_openai_mapping_uses_tool_role_and_json_arguments() -> None:
    msgs = [
        Message("user", "q"),
        Message("assistant", "", [ToolCall("c1", "f", {"k": "v"})]),
        Message("tool", "ok", tool_call_id="c1"),
    ]
    out = AzureOpenAIProvider._to_messages("sys", msgs)
    assert out[0] == {"role": "system", "content": "sys"}
    assert out[2]["tool_calls"][0]["function"]["arguments"] == '{"k": "v"}'
    assert out[3] == {"role": "tool", "tool_call_id": "c1", "content": "ok"}


def test_strict_schema_keeps_fields_named_like_schema_keywords() -> None:
    from pydantic import BaseModel

    from papertrail.llm.types import strict_schema

    class Item(BaseModel):
        title: str
        default: int = 0

    class Out(BaseModel):
        items: list[Item]

    s = strict_schema(Out)
    item = s["properties"]["items"]["items"]
    assert set(item["properties"]) == {"title", "default"} and item["required"] == ["title", "default"]
    assert "title" not in s and "default" not in item["properties"]["default"]  # keywords still stripped
