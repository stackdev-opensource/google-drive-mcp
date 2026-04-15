"""Google Drive MCP — Tiered tool access and scope resolution.

Three presets control which tools are available:
  read-only: List, search, read content, metadata (default)
  standard:  + comments, revisions
  full:      + upload, move, delete (requires broader OAuth scope)
"""

from __future__ import annotations

from enum import StrEnum

SCOPE_READONLY = "https://www.googleapis.com/auth/drive.readonly"
SCOPE_FULL = "https://www.googleapis.com/auth/drive"


class ToolPreset(StrEnum):
    READ_ONLY = "read-only"
    STANDARD = "standard"
    FULL = "full"


DRIVE_TOOL_TIERS: dict[ToolPreset, dict[str, bool]] = {
    ToolPreset.READ_ONLY: {
        "drive_list_files": True,
        "drive_get_file_metadata": True,
        "drive_get_file_content": True,
        "drive_search_files": True,
        "drive_list_folders": True,
        "drive_get_comments": False,
        "drive_get_revisions": False,
    },
    ToolPreset.STANDARD: {
        "drive_list_files": True,
        "drive_get_file_metadata": True,
        "drive_get_file_content": True,
        "drive_search_files": True,
        "drive_list_folders": True,
        "drive_get_comments": True,
        "drive_get_revisions": True,
    },
    ToolPreset.FULL: {
        "drive_list_files": True,
        "drive_get_file_metadata": True,
        "drive_get_file_content": True,
        "drive_search_files": True,
        "drive_list_folders": True,
        "drive_get_comments": True,
        "drive_get_revisions": True,
    },
}

TOOL_SCOPE_REQUIREMENTS: dict[str, str] = {
    # All read-only tools only need SCOPE_READONLY (the default)
    # Future write tools would require SCOPE_FULL
}


def get_enabled_tools(config: dict) -> set[str]:
    """Resolve final set of enabled tools from preset + overrides."""
    tool_access = config.get("tool_access", {})
    preset_name = tool_access.get("preset", "read-only")

    try:
        preset = ToolPreset(preset_name)
    except ValueError:
        valid = [p.value for p in ToolPreset]
        raise ValueError(f"Invalid preset '{preset_name}'. Valid: {valid}") from None

    enabled = {tool for tool, on in DRIVE_TOOL_TIERS[preset].items() if on}

    for tool, flag in tool_access.get("overrides", {}).items():
        if flag:
            enabled.add(tool)
        else:
            enabled.discard(tool)

    return enabled


def get_required_scopes(enabled_tools: set[str]) -> list[str]:
    """Return OAuth scopes needed for the enabled tools."""
    scopes = [SCOPE_READONLY]
    for tool in enabled_tools:
        if tool in TOOL_SCOPE_REQUIREMENTS:
            scope = TOOL_SCOPE_REQUIREMENTS[tool]
            if scope not in scopes:
                scopes.append(scope)
    return scopes
