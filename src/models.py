"""Normalized job record shared by every source."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Column order for the Google Sheet. Status and Notes are user-owned and the
# script always writes them blank so manual edits survive every run.
SHEET_COLUMNS = [
    "Date Added",
    "Source",
    "Title",
    "Company",
    "Location",
    "Remote",
    "Salary",
    "Posted",
    "URL",
    "Status",
    "Notes",
]

# Query params that are tracking noise, not identity. Stripped for dedup.
_TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "source",
    "src",
    "fbclid",
    "gclid",
    "trk",
    "trackingId",
}


def _normalize_url(url: str) -> str:
    """Canonicalize a URL for dedup: lowercase host, drop tracking params,
    strip trailing slash. Meaningful params (e.g. ?id=) are preserved."""
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/")
    kept = [(k, v) for k, v in parse_qsl(parts.query) if k not in _TRACKING_PARAMS]
    kept.sort()
    query = urlencode(kept)
    return urlunsplit((scheme, netloc, path, query, ""))


@dataclass
class Job:
    source: str
    title: str
    company: str
    location: str
    remote: bool | None
    url: str
    posted_date: str | None
    salary: str | None
    description_snippet: str | None
    fetched_at: str

    @property
    def dedup_key(self) -> str:
        return _normalize_url(self.url)

    def _remote_label(self) -> str:
        if self.remote is None:
            return ""
        return "Yes" if self.remote else "No"

    def to_row(self) -> list[str]:
        return [
            self.fetched_at,            # Date Added
            self.source,                # Source
            self.title,                 # Title
            self.company,               # Company
            self.location,              # Location
            self._remote_label(),       # Remote
            self.salary or "",          # Salary
            self.posted_date or "",     # Posted
            self.url,                   # URL
            "",                         # Status (user-owned)
            "",                         # Notes (user-owned)
        ]
