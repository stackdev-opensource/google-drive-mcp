"""Google Drive MCP — Drive API client wrapper.

Thin wrapper around google-api-python-client for Google Drive v3.
All methods return JSON-serializable dicts.
"""

from __future__ import annotations

import io
import logging

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

logger = logging.getLogger("drive-mcp")

# Google Docs export MIME types
EXPORT_MIME_TYPES = {
    "application/vnd.google-apps.document": "text/plain",
    "application/vnd.google-apps.spreadsheet": "text/csv",
    "application/vnd.google-apps.presentation": "text/plain",
    "application/vnd.google-apps.drawing": "image/png",
}

# File fields to include in list/search responses
FILE_FIELDS = (
    "id, name, mimeType, modifiedTime, createdTime, size, parents, "
    "webViewLink, owners, shared, trashed, description"
)


class DriveClient:
    """Thin wrapper around Google Drive API v3."""

    def __init__(self, credentials: Credentials) -> None:
        self._service = build("drive", "v3", credentials=credentials)

    def list_files(
        self,
        query: str | None = None,
        folder_id: str | None = None,
        mime_type: str | None = None,
        max_results: int = 50,
        order_by: str = "modifiedTime desc",
    ) -> list[dict]:
        """List files in Google Drive with optional filtering."""
        q_parts = []
        if query:
            q_parts.append(query)
        if folder_id:
            q_parts.append(f"'{folder_id}' in parents")
        if mime_type:
            q_parts.append(f"mimeType = '{mime_type}'")
        q_parts.append("trashed = false")

        q = " and ".join(q_parts) if q_parts else None

        result = self._service.files().list(
            q=q,
            pageSize=min(max_results, 1000),
            fields=f"files({FILE_FIELDS})",
            orderBy=order_by,
        ).execute()

        return result.get("files", [])

    def get_file_metadata(self, file_id: str) -> dict:
        """Get metadata for a single file."""
        return self._service.files().get(
            fileId=file_id,
            fields=FILE_FIELDS,
        ).execute()

    def search_files(
        self,
        name_contains: str | None = None,
        full_text: str | None = None,
        mime_type: str | None = None,
        max_results: int = 50,
    ) -> list[dict]:
        """Search files by name, content, or MIME type."""
        q_parts = []
        if name_contains:
            q_parts.append(f"name contains '{name_contains}'")
        if full_text:
            q_parts.append(f"fullText contains '{full_text}'")
        if mime_type:
            q_parts.append(f"mimeType = '{mime_type}'")
        q_parts.append("trashed = false")

        q = " and ".join(q_parts)

        result = self._service.files().list(
            q=q,
            pageSize=min(max_results, 1000),
            fields=f"files({FILE_FIELDS})",
            orderBy="modifiedTime desc",
        ).execute()

        return result.get("files", [])

    def get_file_content(self, file_id: str, mime_type: str | None = None) -> str:
        """Download file content as text.

        For Google Docs/Sheets/Slides, exports to plain text.
        For regular files, downloads the raw content.
        """
        # First get metadata to determine MIME type
        metadata = self.get_file_metadata(file_id)
        file_mime = metadata.get("mimeType", "")

        # Google Workspace files need export, not download
        if file_mime in EXPORT_MIME_TYPES:
            export_mime = mime_type or EXPORT_MIME_TYPES[file_mime]
            request = self._service.files().export_media(
                fileId=file_id,
                mimeType=export_mime,
            )
        else:
            request = self._service.files().get_media(fileId=file_id)

        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        content = buffer.getvalue()

        # Try to decode as text
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return content.decode("latin-1")

    def list_folders(self, parent_id: str | None = None, max_results: int = 100) -> list[dict]:
        """List folders in Drive or within a parent folder."""
        q_parts = ["mimeType = 'application/vnd.google-apps.folder'", "trashed = false"]
        if parent_id:
            q_parts.append(f"'{parent_id}' in parents")

        q = " and ".join(q_parts)

        result = self._service.files().list(
            q=q,
            pageSize=min(max_results, 1000),
            fields=f"files({FILE_FIELDS})",
            orderBy="name",
        ).execute()

        return result.get("files", [])

    def get_file_comments(self, file_id: str, max_results: int = 50) -> list[dict]:
        """Get comments on a file (useful for Google Docs)."""
        result = self._service.comments().list(
            fileId=file_id,
            pageSize=min(max_results, 100),
            fields="comments(id,content,author,createdTime,modifiedTime,resolved,replies)",
        ).execute()

        return result.get("comments", [])

    def get_file_revisions(self, file_id: str, max_results: int = 20) -> list[dict]:
        """Get revision history for a file."""
        result = self._service.revisions().list(
            fileId=file_id,
            pageSize=min(max_results, 200),
            fields="revisions(id,modifiedTime,lastModifyingUser,size)",
        ).execute()

        return result.get("revisions", [])
