"""Lever — per-company job boards via the public postings API.

Each configured company slug maps to api.lever.co/v0/postings/<slug>?mode=json.
``createdAt`` is an epoch-milliseconds integer.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from ..models import Job
from .base import JobSource, register
from ._helpers import get_json, is_remote, strip_html

log = logging.getLogger(__name__)

POSTINGS_URL = "https://api.lever.co/v0/postings/{slug}"


def _company_label(slug: str) -> str:
    return slug.replace("-", " ").replace("_", " ").title()


def _epoch_ms_to_date(value) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc).date().isoformat()
    except (ValueError, TypeError, OSError):
        return None


@register
class LeverSource(JobSource):
    name = "lever"

    def _parse(self, payload: list, slug: str) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        company = _company_label(slug)
        jobs = []
        for item in payload:
            url = item.get("hostedUrl")
            if not url:
                continue
            categories = item.get("categories") or {}
            location = categories.get("location", "")
            jobs.append(
                Job(
                    source=self.name,
                    title=item.get("text", "").strip(),
                    company=company,
                    location=location.strip(),
                    remote=is_remote(location),
                    url=url,
                    posted_date=_epoch_ms_to_date(item.get("createdAt")),
                    salary=None,
                    description_snippet=strip_html(item.get("descriptionPlain")),
                    fetched_at=today,
                )
            )
        return jobs

    def fetch(self, config) -> list[Job]:
        companies = config.source_config("lever").get("companies", [])
        by_key: dict[str, Job] = {}
        for slug in companies:
            try:
                payload = get_json(POSTINGS_URL.format(slug=slug), params={"mode": "json"})
            except Exception as exc:
                log.warning("Lever board %r failed: %s", slug, exc)
                continue
            for job in self._parse(payload, slug):
                by_key.setdefault(job.dedup_key, job)
        return list(by_key.values())
