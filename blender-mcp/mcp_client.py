"""Minimal MCP stdio client for testing the official Blender Lab MCP server.
Usage: /opt/blmcp/venv/bin/python mcp_client.py list
       /opt/blmcp/venv/bin/python mcp_client.py call <tool> '<json args>'"""
import asyncio, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = StdioServerParameters(command="/opt/blmcp/venv/bin/blender-mcp", args=[],
    env={**os.environ, "BLENDER_MCP_HOST": "127.0.0.1", "BLENDER_MCP_PORT": "9876"})

async def main():
    async with stdio_client(SERVER) as (r, w):
        async with ClientSession(r, w) as s:
            info = await s.initialize()
            if sys.argv[1] == "list":
                print("server:", info.serverInfo.name, info.serverInfo.version, "protocol", info.protocolVersion)
                for t in (await s.list_tools()).tools:
                    print("-", t.name, json.dumps(t.inputSchema.get("properties", {}))[:160])
            else:
                res = await s.call_tool(sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {})
                for c in res.content:
                    print(c.text if getattr(c, "type", "") == "text" else f"[{c.type} content]")
                if res.isError: sys.exit(2)
asyncio.run(main())
