"""Cloudflare Workers AI through its OpenAI-compatible endpoint
(https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1). Chat and structured output only: search
vectors stay local, because the pgvector column is fixed at 512 dimensions and mixing embedders is refused.

Free plan: 10,000 neurons a day (resets 00:00 UTC); past that, calls fail and the gateway falls back to offline.
"""

from __future__ import annotations

from typing import Any

import openai

from papertrail.core.config import Settings
from papertrail.llm.providers.openai_compat import OpenAICompatProvider

BASE_URL = "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1"


class CloudflareProvider(OpenAICompatProvider):
    name = "cloudflare"
    label = "Cloudflare Workers AI"
    strict = False  # the strict flag is OpenAI-specific; schemas are still sent and every result is validated
    null_content_ok = False  # Workers AI rejects content: null ("Type mismatch ... 'string' not in 'null'")

    def __init__(self, settings: Settings, *, http_client: Any = None) -> None:
        self._client = openai.AsyncOpenAI(
            api_key=settings.cloudflare_api_token.get_secret_value(),
            base_url=BASE_URL.format(account_id=settings.cloudflare_account_id),
            timeout=settings.llm_timeout_seconds,
            max_retries=2,
            http_client=http_client,
        )
        self.model = settings.cloudflare_model
        self.reasoning_effort = settings.cloudflare_reasoning_effort

    def extra_body(self) -> dict[str, Any]:
        # gpt-oss models reason before answering; "low" keeps latency and neurons down for agent turns
        return {"reasoning_effort": self.reasoning_effort} if "gpt-oss" in self.model else {}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("Cloudflare is used for chat only; the gateway embeds locally")
