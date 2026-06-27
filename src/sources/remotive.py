"""Remotive — remote-only job board with a public JSON API."""

from __future__ import annotations

from datetime import date, timezone, datetime

from ..models import Job
from .base import JobSource, register
from ._helpers import date_only, get_json, strip_html

API_URL = "https://remotive.com/api/remote-jobs"


@register
class RemotiveSource(JobSource):
    name = "remotive"

    def _parse(self, payload: dict) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        jobs = []
        for item in payload.get("jobs", []):
            url = item.get("url")
            if not url:
                continue
            salary = (item.get("salary") or "").strip() or None
            jobs.append(
                Job(
                    source=self.name,
                    title=item.get("title", "").strip(),
                    company=item.get("company_name", "").strip(),
                    location=item.get("candidate_required_location", "").strip(),
                    remote=True,  # Remotive lists remote roles only
                    url=url,
                    posted_date=date_only(item.get("publication_date")),
                    salary=salary,
                    description_snippet=strip_html(item.get("description")),
                    fetched_at=today,
                )
            )
        return jobs

    def fetch(self, config) -> list[Job]:
        by_key: dict[str, Job] = {}
        for term in config.search_terms:
            payload = get_json(
                API_URL, params={"search": term, "limit": config.results_per_term}
            )
            for job in self._parse(payload):
                by_key.setdefault(job.dedup_key, job)
        return list(by_key.values())
