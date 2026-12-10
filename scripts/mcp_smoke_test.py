"""Smoke-test the running MCP server over Streamable HTTP, the way an AI client would.

Usage (with `docker compose up` running):
    python scripts/mcp_smoke_test.py [http://localhost:8001/mcp]
"""

import asyncio
import sys

from mcp import Client


async def main(url: str) -> None:
    async with Client(url) as client:
        tools = await client.list_tools()
        print("Tools:", ", ".join(t.name for t in tools.tools))

        result = await client.call_tool("create_task", {"title": "Created via MCP smoke test"})
        print("create_task ->", result.content[0].text)

        result = await client.call_tool("list_tasks", {"done": False})
        print("list_tasks(done=false) ->", result.content[0].text)

        result = await client.call_tool("get_health", {})
        print("get_health ->", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001/mcp"))
