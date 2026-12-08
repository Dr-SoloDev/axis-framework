"""CTO MCP Server entry point (Phase 1: Architect + Engineering + QA).

Run with: python3 -m axis_mcp.cto.server

Every tool is wrapped by ``recorded(...)`` so the call lands in
``cto.db:tool_calls``. That table used to be empty by construction — see
``axis_mcp/cto/shared/recorder.py`` for the reasoning.
"""

from __future__ import annotations

import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from mcp.server.mcpserver import MCPServer

ROOT = Path(__file__).resolve().parent.parent.parent

sys.path.insert(0, str(ROOT))

from axis_mcp.cto.modules.architect_module import (  # noqa: E402
    ArchitectModule,
)
from axis_mcp.cto.modules.engineering_module import (  # noqa: E402
    EngineeringModule,
)
from axis_mcp.cto.modules.qa_module import QAModule  # noqa: E402
from axis_mcp.cto.shared.cache import cache  # noqa: E402
from axis_mcp.cto.shared.db import db_manager  # noqa: E402
from axis_mcp.cto.shared.lock import lock_manager  # noqa: E402
from axis_mcp.cto.shared.recorder import recorded  # noqa: E402
from axis_mcp.cto.tools.unified_tools import (  # noqa: E402
    unified_health_check,
    unified_list_tools,
    unified_pipeline_status as _pipeline_status_impl,
)

_architect: ArchitectModule | None = None
_engineering: EngineeringModule | None = None
_qa: QAModule | None = None


async def _startup() -> None:
    global _architect, _engineering, _qa
    await db_manager.init()
    await cache.start()
    await lock_manager.init()
    _architect = ArchitectModule()
    _engineering = EngineeringModule()
    _qa = QAModule()
    await _architect.startup()
    await _engineering.startup()
    await _qa.startup()


@asynccontextmanager
async def lifespan(server: MCPServer) -> AsyncIterator[None]:
    await _startup()
    yield
    # Graceful shutdown: stop cache cleanup task and close SQLite connection.
    # LockManager is stateless (locks only) — no close needed.
    # Modules have no shutdown hook (startup only in BaseModule).
    await cache.stop()
    await db_manager.close()


mcp = MCPServer(
    "cto",
    instructions="""\
CTO MCP Server — SoloCorp OS (Phase 1: Architect + Engineering + QA).
CTO is C-Level, reports to CEO directly. Combines Architect, Engineering
(backend/frontend), and QA into one process per Two-Tier Architecture
(Control Layer = agents, Data Layer = this server).

Tool namespaces (unchanged from unified-technical):
- architect_* -> routing, pipeline definition (persisted), bus topology
- engineering_* -> codegen sandbox (real files under central_bus/cto/builds,
  never executed) + artifact registration
- qa_* -> real pytest execution on allowlisted suites + evidence on disk
- unified_* -> health (measured), pipeline status, tool discovery

Every call is recorded in cto.db:tool_calls.
""",
    lifespan=lifespan,
)


@mcp.tool()
@recorded("unified", "unified_technical_health")
async def unified_technical_health() -> dict:
    """Health check — DB probe, cache state, modules, usage counters."""
    return await unified_health_check(_architect, _engineering, _qa)


@mcp.tool()
@recorded("architect", "architect_route")
async def architect_route(topic: str, trace_id: str | None = None) -> dict:
    """Route technical topic to Architect specialist."""
    return await _architect.route(topic, trace_id)


@mcp.tool()
@recorded("architect", "architect_pipeline_define")
async def architect_pipeline_define(
    pipeline_id: str, phase_sequence: list[str]
) -> dict:
    """Define and persist a pipeline phase sequence."""
    return await _architect.pipeline_define(pipeline_id, phase_sequence)


@mcp.tool()
@recorded("architect", "architect_pipeline_get")
async def architect_pipeline_get(pipeline_id: str) -> dict:
    """Read back a persisted pipeline definition."""
    return await _architect.pipeline_get(pipeline_id)


@mcp.tool()
@recorded("engineering", "engineering_build_backend")
async def engineering_build_backend(
    spec: str, project_id: str, trace_id: str | None = None
) -> dict:
    """Request a backend build — returns not_implemented with the real route."""
    return await _engineering.build_backend(spec, project_id, trace_id)


@mcp.tool()
@recorded("engineering", "engineering_build_frontend")
async def engineering_build_frontend(
    spec: str, project_id: str, trace_id: str | None = None
) -> dict:
    """Request a frontend build — returns not_implemented with the real route."""
    return await _engineering.build_frontend(spec, project_id, trace_id)


@mcp.tool()
@recorded("engineering", "engineering_code_review")
async def engineering_code_review(build_artifact_ref: str, pr_description: str) -> dict:
    """Record a review request (no reviewer runs inside this server)."""
    return await _engineering.code_review(build_artifact_ref, pr_description)


@mcp.tool()
@recorded("engineering", "engineering_register_artifact")
async def engineering_register_artifact(
    project_id: str, artifact_path: str, trace_id: str | None = None
) -> dict:
    """Index a real file as a build artifact (must exist, hashed)."""
    return await _engineering.register_artifact(project_id, artifact_path, trace_id)


@mcp.tool()
@recorded("qa", "qa_run_test")
async def qa_run_test(
    suite_id: str, project_id: str, trace_id: str | None = None
) -> dict:
    """Run an allowlisted pytest suite — real exit code + evidence on disk."""
    return await _qa.run_test(suite_id, project_id, trace_id)


@mcp.tool()
@recorded("qa", "qa_record_evidence")
async def qa_record_evidence(
    task_id: str,
    suite_id: str,
    status: str,
    note: str = "",
    trace_id: str | None = None,
) -> dict:
    """Record caller-supplied QA evidence — stores a file + hashed row."""
    return await _qa.record_evidence(task_id, suite_id, status, note, trace_id)


@mcp.tool()
@recorded("unified", "unified_pipeline_status")
async def unified_pipeline_status(project_id: str) -> dict:
    """Get combined pipeline status from persisted definitions and real rows."""
    return await _pipeline_status_impl(project_id)


@mcp.tool()
@recorded("unified", "unified_list_tools")
async def unified_list_tools_tool(namespace: str | None = None) -> dict:
    """List tools by namespace."""
    return await unified_list_tools(namespace)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
