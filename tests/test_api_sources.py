import json
import re
from pathlib import Path

import responses

from src.config import Config
from src.sources.adzuna import AdzunaSource
from src.sources.greenhouse import GreenhouseSource
from src.sources.lever import LeverSource
from src.sources.remoteok import RemoteOKSource

FIX = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIX / name).read_text())


def make_config(**over):
    base = dict(
        search_terms=["data scientist"],
        locations=["remote"],
        results_per_term=50,
        sources={},
        _sheet={"id_env": "SHEET_ID", "worksheet": "Jobs"},
    )
    base.update(over)
    return Config(**base)


# ----------------------------- RemoteOK -----------------------------

def test_remoteok_skips_legal_element_and_maps_fields():
    jobs = RemoteOKSource()._parse(load("remoteok.json"))
    assert len(jobs) == 2
    j = jobs[0]
    assert j.source == "remoteok"
    assert j.title == "Data Scientist"
    assert j.company == "RemoteData"
    assert j.remote is True
    assert j.url.endswith("98001-data-scientist-remotedata")
    assert j.posted_date == "2026-06-21"
    assert j.salary == "$100,000 - $140,000"
    assert "<" not in j.description_snippet


def test_remoteok_zero_salary_is_none():
    jobs = RemoteOKSource()._parse(load("remoteok.json"))
    assert jobs[1].salary is None


# ----------------------------- Adzuna -----------------------------

def test_adzuna_parse_maps_fields_and_detects_remote():
    jobs = AdzunaSource()._parse(load("adzuna.json"))
    assert len(jobs) == 2
    assert jobs[0].company == "Insight Co"
    assert jobs[0].location == "New York, NY"
    assert jobs[0].posted_date == "2026-06-18"
    assert jobs[0].salary == "$120,000 - $150,000"
    assert jobs[0].remote is None
    assert jobs[1].remote is True  # "Remote" in location


def test_adzuna_fetch_skips_when_no_keys(monkeypatch):
    monkeypatch.delenv("ADZUNA_APP_ID", raising=False)
    monkeypatch.delenv("ADZUNA_APP_KEY", raising=False)
    cfg = make_config(sources={"adzuna": {"enabled": True, "country": "us"}})
    assert AdzunaSource().fetch(cfg) == []


@responses.activate
def test_adzuna_fetch_uses_keys_and_dedupes(monkeypatch):
    monkeypatch.setenv("ADZUNA_APP_ID", "id")
    monkeypatch.setenv("ADZUNA_APP_KEY", "key")
    responses.add(
        responses.GET,
        re.compile(r"https://api\.adzuna\.com/v1/api/jobs/us/search/1.*"),
        json=load("adzuna.json"),
        status=200,
    )
    cfg = make_config(
        search_terms=["data scientist", "ml engineer"],
        sources={"adzuna": {"enabled": True, "country": "us"}},
    )
    jobs = AdzunaSource().fetch(cfg)
    assert len(responses.calls) == 2
    assert len(jobs) == 2  # deduped across the two terms


# ----------------------------- Greenhouse -----------------------------

def test_greenhouse_parse_unescapes_content_and_sets_company():
    jobs = GreenhouseSource()._parse(load("greenhouse.json"), "stripe")
    assert len(jobs) == 2
    assert jobs[0].company == "Stripe"
    assert jobs[0].title == "Machine Learning Engineer"
    assert jobs[0].remote is None
    assert jobs[1].remote is True  # "Remote - US"
    assert "&lt;" not in jobs[0].description_snippet
    assert "<p>" not in jobs[0].description_snippet


@responses.activate
def test_greenhouse_fetch_iterates_companies():
    responses.add(
        responses.GET,
        "https://boards-api.greenhouse.io/v1/boards/stripe/jobs",
        json=load("greenhouse.json"),
        status=200,
    )
    cfg = make_config(
        sources={"greenhouse": {"enabled": True, "companies": ["stripe"]}}
    )
    jobs = GreenhouseSource().fetch(cfg)
    assert len(jobs) == 2
    assert all(j.company == "Stripe" for j in jobs)


# ----------------------------- Lever -----------------------------

def test_lever_parse_maps_fields():
    jobs = LeverSource()._parse(load("lever.json"), "netflix")
    assert len(jobs) == 2
    assert jobs[0].company == "Netflix"
    assert jobs[0].title == "Senior Data Scientist"
    assert jobs[0].remote is True
    assert jobs[1].remote is None
    assert re.match(r"\d{4}-\d{2}-\d{2}", jobs[0].posted_date)


@responses.activate
def test_lever_fetch_iterates_companies():
    responses.add(
        responses.GET,
        "https://api.lever.co/v0/postings/netflix",
        json=load("lever.json"),
        status=200,
    )
    cfg = make_config(sources={"lever": {"enabled": True, "companies": ["netflix"]}})
    jobs = LeverSource().fetch(cfg)
    assert len(jobs) == 2
    assert all(j.company == "Netflix" for j in jobs)
