terraform {
  required_version = ">= 1.6"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.10" }
    azuread = { source = "hashicorp/azuread", version = "~> 3.0" }
    random  = { source = "hashicorp/random", version = "~> 3.6" }
  }
  # Remote state: create the storage account once (see README), then uncomment.
  # backend "azurerm" {
  #   resource_group_name  = "papertrail-tfstate"
  #   storage_account_name = "<unique>"
  #   container_name       = "tfstate"
  #   key                  = "papertrail.tfstate"
  #   use_azuread_auth     = true
  # }
}

provider "azurerm" {
  features {
    key_vault { purge_soft_delete_on_destroy = false }
  }
  storage_use_azuread = true
}

provider "azuread" {}
