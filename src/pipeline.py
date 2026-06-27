"""Orchestrate sources → dedupe → append to the sheet.

Each source runs in isolation: an exception in one is recorded and skipped so a
single flaky scraper can never abort the whole run.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from .models import Job
from .sources.base import get_source

log = logging.getLogger(__name__)


@dataclass
class RunResult:
    fetched: int = 0                       # total jobs returned by all sources
    unique: int = 0                        # after cross-source dedup
    appended: int = 0                      # rows actually written
    failures: dict[str, str] = field(default_factory=dict)  # source -> error
    jobs: list[Job] = field(default_factory=list)           # unique jobs

    def summary(self) -> str:
        line = (
            f"fetched={self.fetched} unique={self.unique} appended={self.appended}"
        )
        if self.failures:
            line += " failures=" + ",".join(self.failures)
        return line


def _default_factory(name: str):
    return get_source(name)()


def run(config, writer=None, only=None, source_factory=None) -> RunResult:
    """Run the enabled sources and append new jobs to the sheet.

    ``writer`` is an object with ``append_new(jobs) -> int``; when None the run
    is a dry run (nothing is written). ``only`` restricts to a subset of source
    names. ``source_factory`` maps a name to a source instance (defaults to the
    registry) — injectable for tests.
    """
    factory = source_factory or _default_factory
    names = only if only is not None else config.enabled_sources()

    result = RunResult()
    by_key: dict[str, Job] = {}

    for name in names:
        try:
            jobs = factory(name).fetch(config)
        except Exception as exc:  # isolate per-source failures
            log.warning("Source %r failed: %s", name, exc)
            result.failures[name] = f"{type(exc).__name__}: {exc}"
            continue

        result.fetched += len(jobs)
        for job in jobs:
            by_key.setdefault(job.dedup_key, job)

    result.jobs = list(by_key.values())
    result.unique = len(result.jobs)

    if writer is not None and result.jobs:
        result.appended = writer.append_new(result.jobs)

    return result
