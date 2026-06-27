"""Shared helpers for sources: HTTP fetching and text cleanup."""

from __future__ import annotations

import re

import requests
from bs4 import BeautifulSoup

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
DEFAULT_TIMEOUT = 20


def get_json(url: str, params: dict | None = None, timeout: int = DEFAULT_TIMEOUT):
    resp = requests.get(
        url, params=params, headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()


def get_text(url: str, params: dict | None = None, timeout: int = DEFAULT_TIMEOUT) -> str:
    resp = requests.get(
        url, params=params, headers={"User-Agent": USER_AGENT}, timeout=timeout
    )
    resp.raise_for_status()
    return resp.text


def strip_html(text: str | None, limit: int = 300) -> str | None:
    """Turn an HTML or plain-text blob into a short clean snippet."""
    if not text:
        return None
    plain = BeautifulSoup(text, "html.parser").get_text(separator=" ")
    plain = re.sub(r"\s+", " ", plain).strip()
    if not plain:
        return None
    return plain[:limit].rstrip()


def date_only(value: str | None) -> str | None:
    """Return the YYYY-MM-DD portion of an ISO-ish timestamp, else None."""
    if not value:
        return None
    m = re.match(r"(\d{4}-\d{2}-\d{2})", value)
    return m.group(1) if m else None


def salary_range(minimum, maximum) -> str | None:
    """Render a numeric min/max pair as '$120,000 - $150,000'. Returns None
    when both are missing/zero."""
    lo = int(minimum) if minimum else 0
    hi = int(maximum) if maximum else 0
    if not lo and not hi:
        return None
    if lo and hi:
        return f"${lo:,} - ${hi:,}"
    one = lo or hi
    return f"${one:,}"


def is_remote(text: str | None) -> bool | None:
    """True if the location text clearly indicates remote, else None (unknown)."""
    if text and "remote" in text.lower():
        return True
    return None
