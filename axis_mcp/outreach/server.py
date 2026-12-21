"""AXIS Outreach standalone MCP server (stdio).

Run with ``python -m axis_mcp.outreach.server``.  ``--smoke`` prints the
module info JSON and exits without starting the stdio loop.

14 tools (prefix ``outreach_``): read-only queries + append-only/pending-only
writes.  No send, approve, reject, inbox, network or LLM tool exists here.
"""

from __future__ import annotations

import json
import sys

from mcp.server.mcpserver import MCPServer

from . import __version__
from .tools import (
    TOOL_NAMES,
    outreach_add_suppression,
    outreach_campaign_status,
    outreach_create_campaign,
    outreach_draft_message,
    outreach_import_companies,
    outreach_import_contacts,
    outreach_lead_view,
    outreach_list_companies,
    outreach_list_contacts,
    outreach_list_signals,
    outreach_module_info,
    outreach_pre_send_gate,
    outreach_record_signal,
    outreach_request_approval,
)

INSTRUCTIONS = (
    "AXIS Outreach (shared platform module, MVP-0). Local deterministic outreach "
    "engine for Sales and CMO: import companies/contacts/signals, create campaigns "
    "and immutable drafts, run the deterministic pre-send gate, request a pending "
    "approval (hash-bound), and manage a restrictive suppression list. It never "
    "sends, never approves, never calls the network or an LLM."
)

mcp = MCPServer("outreach", instructions=INSTRUCTIONS)

_TOOLS = (
    outreach_module_info,
    outreach_list_companies,
    outreach_list_contacts,
    outreach_list_signals,
    outreach_campaign_status,
    outreach_pre_send_gate,
    outreach_lead_view,
    outreach_import_companies,
    outreach_import_contacts,
    outreach_record_signal,
    outreach_create_campaign,
    outreach_draft_message,
    outreach_request_approval,
    outreach_add_suppression,
)

for _tool in _TOOLS:
    mcp.tool()(_tool)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--smoke" in args:
        print(json.dumps(outreach_module_info(), ensure_ascii=False, indent=2))
        return 0
    if "--version" in args:
        print(__version__)
        return 0
    if "--tools" in args:
        print(json.dumps(list(TOOL_NAMES)))
        return 0
    mcp.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
