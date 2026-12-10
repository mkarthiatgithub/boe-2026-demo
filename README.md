# TaskFlow: a small cloud-native demo

TaskFlow is a small task-tracking REST API that shows a full delivery path end to end:

| Area | What it shows | Where |
|---|---|---|
| Application | Python **FastAPI** REST API with Postgres 17, tests with pytest | `app/`, `tests/` |
| Containers | Slim non-root images with health checks, **Docker Compose** stack (API, DB, MCP server) with health-based start-up order | `Dockerfile`, `mcp_server/Dockerfile`, `docker-compose.yml` |
| AI tooling | An **MCP server** (6 tools, a resource and a prompt) that lets an AI assistant (Claude Code / Claude Desktop) query and change tasks through the API | `mcp_server/`, `.mcp.json` |
| Infrastructure as Code | **Terraform** on **Azure**: resource group, network, NSG, Ubuntu VM | `infra/terraform/` |
| Configuration | **Ansible** playbook that installs Docker and starts the stack on the VM | `infra/ansible/` |
| CI/CD | **GitHub Actions**: lint, test, build, scan, push image, Terraform plan/apply, deploy, smoke test | `.github/workflows/` |

---

## Architecture

```
                       ┌──────────────────────── GitHub ────────────────────────┐
  git push / PR  ───▶  │  Actions: ci.yml (lint, test, build, smoke, IaC scan)   │
                       │           cd.yml (GHCR push, tf plan/apply, ansible)    │
                       └───────────────┬───────────────────────┬────────────────┘
                                       │ image                 │ OIDC login
                                       ▼                       ▼
                              ghcr.io/<owner>/tasks-*    ┌──────────── Azure ─────────────┐
                                                         │ Resource group                 │
                                                         │  ├─ VNet / subnet / NSG        │
                                                         │  ├─ Public IP                  │
                                                         │  └─ Ubuntu VM (Standard_B1s)   │
                                                         │       └─ docker compose:       │
                                                         │          api ─ db, mcp :8001   │
                                                         └────────────────────────────────┘

  Local / laptop:
    Claude Code / Claude Desktop ──(MCP: HTTP :8001/mcp or stdio)──▶ mcp ──(HTTP)──▶ api :8000 ──▶ db
```

**Request flow:** a client (curl, Swagger UI, or an AI assistant via MCP) calls the API on port 8000. The API stores tasks in Postgres. The MCP server is a thin adapter: each MCP tool maps to one API call, so the AI never touches the database directly.

---

## Project structure

```
.
├── app/                    # FastAPI service
│   ├── main.py             #   routes: /health, /tasks, /docs
│   ├── models.py, schemas.py, db.py, config.py
├── mcp_server/             # MCP server (Python MCP SDK), :8001/mcp
│   ├── server.py           #   ~120 lines: 6 tools, 1 resource, 1 prompt
│   └── Dockerfile
├── tests/                  # pytest: API + MCP tools end to end (SQLite, no Docker needed)
├── scripts/
│   ├── mcp_smoke_test.py     # calls the running MCP server like an AI client
│   ├── bootstrap-tfstate.sh  # one-time remote-state storage
│   └── tf-inventory.sh       # Ansible inventory from Terraform outputs
├── Dockerfile              # API image
├── docker-compose.yml      # db + api + mcp
├── .mcp.json               # Claude Code in this folder auto-connects to the MCP server
├── .env.example
├── infra/
│   ├── terraform/          # Azure RG, VNet, NSG, public IP, VM
│   │   ├── main.tf, variables.tf, outputs.tf, versions.tf
│   │   ├── backend.hcl.example, terraform.tfvars.example
│   │   └── .tflint.hcl
│   └── ansible/            # roles: docker, app
│       ├── site.yml, ansible.cfg, requirements.yml
│       └── roles/
├── .github/workflows/
│   ├── ci.yml              # PRs and main: lint, test, build, smoke, IaC checks
│   └── cd.yml              # main: publish images, plan; manual: apply + deploy
├── docs/
│   └── DEMO.md             # 5-minute demo script
├── Makefile                # make install / up / down / ps / logs / test / lint / fmt / smoke
└── README.md
```

---

## Prerequisites

| Tool | Needed for | Version (tested) |
|---|---|---|
| Docker + Docker Compose v2 | local run | Docker 27+ |
| Python | running tests without Docker | 3.12 |
| Terraform | Azure infra | 1.9+ (azurerm ~> 4.0) |
| Azure CLI (`az`) | login for Terraform | 2.60+ |
| Ansible | deploy to the VM | 2.16+ |
| Claude Desktop or Claude Code | trying the MCP tools | latest |

---

## Run locally (2 minutes)

```bash
git clone https://github.com/mkarthiatgithub/boe-2026-demo.git
cd boe-2026-demo
cp .env.example .env        # optional, defaults work as is
make up                     # = docker compose up -d --build
make ps                     # wait until api is "healthy"
```

- Swagger UI: http://localhost:8000/docs
- Health: http://localhost:8000/health
- MCP endpoint: http://localhost:8001/mcp

```bash
curl -X POST localhost:8000/tasks -H 'content-type: application/json' \
     -d '{"title": "Prepare interview demo"}'
curl localhost:8000/tasks
curl -X PATCH localhost:8000/tasks/1/complete
```

Start-up order is health-based: `api` waits for a healthy Postgres, `mcp` waits for a healthy `api`.

Stop with `make down` (`docker compose down -v` also wipes the database).

### Develop and test

```bash
make install   # .venv with app, MCP and dev dependencies
make test      # pytest: API + MCP server, no Docker or Postgres needed
make lint      # ruff check + format check
```

The API reads `DATABASE_URL` (defaults to a local SQLite file), so `uvicorn app.main:app --reload` also works without Docker.

