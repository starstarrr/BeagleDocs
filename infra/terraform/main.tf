data "azurerm_client_config" "current" {}

resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

locals {
  suffix = random_string.suffix.result
  tags   = { app = var.name, managed_by = "terraform" }
}

resource "azurerm_resource_group" "main" {
  name     = "${var.name}-rg"
  location = var.location
  tags     = local.tags
}

# ---------- Observability ----------
resource "azurerm_log_analytics_workspace" "main" {
  name                = "${var.name}-logs"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
  daily_quota_gb      = 0.5 # cost guard
  tags                = local.tags
}

resource "azurerm_application_insights" "main" {
  name                = "${var.name}-insights"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  workspace_id        = azurerm_log_analytics_workspace.main.id
  application_type    = "web"
  tags                = local.tags
}

# ---------- Identity used by the running containers (no secrets in app config) ----------
resource "azurerm_user_assigned_identity" "app" {
  name                = "${var.name}-app-id"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.tags
}

# ---------- Blob storage for uploaded documents ----------
resource "azurerm_storage_account" "docs" {
  name                            = "${var.name}docs${local.suffix}"
  resource_group_name             = azurerm_resource_group.main.name
  location                        = azurerm_resource_group.main.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false # Entra ID only
  https_traffic_only_enabled      = true
  blob_properties {
    delete_retention_policy { days = 7 }
  }
  tags = local.tags
}

resource "azurerm_storage_container" "docs" {
  name                  = "documents"
  storage_account_id    = azurerm_storage_account.docs.id
  container_access_type = "private"
}

resource "azurerm_role_assignment" "app_blob" {
  scope                = azurerm_storage_account.docs.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
}

# ---------- Key Vault for the two real secrets ----------
resource "azurerm_key_vault" "main" {
  name                       = "${var.name}-kv-${local.suffix}"
  location                   = azurerm_resource_group.main.location
  resource_group_name        = azurerm_resource_group.main.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  purge_protection_enabled   = false
  soft_delete_retention_days = 7
  tags                       = local.tags
}

resource "azurerm_role_assignment" "kv_admin_deployer" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = data.azurerm_client_config.current.object_id
}

resource "azurerm_role_assignment" "kv_app_reader" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
}

resource "random_password" "secret_key" {
  length  = 64
  special = false
}

resource "azurerm_key_vault_secret" "database_url" {
  name         = "database-url"
  value        = var.database_url
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.kv_admin_deployer]
}

resource "azurerm_key_vault_secret" "secret_key" {
  name         = "secret-key"
  value        = random_password.secret_key.result
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.kv_admin_deployer]
}

# Optional secrets: created only when a value is passed. Whether a value is set is not secret; the value is.
locals {
  optional_secret_values = {
    "anthropic-api-key"    = var.anthropic_api_key
    "google-client-secret" = var.google_client_secret
    "smtp-password"        = var.smtp_password
    "cloudflare-api-token" = var.cloudflare_api_token
  }
  optional_secret_env = {
    "anthropic-api-key"    = "PAPERTRAIL_ANTHROPIC_API_KEY"
    "google-client-secret" = "PAPERTRAIL_GOOGLE_CLIENT_SECRET"
    "smtp-password"        = "PAPERTRAIL_SMTP_PASSWORD"
    "cloudflare-api-token" = "PAPERTRAIL_CLOUDFLARE_API_TOKEN"
  }
  optional_secrets = toset([for k, v in local.optional_secret_values : k if nonsensitive(v != "")])
}

resource "azurerm_key_vault_secret" "optional" {
  for_each     = local.optional_secrets
  name         = each.key
  value        = local.optional_secret_values[each.key]
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.kv_admin_deployer]
}

# ---------- Azure OpenAI (keyless: the app identity gets "Cognitive Services OpenAI User") ----------
resource "azurerm_cognitive_account" "openai" {
  count                         = var.enable_openai ? 1 : 0
  name                          = "${var.name}-aoai-${local.suffix}"
  location                      = var.openai_location
  resource_group_name           = azurerm_resource_group.main.name
  kind                          = "OpenAI"
  sku_name                      = "S0"
  custom_subdomain_name         = "${var.name}-aoai-${local.suffix}"
  local_auth_enabled            = false # no API keys
  public_network_access_enabled = true
  tags                          = local.tags
}

resource "azurerm_cognitive_deployment" "chat" {
  count                = var.enable_openai ? 1 : 0
  name                 = var.chat_model.name
  cognitive_account_id = azurerm_cognitive_account.openai[0].id
  model {
    format  = "OpenAI"
    name    = var.chat_model.name
    version = var.chat_model.version
  }
  sku {
    name     = "GlobalStandard"
    capacity = var.chat_model.capacity
  }
}

