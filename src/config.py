"""Load and validate config.yaml into a typed Config object."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml


class ConfigError(Exception):
    """Raised for any invalid or missing configuration."""


@dataclass
class Config:
    search_terms: list[str]
    locations: list[str]
    results_per_term: int
    sources: dict
    _sheet: dict

    @property
    def worksheet(self) -> str:
        return self._sheet.get("worksheet", "Jobs")

    def is_enabled(self, name: str) -> bool:
        return bool(self.sources.get(name, {}).get("enabled", False))

    def enabled_sources(self) -> list[str]:
        return [name for name in self.sources if self.is_enabled(name)]

    def source_config(self, name: str) -> dict:
        return self.sources.get(name, {})

    def sheet_id(self) -> str:
        env_name = self._sheet.get("id_env", "SHEET_ID")
        value = os.environ.get(env_name)
        if not value:
            raise ConfigError(
                f"Environment variable {env_name!r} (the Google Sheet ID) is not set."
            )
        return value


def load_config(path: str | Path) -> Config:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"Config file not found: {path}")

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"Could not parse {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError("Config root must be a mapping.")

    search_terms = data.get("search_terms")
    if not search_terms or not isinstance(search_terms, list):
        raise ConfigError("config.yaml must define a non-empty 'search_terms' list.")

    sources = data.get("sources")
    if not isinstance(sources, dict):
        raise ConfigError("config.yaml must define a 'sources' mapping.")

    sheet = data.get("sheet")
    if not isinstance(sheet, dict):
        raise ConfigError("config.yaml must define a 'sheet' mapping.")

    return Config(
        search_terms=search_terms,
        locations=data.get("locations", []),
        results_per_term=int(data.get("results_per_term", 50)),
        sources=sources,
        _sheet=sheet,
    )
