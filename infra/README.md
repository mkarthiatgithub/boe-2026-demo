# Infrastructure

Azure infrastructure for the demo, as code.

```
infra/
├── terraform/   # Azure: resource group, VNet/subnet, NSG, static public IP, Ubuntu 24.04 VM (B1s)
└── ansible/     # Installs Docker on the VM and runs the Compose stack (api + db + mcp)
scripts/
├── bootstrap-tfstate.sh   # one-time: storage account for remote Terraform state
└── tf-inventory.sh        # Terraform outputs -> Ansible inventory
```

## Check it without any cloud account

```bash
cd infra/terraform
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
tflint --init && tflint

cd ../ansible
ansible-playbook --syntax-check -i inventory.ini.example site.yml
ansible-lint .

checkov -d . --config-file .checkov.yaml   # from the repo root
```

These are exactly the checks the `CI` workflow runs on every pull request.

## Deploy to Azure by hand

```bash
az login
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)

./scripts/bootstrap-tfstate.sh > infra/terraform/backend.hcl   # once
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars                  # set your SSH key and IP
terraform init -backend-config=backend.hcl
terraform plan -out tfplan
terraform apply tfplan

cd ../.. && ./scripts/tf-inventory.sh > infra/ansible/inventory.ini
cd infra/ansible
ansible-galaxy collection install -r requirements.yml
ansible-playbook site.yml -e app_image_registry=ghcr.io/<owner> -e app_postgres_password=<secret>

curl "$(terraform -chdir=../terraform output -raw api_url)"
```

Tear down with `terraform destroy` (the VM costs money while it runs).

## Deploy from GitHub Actions

`CD` runs on every push to `main`. It always publishes `tasks-api` and `tasks-mcp`
images to GHCR. The Azure jobs switch on only when the repository has these set:

| Kind | Name | Value |
|------|------|-------|
| Variable | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | App registration with a federated credential for this repo (OIDC, no client secret) |
| Variable | `TFSTATE_RG`, `TFSTATE_SA` | From `bootstrap-tfstate.sh` |
| Variable | `SSH_PUBLIC_KEY` | Public key for the VM |
| Secret | `SSH_PRIVATE_KEY` | Matching private key, used by Ansible |
| Secret | `POSTGRES_PASSWORD` | Database password on the VM |

With those set, each push to `main` produces a Terraform plan in the job summary.
Applying needs a manual run (**Actions → CD → Run workflow → deploy = true**) and
passes through the `production` environment, where you can require an approval.
