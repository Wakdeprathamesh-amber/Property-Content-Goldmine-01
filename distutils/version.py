"""
Minimal `distutils.version` compatibility layer for Python 3.12+.

Some third-party libraries still import:

    from distutils.version import LooseVersion

Python 3.12+ removed the stdlib `distutils` package, so we provide a tiny
drop-in `LooseVersion` implementation that supports the comparison operations
those libraries rely on.

This is intentionally small and only aims to be good enough for packages like
`undetected_chromedriver` that use it for simple version comparisons.
"""

from __future__ import annotations

import re
from functools import total_ordering
from typing import Any, List


_split_re = re.compile(r"[._-]")


def _normalize(v: str) -> List[Any]:
    """Split version string into comparable parts."""
    parts: List[Any] = []
    for token in _split_re.split(v):
        if not token:
            continue
        if token.isdigit():
            parts.append(int(token))
        else:
            parts.append(token.lower())
    return parts


@total_ordering
class LooseVersion:
    """
    Very small reimplementation of `distutils.version.LooseVersion`.

    It parses the version string into a list of integer / string components and
    implements rich comparisons based on that list.
    """

    def __init__(self, v: str):
        self.v = str(v)
        self._cmp = _normalize(self.v)
        # Some libraries expect `.version` or `.vstring` attributes on LooseVersion
        # instances; expose the original string there for compatibility.
        self.version = self.v
        self.vstring = self.v  # Some versions of undetected_chromedriver use .vstring

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return f"LooseVersion('{self.v}')"

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.v

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, LooseVersion):
            other = LooseVersion(str(other))
        return self._cmp == other._cmp

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, LooseVersion):
            other = LooseVersion(str(other))
        return self._cmp < other._cmp

