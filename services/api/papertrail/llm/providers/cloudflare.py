"""Cloudflare Workers AI through its OpenAI-compatible endpoint
(https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1). Chat and structured output only: search
vectors stay local, because the pgvector column is fixed at 512 dimensions and mixing embedders is refused.

Free plan: 10,000 neurons a day (resets 00:00 UTC). Past that, Workers AI answers 429 with error code 4006; the
call is not retried and the gateway stays offline until the reset.
"""

from __future__ import annotations

from typing import Any

import openai

from papertrail.core.config import Settings
from papertrail.llm.providers.openai_compat import OpenAICompatProvider

BASE_URL = "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1"
DAILY_ALLOWANCE_USED_UP = 4006  # "you have used up your daily free allocation of 10,000 neurons"


def is_daily_allowance_error(body: object) -> bool:
    """Cloudflare's error envelope: {"errors": [{"code": 4006, "message": ...}], "success": false}."""
    if not isinstance(body, dict):
        return False
    errors = body.get("errors")
    items = errors if isinstance(errors, list) else [body.get("error", body)]
    return any(isinstance(i, dict) and str(i.get("code")) == str(DAILY_ALLOWANCE_USED_UP) for i in items)


async def _no_retry_when_allowance_used_up(response: Any) -> None:
    """Response hook: retrying a 4006 only burns two more calls, so ask the SDK not to (`x-should-retry`)."""
    if response.status_code != 429:
        return
    await response.aread()
    try:
        body = response.json()
    except ValueError:
        return
    if is_daily_allowance_error(body):
        response.headers["x-should-retry"] = "false"


class CloudflareProvider(OpenAICompatProvider):
    name = "cloudflare"
    label = "Cloudflare Workers AI"
    strict = False  # the strict flag is OpenAI-specific; schemas are still sent and every result is validated
    null_content_ok = False  # Workers AI rejects content: null ("Type mismatch ... 'string' not in 'null'")

    def __init__(self, settings: Settings, *, http_client: Any = None) -> None:
        if http_client is None:
            http_client = openai.DefaultAsyncHttpxClient()
        hooks = http_client.event_hooks
        hooks["response"] = [*hooks.get("response", []), _no_retry_when_allowance_used_up]
        http_client.event_hooks = hooks
        self._client = openai.AsyncOpenAI(
            api_key=settings.cloudflare_api_token.get_secret_value(),
            base_url=BASE_URL.format(account_id=settings.cloudflare_account_id),
            timeout=settings.llm_timeout_seconds,
            max_retries=2,
            http_client=http_client,
        )
        self.model = settings.cloudflare_model
        self.reasoning_effort = settings.cloudflare_reasoning_effort

    @staticmethod
    def quota_exhausted(body: object) -> bool:
        return is_daily_allowance_error(body)

    def extra_body(self) -> dict[str, Any]:
        # gpt-oss models reason before answering; "low" keeps latency and neurons down for agent turns
        return {"reasoning_effort": self.reasoning_effort} if "gpt-oss" in self.model else {}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("Cloudflare is used for chat only; the gateway embeds locally")
