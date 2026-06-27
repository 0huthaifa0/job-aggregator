from src.config import Config
from src.models import Job
from src.pipeline import run


def job(url, source="x"):
    return Job(
        source=source, title="T", company="C", location="Remote", remote=True,
        url=url, posted_date=None, salary=None, description_snippet=None,
        fetched_at="2026-06-26",
    )


def make_config(enabled):
    return Config(
        search_terms=["data scientist"],
        locations=["remote"],
        results_per_term=50,
        sources={name: {"enabled": True} for name in enabled},
        _sheet={"id_env": "SHEET_ID", "worksheet": "Jobs"},
    )


class FakeSource:
    def __init__(self, jobs=None, error=None):
        self._jobs = jobs or []
        self._error = error

    def fetch(self, config):
        if self._error:
            raise self._error
        return self._jobs


class RecordingWriter:
    def __init__(self):
        self.received = None

    def append_new(self, jobs):
        self.received = list(jobs)
        return len(jobs)


def factory(mapping):
    return lambda name: mapping[name]


def test_aggregates_and_dedupes_across_sources():
    cfg = make_config(["a", "b"])
    sources = {
        "a": FakeSource([job("https://e.com/1"), job("https://e.com/2")]),
        "b": FakeSource([job("https://e.com/2"), job("https://e.com/3")]),
    }
    writer = RecordingWriter()
    result = run(cfg, writer=writer, source_factory=factory(sources))

    assert result.fetched == 4
    assert result.unique == 3
    assert result.appended == 3
    assert {j.url for j in writer.received} == {
        "https://e.com/1", "https://e.com/2", "https://e.com/3"
    }


def test_failing_source_is_isolated():
    cfg = make_config(["good", "bad"])
    sources = {
        "good": FakeSource([job("https://e.com/1")]),
        "bad": FakeSource(error=RuntimeError("boom")),
    }
    writer = RecordingWriter()
    result = run(cfg, writer=writer, source_factory=factory(sources))

    assert result.unique == 1
    assert result.appended == 1
    assert "bad" in result.failures
    assert "boom" in result.failures["bad"]


def test_dry_run_does_not_write():
    cfg = make_config(["a"])
    sources = {"a": FakeSource([job("https://e.com/1")])}
    result = run(cfg, writer=None, source_factory=factory(sources))

    assert result.appended == 0
    assert result.unique == 1
    assert len(result.jobs) == 1


def test_only_restricts_sources():
    cfg = make_config(["a", "b"])
    sources = {
        "a": FakeSource([job("https://e.com/1")]),
        "b": FakeSource([job("https://e.com/2")]),
    }
    writer = RecordingWriter()
    result = run(cfg, writer=writer, only=["a"], source_factory=factory(sources))

    assert result.unique == 1
    assert writer.received[0].url == "https://e.com/1"
