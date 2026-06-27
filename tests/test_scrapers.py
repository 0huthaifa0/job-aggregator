from pathlib import Path

from src.sources.indeed import IndeedSource
from src.sources.linkedin import LinkedInSource
from src.sources.wellfound import WellfoundSource
from src.sources.ycombinator import YCombinatorSource

FIX = Path(__file__).parent / "fixtures"


def html(name):
    return (FIX / name).read_text(encoding="utf-8")


# ----------------------------- LinkedIn -----------------------------

def test_linkedin_parses_cards():
    jobs = LinkedInSource()._parse(html("linkedin.html"))
    assert len(jobs) == 2
    j = jobs[0]
    assert j.source == "linkedin"
    assert j.title == "Data Scientist"
    assert j.company == "Acme Corp"
    assert j.location == "New York, NY"
    assert j.url == "https://www.linkedin.com/jobs/view/3900000001/?trackingId=xyz"
    assert j.posted_date == "2026-06-20"
    assert j.remote is None
    assert jobs[1].remote is True  # "Remote, United States"


# ----------------------------- Indeed -----------------------------

def test_indeed_parses_cards_and_builds_absolute_urls():
    jobs = IndeedSource()._parse(html("indeed.html"))
    assert len(jobs) == 2
    j = jobs[0]
    assert j.source == "indeed"
    assert j.title == "Data Scientist"
    assert j.company == "DataCorp"
    assert j.location == "Austin, TX"
    assert j.url.startswith("https://www.indeed.com/rc/clk?jk=aaa111")
    assert jobs[1].remote is True


# ----------------------------- Wellfound -----------------------------

def test_wellfound_parses_cards():
    jobs = WellfoundSource()._parse(html("wellfound.html"))
    assert len(jobs) == 2
    j = jobs[0]
    assert j.source == "wellfound"
    assert j.title == "Data Scientist"
    assert j.company == "Acme"
    assert j.url == "https://wellfound.com/jobs/100001-data-scientist"
    assert j.remote is True


# ----------------------------- YCombinator -----------------------------

def test_ycombinator_parses_cards():
    jobs = YCombinatorSource()._parse(html("ycombinator.html"))
    assert len(jobs) == 2
    j = jobs[0]
    assert j.source == "ycombinator"
    assert j.title == "Data Scientist"
    assert j.company == "Acme (YC W21)"
    assert j.url == "https://www.workatastartup.com/jobs/77001"
    assert j.remote is True


# ------------------------- shared robustness -------------------------

def test_parsers_return_empty_on_garbage():
    for src in (LinkedInSource(), IndeedSource(), WellfoundSource(), YCombinatorSource()):
        assert src._parse("<html><body>no jobs here</body></html>") == []
