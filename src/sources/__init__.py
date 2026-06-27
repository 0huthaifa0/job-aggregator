"""Source registry package.

Importing this package imports every source module so each one registers
itself via the ``@register`` decorator in :mod:`src.sources.base`.
"""

from . import (  # noqa: F401  (imported for registration side effects)
    adzuna,
    greenhouse,
    indeed,
    lever,
    linkedin,
    remoteok,
    remotive,
    wellfound,
    ycombinator,
)
