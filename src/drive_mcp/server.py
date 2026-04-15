"""Google Drive MCP — MCP server setup and tool dispatch.

Registers tools with the MCP server framework and routes
tool calls to the appropriate handler functions.
"""

from __future__ import annotations

import asyncio
import json
import logging

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from drive_mcp.access_control import get_enabled_tools, get_required_scopes
from drive_mcp.auth import get_credentials
from drive_mcp.drive_client import DriveClient
from drive_mcp.security import (
    log_tool_call,
    sanitize_comment,
    sanitize_file_content,
    sanitize_file_metadata,
)
from drive_mcp.tools import ALL_TOOL_DEFINITIONS

logger = logging.getLogger("drive-mcp")

app = Server("drive-mcp-secure")

# Populated by __main__.py before main() is called
config: dict = {}
client_secrets_path: str = ""

# Lazily initialized Drive clients (one per account)
_clients: dict[str, DriveClient] = {}


def _get_client(account: str) -> DriveClient:
    """Get or create a DriveClient for the given account."""
    if account not in _clients:
        enabled = get_enabled_tools(config)
        scopes = get_required_scopes(enabled)
        creds = get_credentials(account, client_secrets_path, scopes)
        _clients[account] = DriveClient(creds)
        logger.info("Drive client initialized for %s", account)
    return _clients[account]


# ── Tool listing ──

@app.list_tools()
async def list_tools() -> list[Tool]:
    enabled = get_enabled_tools(config)
    return [tool for name, tool in ALL_TOOL_DEFINITIONS.items() if name in enabled]


# ── Tool handlers ──

async def handle_list_files(arguments: dict) -> list[TextContent]:
    client = _get_client(arguments["account"])
    files = client.list_files(
        query=arguments.get("query"),
        folder_id=arguments.get("folder_id"),
        mime_type=arguments.get("mime_type"),
        max_results=arguments.get("max_results", 50),
    )
    sanitized = [sanitize_file_metadata(f) for f in files]
    return [TextContent(type="text", text=json.dumps(sanitized, indent=2))]


async def handle_get_file_metadata(arguments: dict) -> list[TextContent]:
    client = _get_client(arguments["account"])
    metadata = client.get_file_metadata(arguments["file_id"])
    sanitized = sanitize_file_metadata(metadata)
    return [TextContent(type="text", text=json.dumps(sanitized, indent=2))]


async def handle_get_file_content(arguments: dict) -> list[TextContent]:
    client = _get_client(arguments["account"])
    content = client.get_file_content(arguments["file_id"])
    sanitized = sanitize_file_content(content)
    return [TextContent(type="text", text=sanitized)]


async def handle_search_files(arguments: dict) -> list[TextContent]:
    client = _get_client(arguments["account"])
    files = client.search_files(
        name_contains=arguments.get("name_contains"),
        full_text=arguments.get("full_text"),
        mime_type=arguments.get("mime_type"),
        max_results=arguments.get("max_results", 50),
    )
    sanitized = [sanitize_file_metadata(f) for f in files]
    return [TextContent(type="text", text=json.dumps(sanitized, indent=2))]


async def handle_list_folders(arguments: dict) -> list[TextContent]:
    client = _get_client(arguments["account"])
    folders = client.list_folders(
        parent_id=arguments.get("parent_id"),
        max_results=arguments.get("max_results", 100),
    )
    sanitized = [sanitize_file_metadata(f) for f in folders]
    return [TextContent(type="text", text=json.dumps(sanitized, indent=2))]


async def handle_get_comments(arguments: dict) -> list[TextContent]:
    client = _get_client(arguments["account"])
    comments = client.get_file_comments(
        arguments["file_id"],
        max_results=arguments.get("max_results", 50),
    )
    sanitized = [sanitize_comment(c) for c in comments]
    return [TextContent(type="text", text=json.dumps(sanitized, indent=2))]


async def handle_get_revisions(arguments: dict) -> list[TextContent]:
    client = _get_client(arguments["account"])
    revisions = client.get_file_revisions(
        arguments["file_id"],
        max_results=arguments.get("max_results", 20),
    )
    return [TextContent(type="text", text=json.dumps(revisions, indent=2))]


TOOL_HANDLERS = {
    "drive_list_files": handle_list_files,
    "drive_get_file_metadata": handle_get_file_metadata,
    "drive_get_file_content": handle_get_file_content,
    "drive_search_files": handle_search_files,
    "drive_list_folders": handle_list_folders,
    "drive_get_comments": handle_get_comments,
    "drive_get_revisions": handle_get_revisions,
}


# ── Tool dispatch ──

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    enabled = get_enabled_tools(config)
    if name not in enabled:
        raise ValueError(
            f"Tool '{name}' is not enabled in the current preset. "
            f"Enabled tools: {sorted(enabled)}"
        )

    log_tool_call(name, arguments.get("account", "unknown"), list(arguments.keys()))

    handler = TOOL_HANDLERS.get(name)
    if not handler:
        raise ValueError(f"No handler for tool '{name}'")

    return await handler(arguments)


# ── Entry point ──

async def main() -> None:
    """Run the MCP server over stdio."""
    enabled = get_enabled_tools(config)
    logger.info(
        "Starting drive-mcp with preset='%s', enabled tools: %s",
        config.get("tool_access", {}).get("preset", "read-only"),
        sorted(enabled),
    )

    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())
