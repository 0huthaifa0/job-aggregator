"""Command-line entry point: python -m src.main [--dry-run] [--source ...]."""

from __future__ import annotations

import argparse
import logging
import sys

from . import sources as _sources  # noqa: F401  (populates the source registry)
from .config import ConfigError, load_config
from .pipeline import run
from .sheets import SheetWriter, open_worksheet
from .sources.base import all_source_names

log = logging.getLogger("job_aggregator")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="job-aggregator",
        description="Collect CS/data-science jobs and append them to a Google Sheet.",
    )
    p.add_argument("--config", default="config.yaml", help="Path to config.yaml.")
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and print results without writing to the sheet.",
    )
    p.add_argument(
        "--source",
        default=None,
        help="Comma-separated subset of sources to run (overrides config toggles).",
    )
    p.add_argument(
        "--list-sources",
        action="store_true",
        help="Print all registered source names and exit.",
    )
    p.add_argument("-v", "--verbose", action="store_true", help="Verbose logging.")
    return p


def parse_sources(value: str | None) -> list[str] | None:
    if not value:
        return None
    return [s.strip() for s in value.split(",") if s.strip()]


def _print_jobs(jobs) -> None:
    for j in jobs:
        remote = "remote" if j.remote else (j.location or "")
        print(f"  [{j.source}] {j.title} — {j.company} ({remote})")
        print(f"      {j.url}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    # Job titles contain non-ASCII characters; avoid console encoding crashes.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    if args.list_sources:
        print("\n".join(sorted(all_source_names())))
        return 0

    try:
        config = load_config(args.config)
    except ConfigError as exc:
        log.error("Config error: %s", exc)
        return 2

    only = parse_sources(args.source)

    writer = None
    if not args.dry_run:
        try:
            worksheet = open_worksheet(config.sheet_id(), config.worksheet)
        except ConfigError as exc:
            log.error("%s", exc)
            return 2
        except Exception as exc:  # auth/connection failure is catastrophic
            log.error("Could not open Google Sheet: %s", exc)
            return 2
        writer = SheetWriter(worksheet)

    result = run(config, writer=writer, only=only)

    if args.dry_run:
        print(f"DRY RUN — {result.unique} unique jobs (nothing written):")
        _print_jobs(result.jobs)
    log.info("Run complete: %s", result.summary())

    return 0


if __name__ == "__main__":
    sys.exit(main())
