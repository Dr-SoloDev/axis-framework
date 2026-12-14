"""Every local AXIS MCP server pins `"protocol": "2026-07-28"`.

Root cause (2026-12-15, stellar-comet worktree): the AXIS MCP servers run on
`mcp==2.3.0`, which only serves the modern 2026-07-28 protocol era. OpenCode
v2.5.1 defaults local servers to `protocol: "auto"`: it probes
`server/discover` with a 5s timeout (McpClient/ProbeTimeout) and falls back to
the legacy `initialize` handshake when the probe does not answer in time.
`content-creator` cold-starts slower than 5s in a fresh worktree, so the probe
timed out → the client sent a legacy initialize → the server raised
EraNegotiationFailed ("connection is serving the 2026-07-28 protocol; the
initialize handshake is not accepted"). Pinning the protocol removes the
probe race: no probe, no legacy fallback.

Guard: if a new local AXIS server is added to opencode.jsonc without the pin
(or someone removes it), this test fails.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG = REPO_ROOT / "opencode.jsonc"
VALIDATOR = REPO_ROOT / "scripts" / "validate-opencode-config.py"

spec = importlib.util.spec_from_file_location("validate_opencode_config", VALIDATOR)
assert spec and spec.loader
voc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voc)

PROTOCOL = "2026-07-28"


def _servers() -> dict:
    cfg = json.loads(voc.strip_jsonc(CONFIG.read_text(encoding="utf-8")))
    return cfg["mcp"]["servers"]


def _axis_local_servers() -> dict[str, dict]:
    out = {}
    for name, server in _servers().items():
        if server.get("type") != "local":
            continue
        command = server.get("command") or []
        if any("axis_mcp" in str(part) for part in command):
            out[name] = server
    return out


def test_axis_mcp_servers_pin_protocol_2026_07_28():
    servers = _axis_local_servers()
    assert servers, "expected the AXIS MCP servers in opencode.jsonc mcp.servers"
    missing = {
        name: s.get("protocol")
        for name, s in servers.items()
        if not s.get("disabled") and s.get("protocol") != PROTOCOL
    }
    assert not missing, (
        "local AXIS MCP servers must pin protocol=2026-07-28 "
        f"(auto probe races the 5s timeout on slow worktree starts): {missing}"
    )


def test_content_creator_is_pinned():
    server = _servers()["content-creator"]
    assert server["protocol"] == PROTOCOL
