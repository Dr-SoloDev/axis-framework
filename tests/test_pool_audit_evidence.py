"""Guard tests for the POOL-AUDIT-D1 evidence helpers (read-only, no pool on).

These pin the facts the audit decision rests on, so a later config edit cannot
silently flip them:

* `"pool": true` is not enabled on any server in opencode.jsonc until the
  Owner/CEO decides (this audit returned NO-GO for the 9 local axis servers);
* with the shipped `"cwd": "."`, the OpenCode 2.5.1 local pool key resolves to
  a different absolute cwd per location → per-location keys → no cross-location
  sharing;
* with a fixed absolute cwd the keys would match (the only way to share), which
  is exactly what would route every location's data to one checkout.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "pool-audit-evidence.py"

spec = importlib.util.spec_from_file_location("pool_audit_evidence", SCRIPT)
assert spec and spec.loader
pa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pa)


def _server(**overrides) -> dict:
    server = {
        "type": "local",
        "protocol": "2026-07-28",
        "command": [
            "/data/projects/Lab-solocorp-os2.4/.venv/bin/python3",
            "-m",
            "axis_mcp.coo",
        ],
        "cwd": ".",
        "timeout": {"startup": 120000, "catalog": 120000, "execution": 120000},
    }
    server.update(overrides)
    return server


def test_relative_cwd_gives_a_different_pool_key_per_location(tmp_path):
    server = _server()
    a = str(tmp_path / "loc-a")
    b = str(tmp_path / "loc-b")
    (tmp_path / "loc-a").mkdir()
    (tmp_path / "loc-b").mkdir()

    assert pa.pool_key(server, a) != pa.pool_key(server, b)
    assert pa.pool_key(server, a) == pa.pool_key(server, a)
    assert pa.resolve_cwd(a, ".") == str((tmp_path / "loc-a").resolve())
    assert pa.pool_key_payload(server, a)["cwd"] == str((tmp_path / "loc-a").resolve())


def test_fixed_absolute_cwd_would_share_one_key(tmp_path):
    fixed = str(tmp_path / "canonical")
    (tmp_path / "loc-a").mkdir()
    (tmp_path / "loc-b").mkdir()
    server = _server(cwd=fixed)

    assert pa.pool_key(server, str(tmp_path / "loc-a")) == pa.pool_key(
        server, str(tmp_path / "loc-b")
    )


def test_protocol_legacy_servers_are_never_pooled():
    """Pool eligibility requires a non-legacy protocol; the payload records it."""

    server = _server(protocol=None)  # unset → "auto"
    assert pa.pool_key_payload(server, "/tmp")["protocol"] == "auto"
    legacy = _server(protocol="legacy")
    assert pa.pool_key_payload(legacy, "/tmp")["protocol"] == "legacy"


def test_shipped_config_has_no_pool_enabled_and_pins_protocol():
    servers = pa.load_mcp_servers(REPO_ROOT / "opencode.jsonc")
    enabled_pool = {
        name: s.get("pool") for name, s in servers.items() if s.get("pool") is True
    }
    assert enabled_pool == {}, f"pool must stay off until Owner decides: {enabled_pool}"

    axis = {
        name: s
        for name, s in servers.items()
        if s.get("type") == "local"
        and any("axis_mcp" in str(p) for p in s.get("command", []))
    }
    # 10 local axis_mcp servers + design (registered 2026-12-28, ADR-049)
    assert len(axis) == 11
    assert {
        name for name, s in axis.items() if s.get("protocol") != "2026-07-28"
    } == set()
    assert {name for name, s in axis.items() if s.get("cwd") != "."} == set()


def test_evidence_collect_shape_is_read_only(tmp_path):
    """collect() runs on a tmp location with no config → no error, no writes."""

    loc = tmp_path / "empty-loc"
    loc.mkdir()
    result = pa.collect([str(loc)], python="/usr/bin/python3")
    assert result["locations"] == [str(loc)]
    assert result["config"]["server_count"][str(loc)] == 0
    assert result["pool_key"]["unique_keys"] == 0
    assert sorted(tmp_path.iterdir()) == [loc]  # nothing written
