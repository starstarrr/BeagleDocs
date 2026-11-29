variable "name" {
  description = "Base name for all resources"
  type        = string
  default     = "papertrail"
}

variable "location" {
  description = "Azure region (Canada Central is closest to Vancouver; pick one with Azure OpenAI quota)"
  type        = string
  default     = "canadacentral"
}

variable "image" {
  description = "Container image for API and worker (GHCR, public package)"
  type        = string
  default     = "ghcr.io/starstarrr/papertrail-api:latest"
}

variable "database_url" {
  description = "PostgreSQL URL (Prisma Postgres or Azure Database for PostgreSQL), stored in Key Vault"
  type        = string
  sensitive   = true
}

variable "enable_openai" {
  description = "Create an Azure OpenAI account with chat + embedding deployments (needs quota on the subscription)"
  type        = bool
  default     = true
}

variable "openai_location" {
  description = "Region for Azure OpenAI (GlobalStandard deployments). Azure for Students only allows a few regions (canadacentral, francecentral, westus2, norwayeast, belgiumcentral)"
  type        = string
  default     = "canadacentral"
}

variable "chat_model" {
  type    = object({ name = string, version = string, capacity = number })
  default = { name = "gpt-4o-mini", version = "2024-07-18", capacity = 20 }
}

variable "embedding_model" {
  type    = object({ name = string, version = string, capacity = number })
  default = { name = "text-embedding-3-small", version = "1", capacity = 20 }
}

variable "github_repository" {
  description = "owner/repo allowed to deploy through OIDC (empty disables the federated identity)"
  type        = string
  default     = "starstarrr/PaperTrail"
}

variable "global_daily_usd_cap" {
  description = "Hard daily spend cap enforced by the app's LLM gateway"
  type        = number
  default     = 3
}

variable "enable_ocr" {
  description = "Create an Azure AI Document Intelligence account for OCR of scans and photos (F0 free tier: 500 pages/month)"
  type        = bool
  default     = true
}

variable "public_base_url" {
  description = "Public address of the site (links in emails, Gmail redirect, calendar feed). Empty = the API's Container Apps address"
  type        = string
  default     = ""
}

variable "llm_provider" {
  description = "offline | azure_openai | anthropic | cloudflare. Empty = azure_openai when enable_openai, else anthropic when a key is set, else cloudflare when a token is set, else offline"
  type        = string
  default     = ""
  validation {
    condition     = contains(["", "offline", "azure_openai", "anthropic", "cloudflare"], var.llm_provider)
    error_message = "llm_provider must be empty, offline, azure_openai, anthropic or cloudflare."
  }
}

variable "anthropic_api_key" {
  description = "Claude API key (optional), stored in Key Vault. Pass with TF_VAR_anthropic_api_key"
  type        = string
  default     = ""
  sensitive   = true
}

variable "anthropic_model" {
  description = "Claude model when llm_provider is anthropic (claude-haiku-5-5 is cheap, claude-opus-5-5 is strongest)"
  type        = string
  default     = "claude-haiku-5-5"
}

variable "google_client_id" {
  description = "Google OAuth Web client id for Gmail import (optional; empty hides Connect Gmail)"
  type        = string
  default     = ""
}

variable "google_client_secret" {
  description = "Google OAuth client secret, stored in Key Vault. Pass with TF_VAR_google_client_secret"
  type        = string
  default     = ""
  sensitive   = true
}

variable "smtp" {
  description = "SMTP for password reset and reminder emails (optional; empty host = mail is only logged)"
  type = object({
    host     = string
    port     = number
    username = string
    from     = string
  })
  default = { host = "", port = 587, username = "", from = "BeagleDocs <no-reply@beagledocs.invalid>" }
}

variable "smtp_password" {
  description = "SMTP password or API key, stored in Key Vault. Pass with TF_VAR_smtp_password"
  type        = string
  default     = ""
  sensitive   = true
}

variable "cloudflare_account_id" {
  description = "Cloudflare account id for Workers AI (not secret; it is in the dashboard URL)"
  type        = string
  default     = ""
}

variable "cloudflare_api_token" {
  description = "Cloudflare API token with Workers AI Read + Edit, stored as a secret. Pass with TF_VAR_cloudflare_api_token"
  type        = string
  default     = ""
  sensitive   = true
}

variable "cloudflare_model" {
  description = "Workers AI chat model"
  type        = string
  default     = "@cf/openai/gpt-oss-120b"
}
