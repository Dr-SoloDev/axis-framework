#!/usr/bin/env python3
"""Human-only AXIS Outreach deterministic triage CLI.

Commands: run / classify / suppress / propose-activity / list.
No LLM, no auto-reply, no write to sales/.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from axis_mcp.outreach.triage import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
