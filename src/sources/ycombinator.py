"""Y Combinator "Work at a Startup" — best-effort scraper.

The live site renders listings with JavaScript and may require a login for full
results, so a plain fetch can come back empty. The parser targets server-side
job cards when available; failures are isolated by the pipeline.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..models import Job
from .base import JobSource, register
from ._helpers import get_text, is_remote

log = logging.getLogger(__name__)

BASE = "https://www.workatastartup.com"
SEARCH_URL = "https://www.workatastartup.com/jobs"


@register
class YCombinatorSource(JobSource):
    name = "ycombinator"

    def _parse(self, page: str) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        soup = BeautifulSoup(page, "html.parser")
        jobs = []
        for card in soup.select("div.job-card"):
            link = card.select_one("a.job-title")
            company = card.select_one(".company-name")
            location = card.select_one(".job-location")
            if not link:
                continue
            href = link.get("href", "").strip()
            title = link.get_text(strip=True)
            if not href or not title:
                continue
            loc_text = location.get_text(strip=True) if location else ""
            jobs.append(
                Job(
                    source=self.name,
                    title=title,
                    company=company.get_text(strip=True) if company else "",
                    location=loc_text,
                    remote=is_remote(loc_text),
                    url=urljoin(BASE, href),
                    posted_date=None,
                    salary=None,
                    description_snippet=None,
                    fetched_at=today,
                )
            )
        return jobs

    def fetch(self, config) -> list[Job]:
        by_key: dict[str, Job] = {}
        for term in config.search_terms:
            page = get_text(SEARCH_URL, params={"q": term})
            for job in self._parse(page):
                by_key.setdefault(job.dedup_key, job)
        return list(by_key.values())
