"""pytest-asyncio config + runtime-data isolation for the busd suite.

The same session fixture exists in ``tests/conftest.py`` (pytest applies each
conftest only to its own subtree, and CI runs both suites in one process).
"""

from __future__ import annotations

import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def _isolate_solocorp_data_dir(tmp_path_factory):
    """Never let the busd suite write into ``~/.local/share/solocorp``."""

    if os.environ.get("SOLOCORP_DATA_DIR", "").strip():
        yield None
        return

    data_dir = tmp_path_factory.mktemp("solocorp-data")
    os.environ["SOLOCORP_DATA_DIR"] = str(data_dir)
    try:
        yield data_dir
    finally:
        os.environ.pop("SOLOCORP_DATA_DIR", None)
