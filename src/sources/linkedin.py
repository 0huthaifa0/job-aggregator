"""LinkedIn — best-effort scraper via the public "jobs-guest" search endpoint.

This endpoint returns server-rendered HTML cards without requiring a login. It
is unofficial and may be rate-limited or changed at any time, so failures are
expected and isolated by the pipeline.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from ..models import Job
from .base import JobSource, register
from ._helpers import date_only, get_text, is_remote

log = logging.getLogger(__name__)

SEARCH_URL = (
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
)


@register
class LinkedInSource(JobSource):
    name = "linkedin"

    def _parse(self, page: str) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        soup = BeautifulSoup(page, "html.parser")
        jobs = []
        for card in soup.select("div.base-card"):
            link = card.select_one("a.base-card__full-link")
            title = card.select_one("h3.base-search-card__title")
            company = card.select_one("h4.base-search-card__subtitle")
            location = card.select_one(".job-search-card__location")
            time_el = card.select_one("time")
            if not link or not title:
                continue
            loc_text = location.get_text(strip=True) if location else ""
            jobs.append(
                Job(
                    source=self.name,
                    title=title.get_text(strip=True),
                    company=company.get_text(strip=True) if company else "",
                    location=loc_text,
                    remote=is_remote(loc_text),
                    url=link.get("href", "").strip(),
                    posted_date=date_only(time_el.get("datetime")) if time_el else None,
                    salary=None,
                    description_snippet=None,
                    fetched_at=today,
                )
            )
        return jobs

    def fetch(self, config) -> list[Job]:
        locations = config.locations or [""]
        by_key: dict[str, Job] = {}
        for term in config.search_terms:
            for loc in locations:
                page = get_text(
                    SEARCH_URL,
                    params={"keywords": term, "location": loc, "start": 0},
                )
                for job in self._parse(page):
                    by_key.setdefault(job.dedup_key, job)
        return list(by_key.values())
