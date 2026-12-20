#!/usr/bin/env python3
"""Human-only AXIS Outreach approval CLI entry point (TTY required).

Run from the repository root:
  python scripts/outreach_approve.py approve <approval_id>
  python scripts/outreach_approve.py reject  <approval_id>
  python scripts/outreach_approve.py revoke  <approval_id>
  python scripts/outreach_approve.py status  <approval_id>
  python scripts/outreach_approve.py verify  <evidence_dir>
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from axis_mcp.outreach.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
