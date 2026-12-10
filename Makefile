.PHONY: help install up down logs ps test lint fmt smoke

help:            ## Show available targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

install:         ## Create .venv and install dev dependencies
	python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt

up:              ## Build and start db, api and mcp with Docker Compose
	docker compose up -d --build

down:            ## Stop the stack (add -v manually to drop the database volume)
	docker compose down

logs:            ## Follow logs from all services
	docker compose logs -f

ps:              ## Show service status
	docker compose ps

test:            ## Run the pytest suite (no Docker needed)
	.venv/bin/pytest -q

lint:            ## Lint and check formatting with ruff
	.venv/bin/ruff check . && .venv/bin/ruff format --check .

fmt:             ## Auto-format with ruff
	.venv/bin/ruff format . && .venv/bin/ruff check --fix .

smoke:           ## Call the running MCP server like an AI client would
	.venv/bin/python scripts/mcp_smoke_test.py http://localhost:8001/mcp
