"""CAIO Phase 2 — standalone MCP (advisory model routing/quota/audit)."""

from .override import TOOL_NAMES as OVERRIDE_TOOL_NAMES
from .tools import MCP_VERSION, PHASE, TOOL_NAMES as ADVISORY_TOOL_NAMES

TOOL_NAMES = (*ADVISORY_TOOL_NAMES, *OVERRIDE_TOOL_NAMES)

__all__ = ["MCP_VERSION", "PHASE", "TOOL_NAMES"]
