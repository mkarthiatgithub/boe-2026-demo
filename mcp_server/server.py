"""MCP server that exposes the Tasks API to AI assistants.

The server is a thin, typed adapter over the REST API: each MCP tool maps to one
HTTP call. That keeps business logic in one place (the API) and lets any MCP
client (Claude Desktop, Claude Code, MCP Inspector, ...) manage tasks in plain
language.

Run over stdio (for a local MCP client):
    python -m mcp_server.server
Run over Streamable HTTP (as in Docker Compose):
    MCP_TRANSPORT=streamable-http python -m mcp_server.server
"""

import os
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

TASKS_API_URL = os.getenv("TASKS_API_URL", "http://localhost:8000")

mcp = MCPServer(
    name="tasks",
    instructions=(
        "Tools for a small task tracker. Use list_tasks to see what exists before "
        "completing or deleting, and refer to tasks by their numeric id."
    ),
    version="0.1.0",
)

# Replaced in tests with a client bound to the FastAPI app in-process.
http_client: httpx.AsyncClient | None = None


def _client() -> httpx.AsyncClient:
    global http_client
    if http_client is None:
        http_client = httpx.AsyncClient(base_url=TASKS_API_URL, timeout=10.0)
    return http_client


async def _request(method: str, path: str, **kwargs: Any) -> Any:
    """Call the Tasks API. Expected failures become ToolError so the model sees the reason."""
    try:
        response = await _client().request(method, path, **kwargs)
    except httpx.HTTPError as exc:
        raise ToolError(f"Tasks API is unreachable at {TASKS_API_URL}: {exc}") from exc
    if 400 <= response.status_code < 500:
        raise ToolError(f"Tasks API rejected the request: {response.json().get('detail')}")
    response.raise_for_status()
    return response.json() if response.content else None


@mcp.tool()
async def list_tasks(done: bool | None = None) -> list[dict]:
    """List tasks. Pass done=true for completed tasks, done=false for open ones, or omit for all."""
    params = {} if done is None else {"done": str(done).lower()}
    return await _request("GET", "/tasks", params=params)


@mcp.tool()
async def get_task(task_id: int) -> dict:
    """Get one task by its id."""
    return await _request("GET", f"/tasks/{task_id}")


@mcp.tool()
async def create_task(title: str, description: str = "") -> dict:
    """Create a new task with a short title and an optional longer description."""
    return await _request("POST", "/tasks", json={"title": title, "description": description})


@mcp.tool()
async def complete_task(task_id: int) -> dict:
    """Mark a task as done."""
    return await _request("PATCH", f"/tasks/{task_id}/complete")


@mcp.tool()
async def delete_task(task_id: int) -> str:
    """Delete a task permanently."""
    await _request("DELETE", f"/tasks/{task_id}")
    return f"Deleted task {task_id}"


@mcp.tool()
async def get_health() -> dict:
    """Check that the Tasks API and its database are up."""
    return await _request("GET", "/health")


@mcp.resource("tasks://open", mime_type="application/json")
async def open_tasks() -> list[dict]:
    """All tasks that are not done yet."""
    return await _request("GET", "/tasks", params={"done": "false"})


@mcp.prompt()
def plan_my_day() -> str:
    """Ask the assistant to turn open tasks into a short plan."""
    return (
        "Call list_tasks with done=false, then group the open tasks into a short, "
        "prioritised plan for today. Ask before completing or deleting anything."
    )


def main() -> None:
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    if transport == "streamable-http":
        mcp.run(
            "streamable-http",
            host=os.getenv("MCP_HOST", "0.0.0.0"),
            port=int(os.getenv("MCP_PORT", "8001")),
        )
    else:
        mcp.run("stdio")


if __name__ == "__main__":
    main()
