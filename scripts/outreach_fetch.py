#!/usr/bin/env python3
"""Human-only AXIS Outreach reply pull CLI: pull / status / reset-cursor."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from axis_mcp.outreach.fetch import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
