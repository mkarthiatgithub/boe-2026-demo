terraform {
  required_version = ">= 1.6.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }

  # Partial backend config: values come from `-backend-config=backend.hcl`
  # (see backend.hcl.example and scripts/bootstrap-tfstate.sh).
  # For credential-free checks use `terraform init -backend=false`.
  backend "azurerm" {}
}

provider "azurerm" {
  features {}
  # subscription_id is read from ARM_SUBSCRIPTION_ID.
  # In CI, auth uses OIDC (ARM_USE_OIDC=true) so no client secret is stored.
}
