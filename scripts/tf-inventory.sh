#!/usr/bin/env bash
# Build an Ansible inventory from Terraform outputs.
# Usage: scripts/tf-inventory.sh > infra/ansible/inventory.ini
set -euo pipefail
cd "$(dirname "$0")/../infra/terraform"
IP=$(terraform output -raw public_ip)
USER=$(terraform output -raw admin_username)
cat <<INI
[app]
${IP} ansible_user=${USER}

[app:vars]
ansible_python_interpreter=/usr/bin/python3
INI
