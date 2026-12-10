#!/usr/bin/env bash
# One-time setup: create an Azure Storage account to hold Terraform remote state.
# Requires: az CLI logged in (`az login`). Prints the backend.hcl to use.
set -euo pipefail

LOCATION="${LOCATION:-westeurope}"
RG="${TFSTATE_RG:-rg-tfstate}"
SA="${TFSTATE_SA:-sttfstate$(openssl rand -hex 3)}"
CONTAINER="tfstate"

az group create --name "$RG" --location "$LOCATION" --output none
az storage account create --name "$SA" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --min-tls-version TLS1_2 --allow-blob-public-access false --output none
az storage container create --name "$CONTAINER" --account-name "$SA" --auth-mode login --output none

cat <<HCL
# --- infra/terraform/backend.hcl ---
resource_group_name  = "$RG"
storage_account_name = "$SA"
container_name       = "$CONTAINER"
key                  = "tasksdemo-dev.tfstate"
use_azuread_auth     = true
HCL
