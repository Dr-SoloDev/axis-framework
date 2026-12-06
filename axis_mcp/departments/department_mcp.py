"""Generic department MCP server — runtime surface for profile-only departments.

Why this exists
---------------
On 2026-11-30, 16 of 21 departments had a ``SOUL.md`` and agent config but no
MCP process at all, so their state could only be inspected by reading files.
A department that only exists as a file cannot answer a question at runtime,
cannot own a bus channel, and cannot be health-checked.

This server gives every department the same three things, backed by real data:

* **Identity** — head, scope and roster parsed from ``profiles/`` (never
  invented; a missing profile is reported as missing).
* **Status** — the department's module registration, runtime observation, and
  its own Central Bus channel (Data Layer).
* **Bus I/O** — list / fetch / submit inside ``central_bus/<dept>/`` only.

Scope rules
-----------
* Read-only toward ``profiles/`` — this server never edits identity files.
* Writes are confined to the department's own bus directory, with the same
  path-traversal guards the other department servers use.
* It does **not** pretend to do department work. A department with a dedicated
  module (content, product, legal, qa, engineering, cto) is reported as
  ``dedicated_mcp: <module>`` so callers use the real tools instead.

Standalone use (PRD §6.1)::

    python -m axis_mcp.departments.department_mcp  # serves every department
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from .. import bus_store
from ..runtime_freshness import freshness
from . import profile_data

ROOT = Path(__file__).resolve().parent.parent.parent

mcp = MCPServer(
    "departments",
    instructions=(
        "SoloCorp org directory (read-only bridge, expires 2027-01-31). "
        "This server is NOT a department and not a department runtime: 1 MCP = "
        "1 department (ADR-041). It reports identity, roster, module state and "
        "the bus channel for planned/functional profiles, and it classifies each "
        "profile as operational, function, planned or support."
    ),
)


def _ok(**payload: Any) -> str:
    return bus_store.as_json({"status": "ok", **payload})


def _error(code: str, message: str, **extra: Any) -> str:
    return bus_store.as_json(
        {"status": "error", "error": code, "message": message, **extra}
    )


def _resolve(dept: str) -> dict[str, Any] | None:
    return profile_data.by_id(dept) if isinstance(dept, str) else None


@mcp.tool()
def department_list() -> str:
    """The org model: operational departments, planned ones, and support layers.

    This is the bridge's corrected view — it no longer calls 21 profile
    directories "departments" (ADR-041).
    """

    return bus_store.as_json(profile_data.org_view())


@mcp.tool()
def department_info(dept: str) -> str:
    """Identity and roster for one department (head, scope, agents)."""

    entry = _resolve(dept)
    if entry is None:
        return _error(
            "unknown_department",
            f"'{dept}' is not a department directory under profiles/",
            valid=[d["id"] for d in profile_data.list_departments()],
        )
    agents = profile_data.agents_for(entry["id"])
    return _ok(
        department=entry["id"],
        name=entry["name"],
        head=entry["head"],
        scope=entry["scope"],
        profile_status=entry["status"],
        profile=entry["profile"],
        has_index_row=entry["has_index_row"],
        specialist_count=len(agents),
        specialists=agents,
        dedicated_mcp=profile_data.module_for(entry["id"]),
        classification=profile_data.classification_for(entry["id"]),
        control_rule="client ส่งงานผ่านหัวหน้า; specialist เป็น implementation ภายในแผนก",
        runtime=freshness(),
    )


@mcp.tool()
def department_status(dept: str) -> str:
    """Runtime status: module registration, last observation, bus channel."""

    entry = _resolve(dept)
    if entry is None:
        return _error(
            "unknown_department",
            f"'{dept}' is not a department directory under profiles/",
            valid=[d["id"] for d in profile_data.list_departments()],
        )
    module = profile_data.module_for(entry["id"])
    state = profile_data.registry_state(entry["id"])
    bus = profile_data.bus_summary(entry["id"])
    agents = profile_data.agents_for(entry["id"])

    if module is None:
        runtime_state = "generic"
        detail = "served by axis_mcp.departments.department_mcp (no dedicated module)"
    elif state is None:
        runtime_state = "registered_not_checked"
        detail = "module declared but no heartbeat recorded yet"
    else:
        runtime_state = str(state.get("status", "unknown"))
        detail = state.get("last_error") or ""

    return _ok(
        department=entry["id"],
        name=entry["name"],
        head=entry["head"],
        runtime_state=runtime_state,
        runtime_detail=detail,
        module=module,
        module_state=state,
        specialist_count=len(agents),
        bus=bus,
        runtime=freshness(),
    )


@mcp.tool()
def department_bus_list(dept: str) -> str:
    """List artifacts this department owns on the Central Bus."""

    if _resolve(dept) is None:
        return _error("unknown_department", f"'{dept}' is not a known department")
    try:
        listing = bus_store.list_department_bus(dept)
    except bus_store.BusStoreError as exc:
        return _error("invalid_request", str(exc))
    return _ok(department=dept, **{k: v for k, v in listing.items() if k != "status"})


@mcp.tool()
def department_bus_fetch(dept: str, filename: str) -> str:
    """Read one artifact from this department's bus channel."""

    if _resolve(dept) is None:
        return _error("unknown_department", f"'{dept}' is not a known department")
    try:
        payload = bus_store.fetch_from_bus(dept, filename)
    except FileNotFoundError:
        return _error("artifact_not_found", f"{dept}/{filename} does not exist")
    except bus_store.BusStoreError as exc:
        return _error("invalid_request", str(exc))
    return _ok(department=dept, **{k: v for k, v in payload.items() if k != "status"})


@mcp.tool()
def department_bus_submit(
    dept: str, task_id: str, content: str, file_type: str = "md"
) -> str:
    """Write an artifact to this department's own bus channel (Data Layer)."""

    if _resolve(dept) is None:
        return _error("unknown_department", f"'{dept}' is not a known department")
    try:
        manifest = bus_store.submit_to_bus(dept, task_id, content, file_type)
    except bus_store.BusStoreError as exc:
        return _error("invalid_request", str(exc))
    return _ok(department=dept, **{k: v for k, v in manifest.items() if k != "status"})


if __name__ == "__main__":
    mcp.run()
