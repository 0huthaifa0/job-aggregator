import pytest

from src.sources import base


def test_register_and_lookup(monkeypatch):
    registry = {}
    monkeypatch.setattr(base, "_REGISTRY", registry)

    @base.register
    class Dummy(base.JobSource):
        name = "dummy"

        def fetch(self, config):
            return []

    assert base.get_source("dummy") is Dummy
    assert "dummy" in base.all_source_names()


def test_get_unknown_source_raises():
    with pytest.raises(KeyError):
        base.get_source("does-not-exist-xyz")


def test_register_requires_name(monkeypatch):
    monkeypatch.setattr(base, "_REGISTRY", {})

    with pytest.raises(ValueError):

        @base.register
        class NoName(base.JobSource):
            def fetch(self, config):
                return []
