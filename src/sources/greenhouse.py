"""Greenhouse — per-company job boards via the public boards API.

Each configured company token maps to boards-api.greenhouse.io/v1/boards/<token>.
Job ``content`` is HTML-escaped, so it is unescaped before snippet extraction.
"""

from __future__ import annotations

import html
import logging
from datetime import datetime, timezone

from ..models import Job
from .base import JobSource, register
from ._helpers import date_only, get_json, is_remote, strip_html

log = logging.getLogger(__name__)

BOARD_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"


def _company_label(token: str) -> str:
    return token.replace("-", " ").replace("_", " ").title()


@register
class GreenhouseSource(JobSource):
    name = "greenhouse"

    def _parse(self, payload: dict, token: str) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        company = _company_label(token)
        jobs = []
        for item in payload.get("jobs", []):
            url = item.get("absolute_url")
            if not url:
                continue
            location = (item.get("location") or {}).get("name", "")
            content = html.unescape(item.get("content") or "")
            jobs.append(
                Job(
                    source=self.name,
                    title=item.get("title", "").strip(),
                    company=company,
                    location=location.strip(),
                    remote=is_remote(location),
                    url=url,
                    posted_date=date_only(item.get("updated_at")),
                    salary=None,
                    description_snippet=strip_html(content),
                    fetched_at=today,
                )
            )
        return jobs

    def fetch(self, config) -> list[Job]:
        companies = config.source_config("greenhouse").get("companies", [])
        by_key: dict[str, Job] = {}
        for token in companies:
            try:
                payload = get_json(
                    BOARD_URL.format(token=token), params={"content": "true"}
                )
            except Exception as exc:  # one bad board shouldn't sink the rest
                log.warning("Greenhouse board %r failed: %s", token, exc)
                continue
            for job in self._parse(payload, token):
                by_key.setdefault(job.dedup_key, job)
        return list(by_key.values())
