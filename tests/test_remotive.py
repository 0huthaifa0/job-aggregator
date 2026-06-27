import json
from pathlib import Path

import responses

from src.config import Config
from src.sources.remotive import RemotiveSource

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "remotive.json").read_text())


def make_config(**over):
    base = dict(
        search_terms=["data scientist"],
        locations=["remote"],
        results_per_term=50,
        sources={"remotive": {"enabled": True}},
        _sheet={"id_env": "SHEET_ID", "worksheet": "Jobs"},
    )
    base.update(over)
    return Config(**base)


def test_parse_maps_fields():
    jobs = RemotiveSource()._parse(FIXTURE)
    assert len(jobs) == 2

    j = jobs[0]
    assert j.source == "remotive"
    assert j.title == "Senior Data Scientist"
    assert j.company == "DataCorp"
    assert j.location == "USA"
    assert j.remote is True  # Remotive is remote-only
    assert j.url == "https://remotive.com/remote-jobs/data/data-scientist-1001"
    assert j.salary == "$130,000 - $160,000"
    assert j.posted_date == "2026-06-20"
    assert "data scientist" in j.description_snippet.lower()
    # HTML stripped from the snippet.
    assert "<" not in j.description_snippet


def test_blank_salary_becomes_none():
    jobs = RemotiveSource()._parse(FIXTURE)
    assert jobs[1].salary is None


@responses.activate
def test_fetch_queries_each_term_and_dedupes():
    responses.add(
        responses.GET,
        "https://remotive.com/api/remote-jobs",
        json=FIXTURE,
        status=200,
    )
    # Two search terms -> two HTTP calls returning the same 2 jobs -> deduped to 2.
    cfg = make_config(search_terms=["data scientist", "ml engineer"])
    jobs = RemotiveSource().fetch(cfg)
    assert len(responses.calls) == 2
    assert len(jobs) == 2
