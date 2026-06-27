"""Wellfound (formerly AngelList Talent) — best-effort scraper.

Wellfound's listings are heavily JavaScript-rendered, so a plain HTTP fetch may
return no usable cards. The parser targets server-rendered job links when
present; failures are isolated by the pipeline.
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

BASE = "https://wellfound.com"
SEARCH_URL = "https://wellfound.com/jobs"


@register
class WellfoundSource(JobSource):
    name = "wellfound"

    def _parse(self, page: str) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        soup = BeautifulSoup(page, "html.parser")
        jobs = []
        for card in soup.select('[data-test="JobSearchResult"]'):
            link = card.select_one('a[data-test="job-link"]')
            company = card.select_one("a.company-link")
            location = card.select_one(".location")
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
