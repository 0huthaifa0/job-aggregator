"""Source interface and registry.

Every source subclasses :class:`JobSource`, sets a unique ``name``, implements
``fetch(config) -> list[Job]``, and registers itself with ``@register``. The
pipeline discovers sources by name from the registry.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Job

_REGISTRY: dict[str, type["JobSource"]] = {}


class JobSource(ABC):
    #: Unique source key, matching the keys under ``sources`` in config.yaml.
    name: str = ""

    @abstractmethod
    def fetch(self, config) -> list[Job]:
        """Return normalized jobs for this source. Should raise on hard
        failure; the pipeline isolates exceptions per source."""
        raise NotImplementedError


def register(cls: type[JobSource]) -> type[JobSource]:
    """Class decorator that adds a source to the registry."""
    if not getattr(cls, "name", ""):
        raise ValueError(f"{cls.__name__} must set a non-empty 'name'.")
    _REGISTRY[cls.name] = cls
    return cls


def get_source(name: str) -> type[JobSource]:
    return _REGISTRY[name]


def all_source_names() -> list[str]:
    return list(_REGISTRY)
