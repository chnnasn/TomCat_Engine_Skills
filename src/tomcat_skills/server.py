"""TomCat MCP stdio adapter. All scene semantics live in the Editor."""
import argparse
import asyncio
import json

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

from .client import Client
from . import __version__


INSTRUCTIONS = (
    "TomCat Engine Native Automation Framework. "
    "Start with editor_get_status or engine_get_info. "
    "In dynamic discovery mode (--tool-mode core), call capability_list or tool_search(module=...) "
    "and execute any discovered tool via operation_execute or batch_execute. "
    "Use component_configure with stable component names (e.g. TomCat.Rigidbody3D) and add_if_missing=true. "
    "Group large scene edits in batch_execute or transaction_begin/transaction_commit for single-undo atomicity. "
    "Stop Play before authoring edits, verify visuals with viewport_capture, and validate changes with scene_validate / project_validate."
)


def create_server(client):
    server = Server("tomcat-editor", version=__version__, instructions=INSTRUCTIONS)

    @server.list_tools()
    async def list_tools():
        return [types.Tool(**definition) for definition in await asyncio.to_thread(client.available_tools)]

    @server.call_tool()
    async def call_tool(name, arguments):
        result = await asyncio.to_thread(client.call, name, arguments)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False))],
            structuredContent=result,
            isError=not result.get("ok", False),
        )

    return server


async def serve(config=None, tool_mode=None):
    server = create_server(Client(config=config, tool_mode=tool_mode))
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", help="Connection JSON file (default: ~/.tomcat/automation.json)")
    parser.add_argument(
        "--tool-mode",
        choices=("all", "core", "compat"),
        default=None,
        help="Tool exposure mode: 'core' (dynamic discovery), 'compat' (legacy 85 tools), or 'all' (default, or TOMCAT_MCP_TOOL_MODE).",
    )
    args = parser.parse_args()
    try:
        asyncio.run(serve(config=args.config, tool_mode=args.tool_mode))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
