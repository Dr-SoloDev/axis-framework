"""cto-mcp MCP server (stdio).

9 tools over 1 process:
  handoff_validate · handoff_confirm · handoff_get
  evidence_record · artifact_register
  test_run · gate_check
  cto_playbook · cto_health

Every tool call appends one ``tool_call`` row to ``<storage>/ledger.jsonl``
(via ``call_recorded``). Domain events are appended by the tools themselves.
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from .config import ConfigError
from .context import load_ctx
from .recorder import call_recorded
from .tools import evidence as evidence_tools
from .tools import gate as gate_tools
from .tools import handoff as handoff_tools
from .tools import playbook as playbook_tools
from .tools import testrunner as testrunner_tools

INSTRUCTIONS = """\
cto-mcp — a small, fail-closed CTO workflow server.

Workflow: handoff_validate -> handoff_confirm -> evidence_record / test_run ->
gate_check.  A gate verdict is PASS only when the configured rules pass;
BLOCKED is terminal until new evidence exists — there is no override tool.

No network, no LLM, no telemetry. Caller-supplied paths must stay inside the
project root; test_run accepts only a suite id from the config allowlist.
"""

mcp = MCPServer("cto-workflow-mcp", instructions=INSTRUCTIONS)


def _ctx_or_error():
    try:
        return load_ctx(), None
    except ConfigError as exc:
        return None, {"ok": False, "error": "config_error", "message": str(exc)}


def _call(tool: str, fn, *args, **kwargs) -> dict:
    ctx, err = _ctx_or_error()
    if err is not None:
        return err
    return call_recorded(ctx, tool, fn, *args, **kwargs)


@mcp.tool()
def handoff_validate(handoff: dict) -> dict:
    """Validate a handoff payload (required fields, acceptance criteria, deadline)."""
    return _call("handoff_validate", handoff_tools.validate, handoff)


@mcp.tool()
def handoff_confirm(handoff_id: str, status: str, by: str, note: str = "") -> dict:
    """Confirm a validated handoff: acknowledged | need_clarify | rejected."""
    return _call("handoff_confirm", handoff_tools.confirm, handoff_id, status, by, note)


@mcp.tool()
def handoff_get(task_id: str) -> dict:
    """Return the ledger timeline for a handoff / task id."""
    return _call("handoff_get", handoff_tools.get, task_id)


@mcp.tool()
def evidence_record(
    task_id: str,
    status: str,
    suite_id: str = "",
    note: str = "",
    artifact_paths: list[str] | None = None,
) -> dict:
    """Record caller-supplied evidence (passed | failed | skipped | error)."""
    return _call(
        "evidence_record",
        evidence_tools.record,
        task_id,
        status,
        suite_id,
        note,
        artifact_paths,
    )


@mcp.tool()
def artifact_register(path: str, project_id: str = "") -> dict:
    """Hash and index a real file inside the project root."""
    return _call(
        "artifact_register", evidence_tools.register_artifact, path, project_id
    )


@mcp.tool()
def test_run(suite_id: str, project_id: str = "", task_id: str = "") -> dict:
    """Run an allowlisted pytest suite: real exit code + evidence."""
    return _call("test_run", testrunner_tools.run, suite_id, project_id, task_id)


@mcp.tool()
def gate_check(task_id: str) -> dict:
    """Evaluate gate rules from the ledger + evidence hashes -> PASS | BLOCKED."""
    return _call("gate_check", gate_tools.check, task_id)


@mcp.tool()
def cto_playbook(kind: str = "cto_soul") -> dict:
    """Return a playbook text: cto_soul | routing_matrix | checklist_review | checklist_release | team/<slug>."""
    return _call("cto_playbook", playbook_tools.playbook, kind)


@mcp.tool()
def cto_health() -> dict:
    """Measured health: config, storage writable, ledger chain, suites."""
    return _call("cto_health", playbook_tools.health)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
