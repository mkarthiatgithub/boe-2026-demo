"""Exercise the MCP server end to end, in-process, against the real FastAPI app."""

import json

import httpx
import pytest
from mcp import Client

from app.main import app
from mcp_server import server

pytestmark = pytest.mark.anyio


@pytest.fixture
async def mcp_client(client):  # `client` fixture sets up the test database
    server.http_client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )
    async with Client(server.mcp) as c:
        yield c
    await server.http_client.aclose()
    server.http_client = None


def _payload(result):
    if result.structured_content is not None:
        data = result.structured_content
        return data.get("result", data)
    return json.loads(result.content[0].text)


async def test_lists_expected_tools(mcp_client):
    tools = {t.name for t in (await mcp_client.list_tools()).tools}
    assert tools == {
        "list_tasks",
        "get_task",
        "create_task",
        "complete_task",
        "delete_task",
        "get_health",
    }


async def test_task_lifecycle_through_mcp(mcp_client):
    created = _payload(await mcp_client.call_tool("create_task", {"title": "Demo MCP"}))
    assert created["title"] == "Demo MCP"

    open_tasks = _payload(await mcp_client.call_tool("list_tasks", {"done": False}))
    assert [t["id"] for t in open_tasks] == [created["id"]]

    done = _payload(await mcp_client.call_tool("complete_task", {"task_id": created["id"]}))
    assert done["done"] is True

    await mcp_client.call_tool("delete_task", {"task_id": created["id"]})
    assert _payload(await mcp_client.call_tool("list_tasks", {})) == []


async def test_missing_task_is_reported_as_tool_error(mcp_client):
    result = await mcp_client.call_tool("get_task", {"task_id": 42})
    assert result.is_error
    assert "not found" in result.content[0].text.lower()


async def test_health_tool(mcp_client):
    assert _payload(await mcp_client.call_tool("get_health", {}))["status"] == "ok"
