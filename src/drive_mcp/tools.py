"""Google Drive MCP — Tool definitions.

Each tool is an MCP Tool with a JSON Schema input definition.
All tools require an `account` parameter (email address).
"""

from __future__ import annotations

from mcp.types import Tool

ALL_TOOL_DEFINITIONS: dict[str, Tool] = {
    "drive_list_files": Tool(
        name="drive_list_files",
        description=(
            "List files in Google Drive with optional filtering by folder, query, or MIME type. "
            "Returns file metadata including name, type, modification time, and web link."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "account": {
                    "type": "string",
                    "description": "Email address of the Google account",
                },
                "query": {
                    "type": "string",
                    "description": "Drive API query string (e.g., \"name contains 'meeting'\")",
                },
                "folder_id": {
                    "type": "string",
                    "description": "ID of the folder to list files from",
                },
                "mime_type": {
                    "type": "string",
                    "description": "Filter by MIME type (e.g., 'application/vnd.google-apps.document')",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum files to return (default 50)",
                    "default": 50,
                    "minimum": 1,
                    "maximum": 1000,
                },
            },
            "required": ["account"],
            "additionalProperties": False,
        },
    ),
    "drive_get_file_metadata": Tool(
        name="drive_get_file_metadata",
        description="Get detailed metadata for a single file by its ID.",
        inputSchema={
            "type": "object",
            "properties": {
                "account": {
                    "type": "string",
                    "description": "Email address of the Google account",
                },
                "file_id": {
                    "type": "string",
                    "description": "Google Drive file ID",
                },
            },
            "required": ["account", "file_id"],
            "additionalProperties": False,
        },
    ),
    "drive_get_file_content": Tool(
        name="drive_get_file_content",
        description=(
            "Download and read the content of a file. For Google Docs, Sheets, and Slides, "
            "exports to plain text. For regular files, downloads the raw content. "
            "Best for reading meeting notes, documents, and text files."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "account": {
                    "type": "string",
                    "description": "Email address of the Google account",
                },
                "file_id": {
                    "type": "string",
                    "description": "Google Drive file ID",
                },
            },
            "required": ["account", "file_id"],
            "additionalProperties": False,
        },
    ),
    "drive_search_files": Tool(
        name="drive_search_files",
        description=(
            "Search for files by name, full-text content, or MIME type. "
            "Useful for finding meeting notes, documents, or specific file types."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "account": {
                    "type": "string",
                    "description": "Email address of the Google account",
                },
                "name_contains": {
                    "type": "string",
                    "description": "Search for files whose name contains this string",
                },
                "full_text": {
                    "type": "string",
                    "description": "Full-text search across file contents",
                },
                "mime_type": {
                    "type": "string",
                    "description": "Filter by MIME type",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum results to return (default 50)",
                    "default": 50,
                    "minimum": 1,
                    "maximum": 1000,
                },
            },
            "required": ["account"],
            "additionalProperties": False,
        },
    ),
    "drive_list_folders": Tool(
        name="drive_list_folders",
        description="List folders in Google Drive, optionally within a parent folder.",
        inputSchema={
            "type": "object",
            "properties": {
                "account": {
                    "type": "string",
                    "description": "Email address of the Google account",
                },
                "parent_id": {
                    "type": "string",
                    "description": "ID of the parent folder (omit for root)",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum results to return (default 100)",
                    "default": 100,
                    "minimum": 1,
                    "maximum": 1000,
                },
            },
            "required": ["account"],
            "additionalProperties": False,
        },
    ),
    "drive_get_comments": Tool(
        name="drive_get_comments",
        description="Get comments and replies on a file. Useful for reviewing discussion on documents.",
        inputSchema={
            "type": "object",
            "properties": {
                "account": {
                    "type": "string",
                    "description": "Email address of the Google account",
                },
                "file_id": {
                    "type": "string",
                    "description": "Google Drive file ID",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum comments to return (default 50)",
                    "default": 50,
                    "minimum": 1,
                    "maximum": 100,
                },
            },
            "required": ["account", "file_id"],
            "additionalProperties": False,
        },
    ),
    "drive_get_revisions": Tool(
        name="drive_get_revisions",
        description="Get revision history for a file, showing who modified it and when.",
        inputSchema={
            "type": "object",
            "properties": {
                "account": {
                    "type": "string",
                    "description": "Email address of the Google account",
                },
                "file_id": {
                    "type": "string",
                    "description": "Google Drive file ID",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum revisions to return (default 20)",
                    "default": 20,
                    "minimum": 1,
                    "maximum": 200,
                },
            },
            "required": ["account", "file_id"],
            "additionalProperties": False,
        },
    ),
}
