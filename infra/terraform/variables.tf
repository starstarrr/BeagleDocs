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
  description = "Region for Azure OpenAI (may differ from the app region because of model availability)"
  type        = string
  default     = "canadaeast"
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
