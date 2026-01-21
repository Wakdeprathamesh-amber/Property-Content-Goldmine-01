"""
Lightweight shim for the deprecated stdlib `distutils` package.

Python 3.12+ removed `distutils` from the standard library, but some third-party
packages (including certain versions of `undetected_chromedriver`) still import:

    from distutils.version import LooseVersion

To keep those packages working under newer Python versions, we provide a minimal
implementation of the parts they actually use.

This module is **not** a full replacement for distutils and should only be used
as a compatibility layer.
"""

