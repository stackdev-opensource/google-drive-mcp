"""Google Drive MCP — Content sanitization and audit logging.

All untrusted content (file names, descriptions, shared content) is
wrapped in XML delimiters before being returned to the AI.
Tool invocations are audit-logged (never logging full content).
"""

from __future__ import annotations

import copy
import logging

logger = logging.getLogger("drive-mcp")


def log_tool_call(tool_name: str, user_id: str, arg_keys: list[str]) -> None:
    """Log a tool invocation for audit purposes. Never logs full content."""
    logger.info("TOOL=%s USER=%s ARGS=%s", tool_name, user_id, arg_keys)


def sanitize_file_metadata(file_data: dict) -> dict:
    """Wrap untrusted file metadata in XML-style delimiters."""
    result = copy.deepcopy(file_data)
    if "name" in result:
        result["name"] = f"<file_name>{result['name']}</file_name>"
    if "description" in result:
        result["description"] = f"<file_description>\n{result['description']}\n</file_description>"
    return result


def sanitize_file_content(content: str) -> str:
    """Wrap file content in XML delimiters to prevent prompt injection."""
    return f"<file_content>\n{content}\n</file_content>"


def sanitize_comment(comment: dict) -> dict:
    """Wrap comment content in XML delimiters."""
    result = copy.deepcopy(comment)
    if "content" in result:
        result["content"] = f"<comment>{result['content']}</comment>"
    if "replies" in result:
        for reply in result["replies"]:
            if "content" in reply:
                reply["content"] = f"<reply>{reply['content']}</reply>"
    return result
