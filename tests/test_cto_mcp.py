"""P1 scaffold tests for cto-mcp (D1 §5–§9).

Run from the cto-mcp directory:
    python -m pytest tests -q -o addopts=""
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cto_mcp.config import ConfigError, load_config  # noqa: E402
from cto_mcp.context import load_ctx  # noqa: E402
from cto_mcp.ledger import Ledger  # noqa: E402
from cto_mcp.paths import PathError, resolve_inside  # noqa: E402
from cto_mcp.recorder import call_recorded  # noqa: E402
from cto_mcp.tools import evidence, gate, handoff, playbook, testrunner  # noqa: E402

GOOD_HANDOFF = {
    "id": "H-001",
    "from": "ceo",
    "to": "cto",
    "title": "Ship feature X",
    "acceptance_criteria": ["tests pass"],
    "deadline": "2026-12-31T00:00:00Z",
    "priority": "P1",
    "context": "demo handoff",
}


@pytest.fixture
def proj(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_ok.py").write_text(
        "def test_ok():\n    assert 1 + 1 == 2\n", encoding="utf-8"
    )
    (root / "tests" / "test_bad.py").write_text(
        "def test_bad():\n    assert 1 == 2\n", encoding="utf-8"
    )
    (root / "data.txt").write_text("hello evidence\n", encoding="utf-8")
    cfg = {
        "schema": "cto-mcp.config/1",
        "root": ".",
        "storage": ".cto-mcp",
        "safety": {"max_output_chars": 2000, "timeout_seconds": 120},
        "test_run": {
            "suites": {
                "ok-suite": {"paths": ["tests/test_ok.py"], "timeout_seconds": 60},
                "bad-suite": {"paths": ["tests/test_bad.py"], "timeout_seconds": 60},
            }
        },
        "gates": {
            "default": {
                "require_evidence": True,
                "min_evidence": 1,
                "forbid_failed": True,
                "require_hash_match": True,
            }
        },
        "veto": {"blocking_statuses": ["failed", "blocked"]},
    }
    cfg_path = root / "cto.config.json"
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    monkeypatch.setenv("CTO_MCP_CONFIG", str(cfg_path))
    return {"root": root, "cfg": cfg_path, "ctx": load_ctx()}


# ── config / paths ─────────────────────────────────────────────────────────


def test_missing_config_is_config_error(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "nope.json")


def test_bad_schema_is_config_error(proj):
    bad = proj["cfg"].with_name("bad.json")
    bad.write_text(json.dumps({"schema": "wrong"}), encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(bad)


def test_suite_path_escape_rejected_at_load(proj):
    data = json.loads(proj["cfg"].read_text(encoding="utf-8"))
    data["test_run"]["suites"]["x"] = {"paths": ["../etc/passwd"]}
    bad = proj["cfg"].with_name("escape.json")
    bad.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(bad)


def test_resolve_inside_rejects_escape_and_absolute(proj):
    root = proj["root"]
    assert resolve_inside(root, "data.txt").name == "data.txt"
    with pytest.raises(PathError):
        resolve_inside(root, "../outside.txt")
    with pytest.raises(PathError):
        resolve_inside(root, "/etc/passwd")


# ── ledger ────────────────────────────────────────────────────────────────


def test_ledger_chain_verify_and_tamper(tmp_path):
    led = Ledger(tmp_path / "st")
    led.append("one", x=1)
    led.append("two", y=2)
    assert led.verify() == {"ok": True, "rows": 2, "first_bad": None, "error": None}

    lines = led.path.read_text(encoding="utf-8").splitlines()
    first = json.loads(lines[0])
    first["x"] = 999
    lines[0] = json.dumps(
        first, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    led.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    v = led.verify()
    assert v["ok"] is False and v["first_bad"] == 0 and v["error"] == "hash_mismatch"


def test_recorder_appends_one_tool_call_row(proj):
    ctx = proj["ctx"]
    result = call_recorded(ctx, "handoff_validate", handoff.validate, GOOD_HANDOFF)
    assert result["ok"] is True
    rows = [r for r in ctx.ledger.rows() if r.get("kind") == "tool_call"]
    assert len(rows) == 1
    assert rows[0]["tool"] == "handoff_validate"
    assert rows[0]["ok"] is True
    assert ctx.ledger.verify()["ok"] is True


# ── handoff ───────────────────────────────────────────────────────────────


def test_handoff_validate_ok_and_recorded(proj):
    r = handoff.validate(proj["ctx"], GOOD_HANDOFF)
    assert r["ok"] is True
    assert r["normalized"]["id"] == "H-001"
    rows = [
        x for x in proj["ctx"].ledger.rows() if x.get("kind") == "handoff_validated"
    ]
    assert len(rows) == 1 and rows[0]["handoff_id"] == "H-001"


def test_handoff_validate_missing_fields(proj):
    r = handoff.validate(proj["ctx"], {})
    assert r["ok"] is False
    assert any("acceptance_criteria" in v for v in r["violations"])
    assert not [
        x for x in proj["ctx"].ledger.rows() if x.get("kind") == "handoff_validated"
    ]


def test_handoff_validate_rejects_bad_priority_and_deadline(proj):
    bad = dict(GOOD_HANDOFF, priority="P9", deadline="tomorrow")
    r = handoff.validate(proj["ctx"], bad)
    assert r["ok"] is False
    assert len(r["violations"]) >= 2


def test_handoff_confirm_requires_validation(proj):
    ctx = proj["ctx"]
    r = handoff.confirm(ctx, "H-001", "acknowledged", "eng")
    assert r["ok"] is False and r["error"] == "handoff_not_validated"

    handoff.validate(ctx, GOOD_HANDOFF)
    r2 = handoff.confirm(ctx, "H-001", "acknowledged", "eng")
    assert r2["ok"] is True and r2["status"] == "acknowledged"
    assert [x for x in ctx.ledger.rows() if x.get("kind") == "handoff_confirm"]


def test_handoff_confirm_rejects_invalid_status(proj):
    handoff.validate(proj["ctx"], GOOD_HANDOFF)
    r = handoff.confirm(proj["ctx"], "H-001", "ok", "eng")
    assert r["ok"] is False and r["error"] == "invalid_status"


def test_handoff_get_timeline(proj):
    ctx = proj["ctx"]
    handoff.validate(ctx, GOOD_HANDOFF)
    handoff.confirm(ctx, "H-001", "acknowledged", "eng")
    g = handoff.get(ctx, "H-001")
    assert g["ok"] is True and g["found"] is True
    kinds = [e["kind"] for e in g["events"]]
    assert "handoff_validated" in kinds and "handoff_confirm" in kinds


# ── evidence / artifacts ──────────────────────────────────────────────────


def test_evidence_record_writes_content_addressed_file(proj):
    ctx = proj["ctx"]
    r = evidence.record(
        ctx,
        "T-1",
        "passed",
        suite_id="ok-suite",
        note="ok",
        artifact_paths=["data.txt"],
    )
    assert r["ok"] is True
    p = proj["root"] / r["evidence_path"]
    assert p.is_file()
    assert hashlib.sha256(p.read_bytes()).hexdigest() == r["evidence_id"]


def test_evidence_rejects_bad_status_and_bad_paths(proj):
    ctx = proj["ctx"]
    assert evidence.record(ctx, "T-1", "probably-fine")["error"] == "invalid_status"
    assert (
        evidence.record(ctx, "T-1", "passed", artifact_paths=["../x"])["error"]
        == "path_escape"
    )
    assert (
        evidence.record(ctx, "T-1", "passed", artifact_paths=["missing.txt"])["error"]
        == "artifact_missing"
    )


def test_artifact_register(proj):
    ctx = proj["ctx"]
    r = evidence.register_artifact(ctx, "data.txt", project_id="p1")
    assert r["ok"] is True
    assert (
        r["sha256"]
        == hashlib.sha256((proj["root"] / "data.txt").read_bytes()).hexdigest()
    )
    assert evidence.register_artifact(ctx, "../x")["ok"] is False
    assert evidence.register_artifact(ctx, "missing.txt")["error"] == "artifact_missing"


# ── test_run (allowlist) ──────────────────────────────────────────────────


def test_test_run_passes(proj):
    r = testrunner.run(proj["ctx"], "ok-suite", task_id="T-9")
    assert r["ok"] is True and r["exit_code"] == 0 and r["result"] == "passed"
    assert r["evidence"]["ok"] is True


def test_test_run_fails_nonzero_exit(proj):
    r = testrunner.run(proj["ctx"], "bad-suite", task_id="T-10")
    assert r["ok"] is True and r["exit_code"] != 0 and r["result"] == "failed"


def test_test_run_unknown_and_invalid_suite(proj):
    ctx = proj["ctx"]
    assert testrunner.run(ctx, "nope")["error"] == "unknown_suite"
    assert testrunner.run(ctx, "../etc")["error"] == "invalid_suite_id"


# ── gate ──────────────────────────────────────────────────────────────────


def test_gate_blocked_without_evidence(proj):
    r = gate.check(proj["ctx"], "T-1")
    assert r["ok"] is True and r["verdict"] == "BLOCKED"


def test_gate_pass_with_passed_evidence(proj):
    ctx = proj["ctx"]
    evidence.record(ctx, "T-1", "passed")
    r = gate.check(ctx, "T-1")
    assert r["verdict"] == "PASS"
    assert all(c["ok"] for c in r["checks"])


def test_gate_blocked_on_failed_evidence(proj):
    ctx = proj["ctx"]
    evidence.record(ctx, "T-1", "passed")
    evidence.record(ctx, "T-1", "failed")
    r = gate.check(ctx, "T-1")
    assert r["verdict"] == "BLOCKED"


def test_gate_detects_tampered_evidence(proj):
    ctx = proj["ctx"]
    r = evidence.record(ctx, "T-1", "passed")
    (proj["root"] / r["evidence_path"]).write_text("{}", encoding="utf-8")
    g = gate.check(ctx, "T-1")
    assert g["verdict"] == "BLOCKED"
    hc = [c for c in g["checks"] if c["check"] == "evidence_hash_match"]
    assert hc and hc[0]["ok"] is False


# ── playbook / health ─────────────────────────────────────────────────────


def test_playbook_returns_soul_and_team(proj):
    ctx = proj["ctx"]
    r = playbook.playbook(ctx, "cto_soul")
    assert r["ok"] is True and "Layer 0" in r["content"]
    t = playbook.playbook(ctx, "team/sre")
    assert t["ok"] is True
    assert playbook.playbook(ctx, "nope")["error"] == "unknown_kind"


def test_health_is_measured(proj):
    ctx = proj["ctx"]
    h = playbook.health(ctx)
    assert h["ok"] is True and h["status"] == "healthy"
    assert h["checks"] == {
        "config": True,
        "storage_writable": True,
        "ledger": True,
        "suites": True,
    }
    assert "ok-suite" in h["suites"]


# ── server (MCP registration + wrappers) ──────────────────────────────────


def test_server_registers_nine_tools():
    from cto_mcp import server

    tools = asyncio.run(server.mcp.list_tools())
    names = sorted(t.name for t in tools)
    assert names == sorted(
        [
            "handoff_validate",
            "handoff_confirm",
            "handoff_get",
            "evidence_record",
            "artifact_register",
            "test_run",
            "gate_check",
            "cto_playbook",
            "cto_health",
        ]
    )


def test_server_tools_run_with_env_config(proj):
    from cto_mcp import server

    assert server.cto_health()["status"] == "healthy"
    assert server.handoff_validate(GOOD_HANDOFF)["ok"] is True
    assert server.handoff_confirm("H-001", "acknowledged", "eng")["ok"] is True
    assert server.evidence_record("H-001", "passed")["ok"] is True
    assert server.gate_check("H-001")["verdict"] == "PASS"
    assert server.cto_playbook("checklist_review")["ok"] is True


def test_server_returns_config_error_when_config_missing(monkeypatch, tmp_path):
    from cto_mcp import server

    monkeypatch.setenv("CTO_MCP_CONFIG", str(tmp_path / "missing.json"))
    r = server.cto_health()
    assert r["ok"] is False and r["error"] == "config_error"
