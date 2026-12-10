# TaskFlow demo script (about 5 minutes)

> Timings are targets. Rehearse once end to end with a timer.

## Before the call (prep checklist)

- [ ] `make down && make up` once, so images are cached and the demo starts in seconds.
- [ ] Seed two tasks: `curl -X POST localhost:8000/tasks -H 'Content-Type: application/json' -d '{"title":"Write Terraform"}'` (and one more).
- [ ] Run `make smoke` once, then open `claude` in the repo folder (it auto-connects via `.mcp.json`) and approve the `tasks` server so no permission prompt appears live.
- [ ] Azure VM is **already deployed** (`terraform apply` takes a few minutes; don't do it live). Note its IP.
- [ ] A recent green CI run and a green **manual deploy** run (`deploy = true`) are open in browser tabs, plus a small PR ready to merge (e.g. a version bump).
- [ ] Repo variables and secrets for Azure are set (see README › CI/CD), or the Azure jobs will be skipped.
- [ ] Terminal font large, notifications off, tabs: repo in editor, terminal, browser (Swagger, GitHub Actions, Azure portal).
- [ ] Backup: a screen recording of the full demo in case Wi-Fi or Azure misbehaves.

---

## 0:00 – 0:30 · The pitch

> "TaskFlow is a small task API, but the point is the delivery path around it: containers, infrastructure as code on Azure, a CI/CD pipeline, and an MCP server so an AI assistant can use the app safely through the API."

Show the README table and architecture diagram for about 10 seconds.

## 0:30 – 1:15 · Repo tour

Open the editor tree and point at each folder in one sentence:

- `app/` FastAPI service, `tests/` pytest (API and MCP).
- `mcp_server/` the MCP adapter, `.mcp.json` for Claude Code.
- `docker-compose.yml` the local stack.
- `infra/terraform` Azure, `infra/ansible` VM setup.
- `.github/workflows` CI and CD.

Run `git log --oneline | head -15`:

> "I built it in small commits: scaffold, API, tests, Docker, Compose, MCP, Terraform, Ansible, CI, CD, docs."

## 1:15 – 2:00 · Docker Compose locally

```bash
make up
make ps                    # db, api, mcp all healthy
curl localhost:8000/health
```

Open http://localhost:8000/docs, create a task with **Try it out**, then `GET /tasks`.

> "Start-up is health-based: the API waits for a healthy Postgres, and the MCP server waits for a healthy API."

## 2:00 – 3:00 · MCP in action (the highlight)

In Claude Code, in the repo folder (`.mcp.json` connects it to `localhost:8001/mcp`):

1. *"Add a task to update my CV, then show me what's still open."* → `create_task`, then `list_tasks(done=false)`.
2. *"Mark 'Write Terraform' as done."* → `list_tasks` to find the id, then `complete_task`.
3. Refresh Swagger `GET /tasks` to show the change really landed in Postgres.
4. If time: run the `plan_my_day` prompt to turn open tasks into a prioritised plan.

> "The MCP server only calls the public API, so business rules stay in one place. It's about 120 lines, and adding a tool is one decorated function. The tests connect a real MCP client to it, so CI checks the AI path too."

Backup if Claude is slow: `make smoke`, or MCP Inspector (`npx @modelcontextprotocol/inspector`) to show the tool schemas.

## 3:00 – 3:45 · Terraform on Azure

```bash
cd infra/terraform
terraform plan             # "No changes" because it's already applied
terraform output           # public_ip, api_url, mcp_url, ssh_command
curl "$(terraform output -raw api_url)"
```

Flip to the Azure portal resource group for 5 seconds: VM, NSG, public IP.

> "Everything here is in code. `terraform destroy` removes it all, which is how I keep costs at zero between demos. State lives in an Azure Storage backend so CI and my laptop share it, and SSH is only open to my IP."

Mention Ansible in one line: "Two Ansible roles: `docker` installs the engine, `app` templates a Compose file that pulls my images from GHCR. The inventory is generated from Terraform outputs."

## 3:45 – 4:45 · CI/CD

1. Open the prepared PR → show the `ci.yml` checks: ruff + pytest, image builds, Compose smoke test, `terraform validate` + tflint, ansible-lint, Checkov.
2. Merge it → open the `cd.yml` run: images pushed to GHCR, Azure login via **OIDC (no stored secrets)**, and the Terraform plan in the job summary.
3. Show deploying: **Actions → CD → Run workflow → deploy = true**, then approve the `production` environment.

> "Merges only plan. Applying is a deliberate, approved step, so nothing in Azure changes by surprise."

4. The apply + Ansible + smoke test takes a few minutes, so show the previous green deploy run rather than waiting.

## 4:45 – 5:00 · Wrap up

> "Trade-offs: one VM plus Compose keeps it cheap and simple; next I'd add HTTPS, auth, managed Postgres and Container Apps or AKS. I used Claude Code as a pair programmer throughout and reviewed every change."

---

## Likely questions (have an answer ready)

| Question | Short answer |
|---|---|
| Why not Kubernetes? | Overkill for one service; same images run on AKS or Container Apps. |
| How are secrets handled? | `.env` locally (git-ignored); in CI, an OIDC federated credential for Azure plus GitHub secrets for the SSH key and DB password. |
| How do you keep IaC safe? | `terraform validate`, tflint, ansible-lint and Checkov on every PR; plan on merge, apply only via an approved manual run. |
| What if the deploy fails? | Smoke test fails the job; redeploy the previous image tag (images are tagged by commit SHA). |
| Why an MCP server and not just a prompt? | Typed tools with validation; the model can't run arbitrary SQL. |
| How did you use AI? | MCP is part of the product; Claude Code helped write code and tests, I reviewed and committed in small steps. |
