"""Deterministic provider: no network, no keys. Powers CI, evals, the zero-config demo and the fallback path.

- embed(): feature-hashed bag of words + character trigrams, L2 normalized (512-d).
- complete(): delegates to the agent's rule-based policy (same tool interface as real models).
- structured(): not supported; services use their rule-based extractors instead.
"""

from __future__ import annotations

import hashlib
import math

from pydantic import BaseModel

from papertrail.core.config import EMBEDDING_DIM
from papertrail.engine import tokenize
from papertrail.llm.types import Completion, Message, Purpose, ToolSpec


def _bucket(feature: str) -> tuple[int, float]:
    h = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    n = int.from_bytes(h, "little")
    return n % EMBEDDING_DIM, (1.0 if (n >> 63) & 1 else -1.0)


def hash_embed(text: str) -> list[float]:
    vec = [0.0] * EMBEDDING_DIM
    tokens = tokenize(text)
    for tok in tokens:
        i, sign = _bucket("w:" + tok)
        vec[i] += sign
        padded = f"#{tok}#"
        for j in range(len(padded) - 2):
            i, sign = _bucket("c:" + padded[j : j + 3])
            vec[i] += 0.3 * sign
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        vec[0] = 1.0  # empty text still gets a valid unit vector
        return vec
    return [v / norm for v in vec]


class OfflineProvider:
    name = "offline"
    model = "offline"

    async def complete(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        max_tokens: int,
        purpose: Purpose,
    ) -> Completion:
        from papertrail.agent.offline_policy import decide

        text, calls = decide(messages, tools)
        return Completion(
            text=text,
            tool_calls=calls,
            tokens_in=0,
            tokens_out=0,
            model="offline",
            stop="tool_use" if calls else "end_turn",
        )

    async def structured[T: BaseModel](
        self, *, system: str, user: str, schema: type[T], max_tokens: int, purpose: Purpose
    ) -> tuple[T, int, int, str]:
        raise NotImplementedError("offline provider has no structured generation")

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [hash_embed(t) for t in texts]
