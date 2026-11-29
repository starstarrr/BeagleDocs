"""Runtime configuration. Everything comes from environment variables prefixed PAPERTRAIL_."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

EMBEDDING_DIM = 512  # every provider is asked for 512-d vectors so the pgvector column never changes


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PAPERTRAIL_", env_file=".env", extra="ignore")

    env: Literal["dev", "test", "prod"] = "dev"
    database_url: str = "postgresql+asyncpg://papertrail:papertrail@localhost:5432/papertrail"
    db_pool_size: int = 5
    secret_key: SecretStr = SecretStr("dev-only-insecure-key-change-me-0123456789")
    public_base_url: str = "http://localhost:5173"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    cookie_secure: bool = False
    access_token_minutes: int = 15
    refresh_token_days: int = 14

    # LLM
    llm_provider: Literal["offline", "azure_openai", "anthropic", "cloudflare"] = "offline"
    azure_openai_endpoint: str = ""
    azure_openai_api_key: SecretStr = SecretStr("")
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_chat_deployment: str = "gpt-4o-mini"
    azure_openai_embedding_deployment: str = "text-embedding-3-small"
    anthropic_api_key: SecretStr = SecretStr("")
    anthropic_model: str = "claude-haiku-5-5"
    # Cloudflare Workers AI (OpenAI-compatible endpoint). Token needs Workers AI Read + Edit.
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_model: str = "@cf/openai/gpt-oss-120b"
    cloudflare_reasoning_effort: Literal["low", "medium", "high"] = "low"
    # Demo accounts extract with the rule engine (it is exact on the demo documents) so visitors do not use up the
    # model's daily allowance; questions in the demo still go to the model.
    demo_uses_model: bool = False
    llm_timeout_seconds: float = 45.0
    user_daily_token_budget: int = 400_000
    global_daily_usd_cap: float = 5.0

    # Email (password reset, reminders). "log" keeps mail local; "smtp" sends through any SMTP provider.
    email_backend: Literal["log", "smtp"] = "log"
    email_from: str = "PaperTrail <no-reply@papertrail.invalid>"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    reminders_enabled: bool = True

    # Gmail import (Google OAuth client, "Web application" type). Empty = the Connect Gmail button is hidden.
    google_client_id: str = ""
    google_client_secret: SecretStr = SecretStr("")
    email_sync_max_messages: int = 40
    email_sync_every_hours: int = 6

    # OCR (Azure AI Document Intelligence, keyless). Empty = scanned files are rejected with ocr_not_configured.
    docintel_endpoint: str = ""
    ocr_max_pages: int = 50

    # Storage
    storage_backend: Literal["local", "azure_blob"] = "local"
    storage_dir: str = "storage"
    azure_storage_account_url: str = ""
    azure_storage_container: str = "documents"

    # Limits
    max_upload_mb: int = 20
    max_pages: int = 300
    max_documents_per_workspace: int = 200
    agent_max_steps: int = 8
    agent_timeout_seconds: float = 90.0

    # Run the job worker inside the API process (single-container deploys such as Render)
    embedded_worker: bool = True

    # Demo workspace for judges / visitors
    demo_enabled: bool = True

    # Observability
    applicationinsights_connection_string: SecretStr = SecretStr("")
    log_level: str = "INFO"
    metrics_token: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def _fail_closed_in_prod(self) -> Settings:
        if self.env == "prod":
            key = self.secret_key.get_secret_value()
            if len(key) < 32 or key.startswith("dev-only"):
                raise ValueError(
                    "PAPERTRAIL_SECRET_KEY must be a random value of at least 32 characters in prod"
                )
            if not self.cookie_secure:
                raise ValueError("PAPERTRAIL_COOKIE_SECURE must be true in prod")
            if self.llm_provider == "azure_openai" and not self.azure_openai_endpoint:
                raise ValueError("PAPERTRAIL_AZURE_OPENAI_ENDPOINT is required for the azure_openai provider")
            if self.llm_provider == "cloudflare" and not (
                self.cloudflare_account_id and self.cloudflare_api_token.get_secret_value()
            ):
                raise ValueError(
                    "PAPERTRAIL_CLOUDFLARE_ACCOUNT_ID and PAPERTRAIL_CLOUDFLARE_API_TOKEN are required for cloudflare"
                )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
