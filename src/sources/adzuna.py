"""Adzuna — job aggregator API. Requires free app_id/app_key credentials,
supplied via the ADZUNA_APP_ID and ADZUNA_APP_KEY environment variables.
If the keys are absent the source logs a warning and yields nothing.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from ..models import Job
from .base import JobSource, register
from ._helpers import date_only, get_json, is_remote, salary_range, strip_html

log = logging.getLogger(__name__)

BASE_URL = "https://api.adzuna.com/v1/api/jobs"


@register
class AdzunaSource(JobSource):
    name = "adzuna"

    def _parse(self, payload: dict) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        jobs = []
        for item in payload.get("results", []):
            url = item.get("redirect_url")
            if not url:
                continue
            location = (item.get("location") or {}).get("display_name", "")
            jobs.append(
                Job(
                    source=self.name,
                    title=item.get("title", "").strip(),
                    company=(item.get("company") or {}).get("display_name", "").strip(),
                    location=location.strip(),
                    remote=is_remote(location),
                    url=url,
                    posted_date=date_only(item.get("created")),
                    salary=salary_range(item.get("salary_min"), item.get("salary_max")),
                    description_snippet=strip_html(item.get("description")),
                    fetched_at=today,
                )
            )
        return jobs

    def fetch(self, config) -> list[Job]:
        app_id = os.environ.get("ADZUNA_APP_ID")
        app_key = os.environ.get("ADZUNA_APP_KEY")
        if not app_id or not app_key:
            log.warning("Adzuna enabled but ADZUNA_APP_ID/ADZUNA_APP_KEY not set; skipping.")
            return []

        country = config.source_config("adzuna").get("country", "us")
        url = f"{BASE_URL}/{country}/search/1"
        by_key: dict[str, Job] = {}
        for term in config.search_terms:
            payload = get_json(
                url,
                params={
                    "app_id": app_id,
                    "app_key": app_key,
                    "what": term,
                    "results_per_page": config.results_per_term,
                    "content-type": "application/json",
                },
            )
            for job in self._parse(payload):
                by_key.setdefault(job.dedup_key, job)
        return list(by_key.values())
