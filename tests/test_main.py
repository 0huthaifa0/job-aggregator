import textwrap

import pytest

from src import main as cli
from src.pipeline import RunResult

CONFIG_BODY = """
    search_terms: ["data scientist"]
    locations: ["remote"]
    sources:
      remotive: { enabled: true }
      adzuna: { enabled: false }
    sheet: { id_env: "SHEET_ID", worksheet: "Jobs" }
"""


@pytest.fixture
def config_file(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text(textwrap.dedent(CONFIG_BODY), encoding="utf-8")
    return p


def test_parser_defaults():
    args = cli.build_parser().parse_args([])
    assert args.config == "config.yaml"
    assert args.dry_run is False
    assert args.source is None


def test_source_flag_splits_comma_list():
    args = cli.build_parser().parse_args(["--source", "remotive,adzuna"])
    assert cli.parse_sources(args.source) == ["remotive", "adzuna"]


def test_dry_run_does_not_open_sheet(config_file, monkeypatch):
    captured = {}

    def fake_run(config, writer=None, only=None, source_factory=None):
        captured["writer"] = writer
        captured["only"] = only
        return RunResult(fetched=1, unique=1, jobs=[])

    monkeypatch.setattr(cli, "run", fake_run)

    def boom(*a, **k):
        raise AssertionError("open_worksheet must not be called in dry-run")

    monkeypatch.setattr(cli, "open_worksheet", boom)

    rc = cli.main(["--config", str(config_file), "--dry-run"])
    assert rc == 0
    assert captured["writer"] is None


def test_real_run_opens_sheet_and_writes(config_file, monkeypatch):
    monkeypatch.setenv("SHEET_ID", "sheet-xyz")
    captured = {}

    monkeypatch.setattr(cli, "open_worksheet", lambda sid, ws: ("WS", sid, ws))

    def fake_run(config, writer=None, only=None, source_factory=None):
        captured["writer"] = writer
        return RunResult(fetched=2, unique=2, appended=2, jobs=[])

    monkeypatch.setattr(cli, "run", fake_run)

    rc = cli.main(["--config", str(config_file)])
    assert rc == 0
    # A SheetWriter wrapping the opened worksheet was passed to the pipeline.
    assert captured["writer"] is not None
    assert captured["writer"].ws == ("WS", "sheet-xyz", "Jobs")
