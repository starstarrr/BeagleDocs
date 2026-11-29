"""Azure OpenAI provider (openai SDK). Supports API keys or keyless Entra ID auth (managed identity)."""

from __future__ import annotations

from typing import Any

import openai

from papertrail.core.config import EMBEDDING_DIM, Settings
from papertrail.llm.providers.openai_compat import OpenAICompatProvider


class AzureOpenAIProvider(OpenAICompatProvider):
    name = "azure_openai"
    label = "Azure OpenAI"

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

    async def embed(self, texts: list[str]) -> list[list[float]]:
        resp = await self._call(
            self._client.embeddings.create(model=self.embedding_model, input=texts, dimensions=EMBEDDING_DIM)
        )
        return [d.embedding for d in resp.data]
