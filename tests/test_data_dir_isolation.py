"""Guard against test residue in the operator's real data directory (F09).

The session fixture in ``tests/conftest.py`` points ``SOLOCORP_DATA_DIR`` at a
throwaway directory. This test fails if that interlock disappears: a future
edit that removes the fixture would otherwise silently write drafts into
``~/.local/share/solocorp`` again.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from axis_mcp import paths

REAL_DATA_ROOT = Path.home() / ".local" / "share" / "solocorp"


def test_session_data_dir_is_isolated(_isolate_solocorp_data_dir) -> None:
    if _isolate_solocorp_data_dir is None:
        pytest.skip("operator supplied SOLOCORP_DATA_DIR explicitly")

    configured = Path(os.environ["SOLOCORP_DATA_DIR"])
    assert configured == _isolate_solocorp_data_dir
    assert configured != REAL_DATA_ROOT
    assert paths.data_root() == configured
    assert paths.central_bus_dir() == configured / "central_bus"
