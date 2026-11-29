output "api_url" {
  value = "https://${azurerm_container_app.api.ingress[0].fqdn}"
}

output "resource_group" {
  value = azurerm_resource_group.main.name
}

output "api_app_name" {
  value = azurerm_container_app.api.name
}

output "worker_app_name" {
  value = azurerm_container_app.worker.name
}

output "github_deploy_client_id" {
  description = "Set as the AZURE_CLIENT_ID repository variable"
  value       = try(azuread_application.github[0].client_id, "")
}

output "tenant_id" {
  value = data.azurerm_client_config.current.tenant_id
}

output "subscription_id" {
  value = data.azurerm_client_config.current.subscription_id
}

output "public_base_url" {
  description = "Use this for the Google OAuth redirect URI: <public_base_url>/api/connections/google/callback"
  value       = local.public_base_url
}

output "llm_provider" {
  value = local.llm_provider
}
