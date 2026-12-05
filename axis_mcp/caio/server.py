"""CAIO standalone MCP server (stdio).

Run: ``python -m axis_mcp.caio.server``

Advisory only: the tools never switch models, sign, send or publish.
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from .tools import (
    caio_audit_token_usage,
    caio_department_info,
    caio_model_quota,
    caio_provider_health,
    caio_route_optimal_model,
)

mcp = FastMCP(
    "caio",
    instructions=(
        "SoloCorp CAIO (คิว) — advisory AI operations. Reads model routing policy, "
        "quota, token usage and provider state. It never switches models, never "
        "invents a quota/price, and never signs or publishes."
    ),
)

for _tool in (
    caio_department_info,
    caio_route_optimal_model,
    caio_model_quota,
    caio_audit_token_usage,
    caio_provider_health,
):
    mcp.tool()(_tool)


if __name__ == "__main__":
    mcp.run()
