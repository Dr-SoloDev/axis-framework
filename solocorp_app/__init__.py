"""SoloCorp App — local-first web shell (PRD Phase 1 shell + Phase 2 task path).

Single process: FastAPI serves the server-rendered UI, the app API and owns the
MCP module connections. Design baseline is
``docs/plans/SOLOCORP-APP-LOCAL-RUNTIME-DESIGN-v0.1.md`` (D1 single process,
D5 explicit provider config, §7 loopback + Jinja defaults).

The shell covers Phase 1 (home/chat/modules/provider settings) and the app-level
tracked task path (Phase 2). The real Content module end-to-end run and
independent app-shell certification are still pending. Current facts:
``docs/STATUS.md``.
"""

from __future__ import annotations

APP_VERSION = "0.1.1"

__all__ = ["APP_VERSION"]