resource "azurerm_cognitive_deployment" "embedding" {
  count                = var.enable_openai ? 1 : 0
  name                 = var.embedding_model.name
  cognitive_account_id = azurerm_cognitive_account.openai[0].id
  model {
    format  = "OpenAI"
    name    = var.embedding_model.name
    version = var.embedding_model.version
  }
  sku {
    name     = "Standard"
    capacity = var.embedding_model.capacity
  }
  depends_on = [azurerm_cognitive_deployment.chat]
}

resource "azurerm_role_assignment" "app_openai" {
  count                = var.enable_openai ? 1 : 0
  scope                = azurerm_cognitive_account.openai[0].id
  role_definition_name = "Cognitive Services OpenAI User"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
}

# ---------- Document Intelligence for OCR (keyless) ----------
resource "azurerm_cognitive_account" "docintel" {
  count                 = var.enable_ocr ? 1 : 0
  name                  = "${var.name}-ocr-${local.suffix}"
  location              = azurerm_resource_group.main.location
  resource_group_name   = azurerm_resource_group.main.name
  kind                  = "FormRecognizer"
  sku_name              = "F0"
  custom_subdomain_name = "${var.name}-ocr-${local.suffix}"
  local_auth_enabled    = false
  tags                  = local.tags
}

resource "azurerm_role_assignment" "app_docintel" {
  count                = var.enable_ocr ? 1 : 0
  scope                = azurerm_cognitive_account.docintel[0].id
  role_definition_name = "Cognitive Services User"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
}

# ---------- Container Apps (KEDA-scaled; API scales to zero) ----------
resource "azurerm_container_app_environment" "main" {
  name                       = "${var.name}-env"
  location                   = azurerm_resource_group.main.location
  resource_group_name        = azurerm_resource_group.main.name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.main.id
  tags                       = local.tags

  lifecycle {
    # Azure adds a "Consumption" workload profile to new (Express) environments by itself
    ignore_changes = [workload_profile]
  }
}

locals {
  # The API's address is known before the app exists (name + environment domain), so no dependency cycle.
  public_base_url = var.public_base_url != "" ? trimsuffix(var.public_base_url, "/") : "https://${var.name}-api.${azurerm_container_app_environment.main.default_domain}"
  llm_provider = var.llm_provider != "" ? var.llm_provider : (
    var.enable_openai ? "azure_openai" : (
      nonsensitive(var.anthropic_api_key != "") ? "anthropic" : (
        nonsensitive(var.cloudflare_api_token != "") && var.cloudflare_account_id != "" ? "cloudflare" : "offline"
      )
    )
  )
  common_env = merge(
    {
      PAPERTRAIL_ENV                       = "prod"
      PAPERTRAIL_COOKIE_SECURE             = "true"
      PAPERTRAIL_STORAGE_BACKEND           = "azure_blob"
      PAPERTRAIL_AZURE_STORAGE_ACCOUNT_URL = azurerm_storage_account.docs.primary_blob_endpoint
      PAPERTRAIL_AZURE_STORAGE_CONTAINER   = azurerm_storage_container.docs.name
      PAPERTRAIL_GLOBAL_DAILY_USD_CAP      = tostring(var.global_daily_usd_cap)
      AZURE_CLIENT_ID                      = azurerm_user_assigned_identity.app.client_id
      PAPERTRAIL_LLM_PROVIDER              = local.llm_provider
      PAPERTRAIL_ANTHROPIC_MODEL           = var.anthropic_model
      PAPERTRAIL_PUBLIC_BASE_URL           = local.public_base_url
    },
    var.google_client_id != "" ? { PAPERTRAIL_GOOGLE_CLIENT_ID = var.google_client_id } : {},
    var.cloudflare_account_id != "" ? {
      PAPERTRAIL_CLOUDFLARE_ACCOUNT_ID = var.cloudflare_account_id
      PAPERTRAIL_CLOUDFLARE_MODEL      = var.cloudflare_model
    } : {},
    var.smtp.host != "" ? {
      PAPERTRAIL_EMAIL_BACKEND = "smtp"
      PAPERTRAIL_SMTP_HOST     = var.smtp.host
      PAPERTRAIL_SMTP_PORT     = tostring(var.smtp.port)
      PAPERTRAIL_SMTP_USERNAME = var.smtp.username
      PAPERTRAIL_EMAIL_FROM    = var.smtp.from
    } : {},
    var.enable_ocr ? { PAPERTRAIL_DOCINTEL_ENDPOINT = azurerm_cognitive_account.docintel[0].endpoint } : {},
    var.enable_openai ? {
      PAPERTRAIL_AZURE_OPENAI_ENDPOINT             = azurerm_cognitive_account.openai[0].endpoint
      PAPERTRAIL_AZURE_OPENAI_CHAT_DEPLOYMENT      = azurerm_cognitive_deployment.chat[0].name
      PAPERTRAIL_AZURE_OPENAI_EMBEDDING_DEPLOYMENT = azurerm_cognitive_deployment.embedding[0].name
    } : {}
  )
}

