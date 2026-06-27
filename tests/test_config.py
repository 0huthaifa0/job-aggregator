import textwrap

import pytest

from src.config import Config, ConfigError, load_config


def write(tmp_path, body):
    p = tmp_path / "config.yaml"
    p.write_text(textwrap.dedent(body), encoding="utf-8")
    return p


VALID = """
    search_terms: ["data scientist", "software engineer"]
    locations: ["remote"]
    results_per_term: 25
    sources:
      remotive: { enabled: true }
      adzuna: { enabled: false, country: "us" }
      greenhouse: { enabled: true, companies: ["stripe"] }
    sheet:
      id_env: "SHEET_ID"
      worksheet: "Jobs"
"""


def test_load_parses_core_fields(tmp_path):
    cfg = load_config(write(tmp_path, VALID))
    assert cfg.search_terms == ["data scientist", "software engineer"]
    assert cfg.locations == ["remote"]
    assert cfg.results_per_term == 25
    assert cfg.worksheet == "Jobs"


def test_enabled_sources_excludes_disabled(tmp_path):
    cfg = load_config(write(tmp_path, VALID))
    assert cfg.is_enabled("remotive") is True
    assert cfg.is_enabled("adzuna") is False
    assert sorted(cfg.enabled_sources()) == ["greenhouse", "remotive"]


def test_source_config_returns_per_source_dict(tmp_path):
    cfg = load_config(write(tmp_path, VALID))
    assert cfg.source_config("greenhouse")["companies"] == ["stripe"]
    assert cfg.source_config("adzuna")["country"] == "us"


def test_sheet_id_resolved_from_env(tmp_path, monkeypatch):
    monkeypatch.setenv("SHEET_ID", "abc123")
    cfg = load_config(write(tmp_path, VALID))
    assert cfg.sheet_id() == "abc123"


def test_sheet_id_missing_env_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("SHEET_ID", raising=False)
    cfg = load_config(write(tmp_path, VALID))
    with pytest.raises(ConfigError):
        cfg.sheet_id()


def test_missing_file_raises(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "nope.yaml")


def test_missing_search_terms_raises(tmp_path):
    p = write(tmp_path, """
        locations: ["remote"]
        sources: { remotive: { enabled: true } }
        sheet: { id_env: "SHEET_ID", worksheet: "Jobs" }
    """)
    with pytest.raises(ConfigError):
        load_config(p)
