#!/usr/bin/env python3
"""Human-only AXIS Outreach send CLI (Phase 2, TTY required).

Commands: plan/send/status/resolve/bounce/kill/gates. No --yes, no batch,
no daemon, no env bypass. MCP tools never send.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from axis_mcp.outreach.send import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
