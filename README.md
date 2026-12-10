# Tasks demo: FastAPI + Docker Compose + MCP

A small task-tracking REST API, packaged with Docker Compose and exposed to AI
assistants through an [MCP](https://modelcontextprotocol.io) server. Built as a
showcase of application code, containers, testing and AI tooling working together.

```
 AI client (Claude Code / Desktop, MCP Inspector)
        │  MCP over Streamable HTTP  (localhost:8001/mcp)
        ▼
 ┌─────────────┐   HTTP    ┌─────────────┐   SQL    ┌──────────────┐
 │ mcp         │ ────────▶ │ api         │ ───────▶ │ db           │
 │ MCP server  │           │ FastAPI     │          │ Postgres 17  │
 └─────────────┘           └─────────────┘          └──────────────┘
                              localhost:8000            volume: pgdata
```

## Project structure

| Path | What it is |
| --- | --- |
| `app/` | FastAPI service: models (SQLAlchemy), schemas (Pydantic), routes in `main.py` |
| `mcp_server/` | MCP server (`server.py`) that wraps the API as AI tools, plus its own `Dockerfile` |
| `tests/` | pytest suite for the API and the MCP server (runs on in-memory SQLite) |
| `scripts/mcp_smoke_test.py` | Calls the running MCP server over HTTP like an AI client |
| `Dockerfile` | API image (slim, non-root, with a health check) |
| `docker-compose.yml` | `db`, `api` and `mcp` services |
| `.mcp.json` | Lets Claude Code in this folder discover the MCP server automatically |
| `Makefile` | Shortcuts: `make up`, `make test`, `make lint`, `make smoke` |

## Run it

Requirements: Docker with Compose v2. Python 3.12+ only for tests and the smoke script.

```bash
cp .env.example .env        # optional, defaults work as is
make up                     # or: docker compose up -d --build
make ps                     # wait until api is "healthy"
```

- API docs (Swagger UI): http://localhost:8000/docs
- Health: http://localhost:8000/health
- MCP endpoint: http://localhost:8001/mcp

Try the API:

```bash
curl -X POST localhost:8000/tasks -H 'content-type: application/json' \
     -d '{"title": "Prepare interview demo"}'
curl localhost:8000/tasks
curl -X PATCH localhost:8000/tasks/1/complete
```

Stop with `make down` (add `docker compose down -v` to wipe the database).

## Use it from an AI assistant (MCP)

The MCP server exposes:

| Kind | Name | Does |
| --- | --- | --- |
| tool | `list_tasks(done?)` | List all, open or completed tasks |
| tool | `get_task(task_id)` | Fetch one task |
| tool | `create_task(title, description?)` | Add a task |
| tool | `complete_task(task_id)` | Mark a task done |
| tool | `delete_task(task_id)` | Delete a task |
| tool | `get_health()` | Check API and database health |
| resource | `tasks://open` | Open tasks as JSON |
| prompt | `plan_my_day` | Turn open tasks into a prioritised plan |

**Claude Code:** run `claude` in this folder; it picks up `.mcp.json`. Or add it
anywhere with `claude mcp add --transport http tasks http://localhost:8001/mcp`.
Then ask, for example, *"Add a task to update my CV, then show me what's still open."*

**Claude Desktop or other stdio clients:** run the server locally over stdio and point
it at the API:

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

**MCP Inspector:** `npx @modelcontextprotocol/inspector`, choose *Streamable HTTP* and
connect to `http://localhost:8001/mcp`.

**Scripted check:** `make smoke` lists the tools and calls a few of them.

## Develop and test

```bash
make install   # .venv with app, MCP and dev dependencies
make test      # 11 tests: API + MCP server, no Docker or Postgres needed
make lint      # ruff check + format check
```

The API reads `DATABASE_URL` (defaults to a local SQLite file), so `uvicorn app.main:app
--reload` also works without Docker.

## Design notes

- **The MCP server stays thin.** Each tool is one HTTP call to the API, so business
  rules live in one place and the API stays usable by humans and other services.
- **Errors reach the model.** API 4xx responses are raised as MCP `ToolError`s, so the
  assistant sees *"Task 42 not found"* rather than a generic failure.
- **Tests cover the AI path too.** The MCP tests connect a real MCP client to the server
  in-process, which calls the real FastAPI app, so CI checks the tools end to end.
- **Compose start-up order is health-based:** `api` waits for a healthy Postgres, `mcp`
  waits for a healthy `api`.
- Kept simple on purpose: tables are created on start-up rather than with migrations
  (Alembic would be the next step).
