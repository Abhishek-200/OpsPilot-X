"""Shared pytest fixtures/config for the backend test suite.

Adds both the backend app package and the top-level opspilot compiler
package to sys.path so tests can be run directly from the ``backend/``
directory without a prior ``pip install``.
"""

from __future__ import annotations

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_REPO_ROOT = _BACKEND_DIR.parent

for path in (_BACKEND_DIR, _REPO_ROOT):
    str_path = str(path)
    if str_path not in sys.path:
        sys.path.insert(0, str_path)
