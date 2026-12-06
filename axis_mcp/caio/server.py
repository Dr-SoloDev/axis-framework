"""CAIO standalone MCP server (stdio).

Run: ``python -m axis_mcp.caio.server``

Read-only by default. ``caio_apply_route`` switches workers/loop-runner to a
guarded, logged, reversible routing-policy fallback; it never touches the app
provider config and never signs, sends or publishes. ``caio_publish_health``
writes an AI-health snapshot to the Central Bus facts store for COO.
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from .override import caio_apply_route, caio_revert_route, caio_route_status
from .tools import (
    caio_audit_token_usage,
    caio_department_info,
    caio_model_quota,
    caio_provider_health,
    caio_publish_health,
    caio_route_optimal_model,
)

mcp = MCPServer(
    "caio",
    instructions=(
        "SoloCorp CAIO (คิว) — AI operations. Reads model routing policy, quota, "
        "token usage and provider state. It can apply a short-lived, guarded model "
        "override for workers/loop_runner only; it never touches the app provider "
        "config, never invents a quota/price, and never signs or publishes."
    ),
)

for _tool in (
    caio_department_info,
    caio_route_optimal_model,
    caio_model_quota,
    caio_audit_token_usage,
    caio_provider_health,
    caio_apply_route,
    caio_revert_route,
    caio_route_status,
    caio_publish_health,
):
    mcp.tool()(_tool)


if __name__ == "__main__":
    mcp.run()
