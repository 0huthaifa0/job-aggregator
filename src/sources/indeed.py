"""Indeed — best-effort scraper.

Indeed actively defends against scraping (CAPTCHAs, Cloudflare), so this often
returns nothing in the wild. The parser targets the standard job-card markup;
the pipeline isolates failures.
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

BASE = "https://www.indeed.com"
SEARCH_URL = "https://www.indeed.com/jobs"


@register
class IndeedSource(JobSource):
    name = "indeed"

    def _parse(self, page: str) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        soup = BeautifulSoup(page, "html.parser")
        jobs = []
        for card in soup.select("div.job_seen_beacon"):
            link = card.select_one("h2.jobTitle a")
            company = card.select_one('[data-testid="company-name"]')
            location = card.select_one('[data-testid="text-location"]')
            if not link:
                continue
            title = link.get_text(strip=True)
            href = link.get("href", "").strip()
            if not title or not href:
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
        locations = config.locations or [""]
        by_key: dict[str, Job] = {}
        for term in config.search_terms:
            for loc in locations:
                page = get_text(SEARCH_URL, params={"q": term, "l": loc})
                for job in self._parse(page):
                    by_key.setdefault(job.dedup_key, job)
        return list(by_key.values())