resource "azurerm_container_app" "api" {
  name                         = "${var.name}-api"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.app.id]
  }

  # Container Apps "Express" environments (what new subscriptions get) reject Key Vault references
  # (ExpressKeyVaultSecretsNotSupported), so values are passed as Container Apps secrets: encrypted at rest,
  # never plain env values. Key Vault keeps the canonical copy.
  secret {
    name  = "database-url"
    value = var.database_url
  }
  secret {
    name  = "secret-key"
    value = random_password.secret_key.result
  }
  dynamic "secret" {
    for_each = local.optional_secrets
    content {
      name  = secret.value
      value = local.optional_secret_values[secret.value]
    }
  }
  secret {
    name  = "appinsights"
    value = azurerm_application_insights.main.connection_string
  }

  ingress {
    external_enabled = true
    target_port      = 8000
    transport        = "auto"
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = 0
    max_replicas = 3
    http_scale_rule {
      name                = "http"
      concurrent_requests = "40"
    }
    container {
      name   = "api"
      image  = var.image
      cpu    = 0.5
      memory = "1Gi"
      dynamic "env" {
        for_each = merge(local.common_env, { PAPERTRAIL_EMBEDDED_WORKER = "false" })
        content {
          name  = env.key
          value = env.value
        }
      }
      env {
        name        = "PAPERTRAIL_DATABASE_URL"
        secret_name = "database-url"
      }
      env {
        name        = "PAPERTRAIL_SECRET_KEY"
        secret_name = "secret-key"
      }
      dynamic "env" {
        for_each = local.optional_secrets
        content {
          name        = local.optional_secret_env[env.value]
          secret_name = env.value
        }
      }
      env {
        name        = "PAPERTRAIL_APPLICATIONINSIGHTS_CONNECTION_STRING"
        secret_name = "appinsights"
      }
      liveness_probe {
        transport = "HTTP"
        port      = 8000
        path      = "/healthz"
      }
      readiness_probe {
        transport = "HTTP"
        port      = 8000
        path      = "/readyz"
      }
    }
  }
  depends_on = [azurerm_role_assignment.kv_app_reader]
}

resource "azurerm_container_app" "worker" {
  name                         = "${var.name}-worker"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.app.id]
  }
  # Container Apps "Express" environments (what new subscriptions get) reject Key Vault references
  # (ExpressKeyVaultSecretsNotSupported), so values are passed as Container Apps secrets: encrypted at rest,
  # never plain env values. Key Vault keeps the canonical copy.
  secret {
    name  = "database-url"
    value = var.database_url
  }
  secret {
    name  = "secret-key"
    value = random_password.secret_key.result
  }
  dynamic "secret" {
    for_each = local.optional_secrets
    content {
      name  = secret.value
      value = local.optional_secret_values[secret.value]
    }
  }

  template {
    min_replicas = 1
    max_replicas = 1
    container {
      name    = "worker"
      image   = var.image
      cpu     = 0.25
      memory  = "0.5Gi"
      command = ["papertrail-worker"]
      dynamic "env" {
        for_each = local.common_env
        content {
          name  = env.key
          value = env.value
        }
      }
      env {
        name        = "PAPERTRAIL_DATABASE_URL"
        secret_name = "database-url"
      }
      env {
        name        = "PAPERTRAIL_SECRET_KEY"
        secret_name = "secret-key"
      }
      dynamic "env" {
        for_each = local.optional_secrets
        content {
          name        = local.optional_secret_env[env.value]
          secret_name = env.value
        }
      }
    }
  }
  depends_on = [azurerm_role_assignment.kv_app_reader]
}

# ---------- GitHub Actions deploy identity (OIDC federation, no client secret) ----------
resource "azuread_application" "github" {
  count        = var.github_repository == "" ? 0 : 1
  display_name = "${var.name}-github-deploy"
}

resource "azuread_service_principal" "github" {
  count     = var.github_repository == "" ? 0 : 1
  client_id = azuread_application.github[0].client_id
}

resource "azuread_application_federated_identity_credential" "github_main" {
  count          = var.github_repository == "" ? 0 : 1
  application_id = azuread_application.github[0].id
  display_name   = "github-production-environment"
  audiences      = ["api://AzureADTokenExchange"]
  issuer         = "https://token.actions.githubusercontent.com"
  subject        = "repo:${var.github_repository}:environment:production"
}

resource "azurerm_role_assignment" "github_deploy" {
  count                = var.github_repository == "" ? 0 : 1
  scope                = azurerm_resource_group.main.id
  role_definition_name = "Contributor"
  principal_id         = azuread_service_principal.github[0].object_id
}
