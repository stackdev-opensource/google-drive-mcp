# Google Drive MCP Server — Project Instructions

## Project Overview

Secure MCP server providing Google Drive access to AI assistants. Read-only by default.

## Architecture

- `src/drive_mcp/` — main package
  - `server.py` — MCP server setup and tool dispatch
  - `tools.py` — tool definitions and input schemas
  - `auth.py` — OAuth authentication (env vars, file-based tokens)
  - `drive_client.py` — Google Drive API wrapper
  - `security.py` — content sanitization, audit logging
  - `access_control.py` — tiered tool access and scope resolution
  - `__main__.py` — CLI entry point

## Key Conventions

- Python 3.11+, use modern syntax
- Ruff for linting (`ruff check src/`)
- All tools must be registered in the tiered access system
- File content returned to the AI must be wrapped in XML delimiters (`<file_content>`, `<file_name>`)
- OAuth tokens stored as file-based tokens (`~/.config/drive-mcp/`) with 600 permissions
- Permitted OAuth scopes: `drive.readonly` (default), `drive` (full — only for write tools)

## Security Rules (Non-Negotiable)

- Default to read-only access — never enable write tools without explicit preset
- NEVER write files to disk — return content as text
- Token files MUST use restrictive permissions (600)
- ALL untrusted content must be sanitized before returning to the AI
- ALL tool invocations must be audit-logged

## Testing

- Tests live in `tests/`
- Run with `pytest`

## Git

- Do not commit `accounts.json`, `client_secret*.json`, or any credential files
