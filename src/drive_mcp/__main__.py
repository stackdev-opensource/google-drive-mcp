"""Google Drive MCP — CLI entry point.

Usage:
  python -m drive_mcp auth --account user@example.com --client-secrets path/to/secrets.json
  python -m drive_mcp serve --account user@example.com --preset read-only
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    """Add arguments shared between auth and serve subcommands."""
    parser.add_argument(
        "--account", action="append", dest="accounts",
        help="Google account email (can be specified multiple times)",
    )
    parser.add_argument(
        "--accounts-file",
        help="Path to JSON config file with accounts and tool_access settings",
    )
    parser.add_argument(
        "--client-secrets",
        help="Path to Google OAuth client secrets JSON (or set DRIVE_CLIENT_SECRETS)",
    )
    parser.add_argument(
        "--log-level", default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Log level (default: INFO)",
    )


def _resolve_config(args: argparse.Namespace) -> dict:
    """Resolve configuration from CLI args and optional config file."""
    config: dict = {"accounts": [], "tool_access": {"overrides": {}}}

    if args.accounts_file:
        with open(args.accounts_file) as f:
            file_config = json.load(f)
        config["accounts"] = file_config.get("accounts", [])
        config["tool_access"] = file_config.get("tool_access", {"overrides": {}})

    if args.accounts:
        existing = {a["email"] for a in config["accounts"]}
        for email in args.accounts:
            if email not in existing:
                config["accounts"].append({"email": email})

    if not config["accounts"]:
        print("Error: provide at least one account via --account or --accounts-file", file=sys.stderr)
        sys.exit(1)

    # Apply preset from CLI if provided
    if hasattr(args, "preset") and args.preset:
        config["tool_access"]["preset"] = args.preset

    # Apply tool overrides from CLI
    if hasattr(args, "enable_tools") and args.enable_tools:
        for tool in args.enable_tools:
            config["tool_access"]["overrides"][tool] = True
    if hasattr(args, "disable_tools") and args.disable_tools:
        for tool in args.disable_tools:
            config["tool_access"]["overrides"][tool] = False

    return config


def cmd_auth(args: argparse.Namespace) -> None:
    """Run OAuth flow for the specified accounts."""
    config = _resolve_config(args)

    from drive_mcp.access_control import get_enabled_tools, get_required_scopes
    from drive_mcp.auth import run_oauth_flow

    enabled = get_enabled_tools(config)
    scopes = get_required_scopes(enabled)

    for account in config["accounts"]:
        run_oauth_flow(
            account["email"],
            args.client_secrets,
            scopes,
            show_credentials=args.show_credentials,
        )


def cmd_serve(args: argparse.Namespace) -> None:
    """Start the MCP server."""
    config = _resolve_config(args)

    import drive_mcp.server as server_module

    server_module.config = config
    server_module.client_secrets_path = args.client_secrets or ""

    asyncio.run(server_module.main())


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="drive-mcp",
        description="Google Drive MCP server — secure Drive access for AI assistants",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # auth subcommand
    parser_auth = subparsers.add_parser("auth", help="Authenticate a Google account")
    _add_common_args(parser_auth)
    parser_auth.add_argument(
        "--preset", choices=["read-only", "standard", "full"], default="read-only",
        help="Tool preset determines which OAuth scopes are requested",
    )
    parser_auth.add_argument(
        "--enable-tool", action="append", dest="enable_tools",
        help="Enable a specific tool (overrides preset)",
    )
    parser_auth.add_argument(
        "--disable-tool", action="append", dest="disable_tools",
        help="Disable a specific tool (overrides preset)",
    )
    parser_auth.add_argument(
        "--show-credentials", action="store_true",
        help="Print client ID, secret, and refresh token after auth",
    )
    parser_auth.set_defaults(func=cmd_auth)

    # serve subcommand
    parser_serve = subparsers.add_parser("serve", help="Start the MCP server")
    _add_common_args(parser_serve)
    parser_serve.add_argument(
        "--preset", choices=["read-only", "standard", "full"], default="read-only",
        help="Tool preset (default: read-only)",
    )
    parser_serve.add_argument(
        "--enable-tool", action="append", dest="enable_tools",
        help="Enable a specific tool (overrides preset)",
    )
    parser_serve.add_argument(
        "--disable-tool", action="append", dest="disable_tools",
        help="Disable a specific tool (overrides preset)",
    )
    parser_serve.set_defaults(func=cmd_serve)

    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    args.func(args)


if __name__ == "__main__":
    main()
