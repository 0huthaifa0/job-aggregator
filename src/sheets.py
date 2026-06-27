"""Google Sheets writer: append-only, deduped by job URL.

The pure append/dedup logic lives in ``SheetWriter`` and takes any object with
``get_all_values()`` and ``append_rows()`` — so it is unit-testable without a
network. ``open_worksheet`` handles the real gspread connection.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from .models import SHEET_COLUMNS, Job, _normalize_url

_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


class SheetWriter:
    """Appends new jobs to a worksheet, never touching existing rows."""

    def __init__(self, worksheet):
        self.ws = worksheet

    def _ensure_header(self, values: list[list[str]]) -> None:
        if not values:
            self.ws.append_rows([SHEET_COLUMNS], value_input_option="RAW")

    def _existing_keys(self, values: list[list[str]]) -> set[str]:
        if not values:
            return set()
        header = values[0]
        try:
            url_idx = header.index("URL")
        except ValueError:
            return set()
        keys = set()
        for row in values[1:]:
            if url_idx < len(row) and row[url_idx].strip():
                keys.add(_normalize_url(row[url_idx]))
        return keys

    def append_new(self, jobs: list[Job]) -> int:
        """Append jobs whose URL is not already in the sheet. Returns the
        number of rows appended. Dedupes within the incoming batch too."""
        values = self.ws.get_all_values()
        self._ensure_header(values)

        seen = self._existing_keys(values)
        new_rows = []
        for job in jobs:
            key = job.dedup_key
            if key in seen:
                continue
            seen.add(key)
            new_rows.append(job.to_row())

        if new_rows:
            self.ws.append_rows(new_rows, value_input_option="RAW")
        return len(new_rows)


def _load_credentials():
    """Build google-auth credentials from a service account.

    Looks for the JSON in (in order):
      1. GCP_SA_KEY env var containing the raw JSON (used in GitHub Actions),
      2. GOOGLE_APPLICATION_CREDENTIALS / SERVICE_ACCOUNT_FILE path,
      3. ./service_account.json next to the project.
    """
    from google.oauth2.service_account import Credentials

    raw = os.environ.get("GCP_SA_KEY")
    if raw:
        info = json.loads(raw)
        return Credentials.from_service_account_info(info, scopes=_SCOPES)

    for env in ("GOOGLE_APPLICATION_CREDENTIALS", "SERVICE_ACCOUNT_FILE"):
        path = os.environ.get(env)
        if path and Path(path).exists():
            return Credentials.from_service_account_file(path, scopes=_SCOPES)

    default = Path("service_account.json")
    if default.exists():
        return Credentials.from_service_account_file(str(default), scopes=_SCOPES)

    raise RuntimeError(
        "No service account credentials found. Set GCP_SA_KEY (raw JSON) or "
        "GOOGLE_APPLICATION_CREDENTIALS (path), or place service_account.json "
        "in the project root."
    )


def open_worksheet(spreadsheet_id: str, worksheet_name: str):
    """Connect to Google Sheets and return the target worksheet, creating it
    (with a header row) if it does not exist."""
    import gspread

    client = gspread.authorize(_load_credentials())
    spreadsheet = client.open_by_key(spreadsheet_id)
    try:
        return spreadsheet.worksheet(worksheet_name)
    except gspread.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(
            title=worksheet_name, rows=1000, cols=len(SHEET_COLUMNS)
        )
        ws.append_rows([SHEET_COLUMNS], value_input_option="RAW")
        return ws
