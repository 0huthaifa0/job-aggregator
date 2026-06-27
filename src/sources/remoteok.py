"""RemoteOK — remote job board with a public JSON feed.

The feed is a JSON array whose first element is a legal/metadata notice rather
than a job, so it is skipped.
"""

from __future__ import annotations

from datetime import datetime, timezone

from ..models import Job
from .base import JobSource, register
from ._helpers import date_only, get_json, salary_range, strip_html

API_URL = "https://remoteok.com/api"


@register
class RemoteOKSource(JobSource):
    name = "remoteok"

    def _parse(self, payload: list) -> list[Job]:
        today = datetime.now(timezone.utc).date().isoformat()
        jobs = []
        for item in payload:
            # The legal-notice element has no "position"/"url".
            url = item.get("url")
            if not url or not item.get("position"):
                continue
            jobs.append(
                Job(
                    source=self.name,
                    title=item.get("position", "").strip(),
                    company=item.get("company", "").strip(),
                    location=(item.get("location") or "").strip(),
                    remote=True,
                    url=url,
                    posted_date=date_only(item.get("date")),
                    salary=salary_range(item.get("salary_min"), item.get("salary_max")),
                    description_snippet=strip_html(item.get("description")),
                    fetched_at=today,
                )
            )
        return jobs

    def fetch(self, config) -> list[Job]:
        # RemoteOK has no search param; we pull the whole feed once.
        return self._parse(get_json(API_URL))
