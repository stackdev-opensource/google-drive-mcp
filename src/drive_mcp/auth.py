"""Google Drive MCP — OAuth authentication.

Credential resolution order:
1. Environment variables (DRIVE_CLIENT_ID + DRIVE_CLIENT_SECRET + DRIVE_REFRESH_TOKEN_*)
2. Token file (~/.config/drive-mcp/accounts/<email>/token.json)
3. Browser OAuth flow (auth subcommand only)

Token files use restrictive permissions (600) — never world-readable.
"""

from __future__ import annotations

import json
import logging
import os
import stat
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

logger = logging.getLogger("drive-mcp")

CONFIG_DIR = Path(os.environ.get("DRIVE_MCP_CONFIG_DIR", "~/.config/drive-mcp")).expanduser()


def _validate_email_for_path(email: str) -> None:
    """Prevent path traversal via malicious email strings."""
    if "/" in email or "\\" in email or ".." in email or "\0" in email:
        raise ValueError(f"Invalid email for path operations: {email!r}")


def _token_path(email: str) -> Path:
    """Return the token file path for an account."""
    _validate_email_for_path(email)
    return CONFIG_DIR / "accounts" / email / "token.json"


def _save_token(email: str, creds: Credentials) -> None:
    """Save credentials to a token file with restrictive permissions."""
    path = _token_path(email)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes) if creds.scopes else [],
    }

    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, stat.S_IRUSR | stat.S_IWUSR)
    try:
        os.write(fd, json.dumps(data, indent=2).encode())
    finally:
        os.close(fd)

    logger.info("Token saved for %s at %s (mode 600)", email, path)


def _load_token_from_file(email: str, scopes: list[str]) -> Credentials | None:
    """Load credentials from a token file."""
    path = _token_path(email)
    if not path.exists():
        return None

    try:
        with open(path) as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        logger.warning("Failed to read token for %s: %s", email, e)
        return None

    return Credentials(
        token=data.get("token"),
        refresh_token=data.get("refresh_token"),
        client_id=data.get("client_id"),
        client_secret=data.get("client_secret"),
        token_uri=data.get("token_uri", "https://oauth2.googleapis.com/token"),
        scopes=scopes,
    )


def _env_key(email: str) -> str:
    """Convert email to an env var suffix: user@example.com -> USER_EXAMPLE_COM."""
    return email.replace("@", "_").replace(".", "_").replace("+", "_").upper()


def _load_token_from_env(email: str, scopes: list[str]) -> Credentials | None:
    """Build credentials from environment variables."""
    client_id = os.environ.get("DRIVE_CLIENT_ID")
    client_secret = os.environ.get("DRIVE_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None

    suffix = _env_key(email)
    refresh_token = os.environ.get(f"DRIVE_REFRESH_TOKEN_{suffix}") or os.environ.get(
        "DRIVE_REFRESH_TOKEN"
    )
    if not refresh_token:
        return None

    return Credentials(
        token=None,
        refresh_token=refresh_token,
        client_id=client_id,
        client_secret=client_secret,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=scopes,
    )


def _refresh_if_needed(creds: Credentials, email: str | None = None) -> Credentials:
    """Refresh credentials if expired. Optionally save to file."""
    if creds.valid:
        return creds

    if creds.refresh_token:
        logger.info("Refreshing token%s", f" for {email}" if email else "")
        creds.refresh(Request())
        if email:
            _save_token(email, creds)
        return creds

    raise ValueError("Token is invalid and cannot be refreshed")


def get_credentials(
    email: str,
    client_secrets_path: str | None,
    scopes: list[str],
) -> Credentials:
    """Get valid OAuth credentials for an account.

    Resolution:
    1. Environment variables (DRIVE_REFRESH_TOKEN + client ID/secret)
    2. Token file (~/.config/drive-mcp/accounts/<email>/token.json)
    3. Raises ValueError — user must run `auth` subcommand first
    """
    creds = _load_token_from_env(email, scopes)
    if creds:
        return _refresh_if_needed(creds)

    creds = _load_token_from_file(email, scopes)
    if creds:
        try:
            return _refresh_if_needed(creds, email)
        except ValueError:
            logger.warning("Stored token for %s is invalid, re-authentication needed", email)

    raise ValueError(
        f"No valid credentials for '{email}'. "
        f"Run: python -m drive_mcp auth --account {email}"
        + (f" --client-secrets {client_secrets_path}" if client_secrets_path else "")
    )


def run_oauth_flow(
    email: str,
    client_secrets_path: str | None,
    scopes: list[str],
    *,
    show_credentials: bool = False,
) -> Credentials:
    """Run the interactive OAuth flow for an account."""
    secrets_path = client_secrets_path or os.environ.get("DRIVE_CLIENT_SECRETS")
    if not secrets_path:
        raise ValueError(
            "Client secrets required. Provide --client-secrets or set DRIVE_CLIENT_SECRETS env var."
        )

    print(f"\nAuthenticating {email} for Google Drive MCP...", file=sys.stderr)
    print(f"Scopes: {scopes}", file=sys.stderr)

    flow = InstalledAppFlow.from_client_secrets_file(secrets_path, scopes)
    creds = flow.run_local_server(port=0)

    _save_token(email, creds)
    print(f"Token saved for {email}", file=sys.stderr)

    if show_credentials:
        print(f"\n  DRIVE_CLIENT_ID={creds.client_id}", file=sys.stderr)
        print(f"  DRIVE_CLIENT_SECRET={creds.client_secret}", file=sys.stderr)
        print(f"  DRIVE_REFRESH_TOKEN_{_env_key(email)}={creds.refresh_token}", file=sys.stderr)

    return creds