---

## Use the MCP server with an AI assistant

The `mcp` service speaks MCP over Streamable HTTP at **http://localhost:8001/mcp**. Each tool is one API call.

| Kind | Name | Does |
|---|---|---|
| tool | `list_tasks(done?)` | List all, open or completed tasks |
| tool | `get_task(task_id)` | Fetch one task |
| tool | `create_task(title, description?)` | Add a task |
| tool | `complete_task(task_id)` | Mark a task done |
| tool | `delete_task(task_id)` | Delete a task |
| tool | `get_health()` | Check API and database health |
| resource | `tasks://open` | Open tasks as JSON |
| prompt | `plan_my_day` | Turn open tasks into a prioritised plan |

**Claude Code:** run `claude` in the repo folder; it picks up `.mcp.json`. Or from anywhere:

```bash
claude mcp add --transport http tasks http://localhost:8001/mcp
```

Then ask: *"Add a task to update my CV, then show me what's still open."*

**Claude Desktop or other stdio clients** (after `make install`):

```json
{
  "mcpServers": {
    "tasks": {
      "command": "/path/to/repo/.venv/bin/python",
      "args": ["-m", "mcp_server.server"],
      "cwd": "/path/to/repo",
      "env": { "TASKS_API_URL": "http://localhost:8000" }
    }
  }
}
```

**MCP Inspector:** `npx @modelcontextprotocol/inspector`, choose *Streamable HTTP*, connect to `http://localhost:8001/mcp`.

**Scripted check:** `make smoke` lists the tools and calls a few, like an AI client would.

API errors (for example a 404) come back to the model as MCP tool errors such as *"Task 42 not found"*, so the assistant can explain what went wrong.

---

## Deploy to Azure

### 1. Provision with Terraform

```bash
az login
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)

./scripts/bootstrap-tfstate.sh > infra/terraform/backend.hcl   # once: storage account for remote state
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars                  # set your SSH public key and ssh_allowed_cidr
terraform init -backend-config=backend.hcl
terraform plan -out tfplan
terraform apply tfplan
terraform output                                              # public_ip, api_url, mcp_url, ssh_command
```

Creates (azurerm 4.x): resource group, VNet + subnet, network security group (SSH 22 from `ssh_allowed_cidr` only, API 8000, MCP 8001), static public IP, NIC, and an Ubuntu 24.04 `Standard_B1s` VM. Terraform state lives in an Azure Storage account so CI and laptops share it.

### 2. Configure and deploy with Ansible

```bash
cd ../..
./scripts/tf-inventory.sh > infra/ansible/inventory.ini       # inventory built from Terraform outputs
cd infra/ansible
ansible-galaxy collection install -r requirements.yml
ansible-playbook site.yml -e app_image_registry=ghcr.io/<owner> -e app_postgres_password=<secret>
curl "$(terraform -chdir=../terraform output -raw api_url)"
```

`site.yml` runs two roles: `docker` installs Docker Engine, and `app` templates a Compose file into `/opt/tasksdemo` that pulls `ghcr.io/<owner>/tasks-api` and `ghcr.io/<owner>/tasks-mcp`.

### 3. Tear down (avoid charges)

```bash
terraform -chdir=infra/terraform destroy
```

---

## CI/CD

| Workflow | Trigger | Steps |
|---|---|---|
| `ci.yml` | pull request and push to `main` | ruff + pytest → build both images → Compose smoke test on `/health` → `terraform fmt` / `validate` / tflint → ansible-lint → Checkov security scan |
| `cd.yml` | push to `main` | push `tasks-api` and `tasks-mcp` images to GHCR → Azure login via OIDC → `terraform plan` (shown in the job summary) |
| `cd.yml` | manual run with `deploy = true` | the above, then `terraform apply` → Ansible deploy → smoke test, gated by the `production` environment (optional approval) |

The Azure jobs switch on only when these are set in the repository settings:

| Kind | Name | Purpose |
|---|---|---|
| Variable | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | App registration with a federated credential (OIDC, no client secret stored) |
| Variable | `TFSTATE_RG`, `TFSTATE_SA` | Remote state, from `bootstrap-tfstate.sh` |
| Variable | `SSH_PUBLIC_KEY` | Key installed on the VM |
| Secret | `SSH_PRIVATE_KEY` | Used by Ansible to reach the VM |
| Secret | `POSTGRES_PASSWORD` | Database password on the VM |

Without them, CD still builds and publishes the images, so forks and fresh clones stay green.

---

## How AI tools were used in development

- **MCP** is part of the product: the `mcp_server/` lets an assistant operate the API through typed tools.
- **Claude Code** was used as a pair programmer for scaffolding, tests, Terraform, and this README. Every change was reviewed and committed in small, meaningful commits (see `git log --oneline`).

---

## Design choices and trade-offs

- **One VM + Compose** instead of AKS: cheapest and easiest to explain in a short demo; the same images would run on AKS or Azure Container Apps.
- **GHCR** instead of Azure Container Registry: free and tied to the repo. Switching to ACR is a small change in `cd.yml`.
- **Plan on every push, apply on demand**: merges never change cloud resources by surprise; deploys go through a `production` environment gate.
- **OIDC** for Azure login: no long-lived cloud secrets in GitHub.
- **MCP server calls the API, not the DB**: business rules live in one place and the AI gets the same validation as any other client.
- **Tests cover the AI path**: the MCP tests connect a real MCP client to the server in-process, which calls the real FastAPI app.
- **Tables created on start-up** rather than migrations, to keep it small; Alembic would be next.

## Next steps (if this were production)

Alembic migrations, managed Postgres (Azure Database for PostgreSQL), HTTPS via a reverse proxy, auth on the API, monitoring with Azure Monitor, and moving to Container Apps or AKS.
