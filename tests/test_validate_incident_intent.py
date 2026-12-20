"""Tests for scripts/validate-incident-intent.py (Phase 5.1 — M10 §8.3)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = REPO_ROOT / "scripts" / "validate-incident-intent.py"
INC = "INC-20261220-01"
INTENT = "INT-20261220-98"
HEAD = "a" * 40


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_json(path: Path, obj) -> Path:
    return _write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(root: Path, inc_id: str = INC):
    return subprocess.run(
        [sys.executable, str(VALIDATOR), inc_id, "--runtime-root", str(root)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=90,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
    )


def _out(proc) -> dict:
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    return json.loads(lines[-1]) if lines else {}


def _codes(proc) -> set[str]:
    return {f["code"] for f in _out(proc).get("findings", [])}


def _root(tmp_path: Path) -> Path:
    root = tmp_path / "runtime"
    (root / "bus/evidence/incidents").mkdir(parents=True)
    (root / "bus/evidence/sdlc-loop").mkdir(parents=True)
    (root / "bus/monitor").mkdir(parents=True)
    return root


def _incident(**overrides) -> dict:
    inc = {
        "schema_version": 1,
        "id": INC,
        "severity": "HIGH",
        "status": "open",
        "service": "busd",
        "opened_at": "2026-12-20T01:00:00Z",
        "opened_by": "architect",
        "closed_at": None,
        "detected_by": "manual",
        "alert_ref": None,
        "previous_intent": None,
        "previous_intent_note": None,
        "intent_ref": None,
        "postmortem_ref": None,
        "close_reason": None,
        "decided_by": None,
        "owner_role": "architect",
        "ic": "architect on-call",
    }
    inc.update(overrides)
    return inc


def _timeline(entries: list[dict] | None = None, *, closed: bool = False) -> list[dict]:
    rows = entries or [
        {
            "ts": "2026-12-20T01:00:00Z",
            "actor_role": "architect",
            "actor": "architect",
            "action": "opened",
            "evidence_ref": "bus/monitor/alerts.jsonl",
        },
    ]
    if closed:
        rows = list(rows) + [
            {
                "ts": "2026-12-20T02:30:00Z",
                "actor_role": "architect",
                "actor": "architect",
                "action": "validate-incident-intent",
                "evidence_ref": "sha256:abc123 exit 0",
            },
        ]
    return rows


def _write_incident(
    root: Path,
    inc: dict,
    timeline: list[dict],
    *,
    postmortem: bool = False,
    inc_id: str = INC,
):
    d = root / "bus/evidence/incidents" / inc_id
    d.mkdir(parents=True, exist_ok=True)
    _write_json(d / "incident.json", inc)
    _write(d / "timeline.jsonl", "\n".join(json.dumps(e) for e in timeline) + "\n")
    if postmortem:
        _write(d / "postmortem.md", "# Postmortem\n\n- root cause: fixture\n")
    return d


def _write_alert(root: Path, events: list[dict]) -> None:
    path = root / "bus/monitor/alerts.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")


# ── open incident schema / timeline ─────────────────────────────────────


def test_open_incident_valid(tmp_path):
    root = _root(tmp_path)
    _write_incident(root, _incident(), _timeline())
    proc = _run(root)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert _out(proc)["ok"] is True


@pytest.mark.parametrize(
    "override,code",
    [
        ({"severity": "SUPER"}, "SEVERITY_INVALID"),
        ({"status": "weird"}, "STATUS_INVALID"),
        ({"service": "nope"}, "SERVICE_INVALID"),
        ({"opened_by": "qa"}, "OPENED_BY_INVALID"),
        ({"closed_at": "2026-12-20T03:00:00Z"}, "CLOSED_AT_MUST_BE_NULL"),
        ({"id": "INC-20261220-99"}, "ID_MISMATCH"),
        ({"id": "BAD-ID"}, "ID_FORMAT"),
        ({"alert_ref": "ALERT-bad"}, "ALERT_REF_INVALID"),
        ({"decided_by": "qa"}, "DECIDED_BY_INVALID"),
        ({"owner_role": "qa"}, "OWNER_ROLE_INVALID"),
        ({"detected_by": "unknown"}, "DETECTED_BY_INVALID"),
        ({"ic": ""}, "IC_INVALID"),
    ],
)
def test_schema_enum_negatives(tmp_path, override, code):
    root = _root(tmp_path)
    _write_incident(root, _incident(**override), _timeline())
    proc = _run(root)
    assert proc.returncode == 1
    assert code in _codes(proc)


def test_timeline_decreasing_ts_and_missing_fields(tmp_path):
    root = _root(tmp_path)
    rows = [
        {
            "ts": "2026-12-20T01:05:00Z",
            "actor_role": "architect",
            "actor": "a",
            "action": "opened",
            "evidence_ref": "x",
        },
        {
            "ts": "2026-12-20T01:00:00Z",
            "actor_role": "architect",
            "actor": "a",
            "action": "note",
            "evidence_ref": "x",
        },
    ]
    _write_incident(root, _incident(), rows)
    proc = _run(root)
    assert proc.returncode == 1 and "TIMELINE_TS_DECREASING" in _codes(proc)

    root2 = _root(tmp_path / "r2")
    _write_incident(
        root2, _incident(), [{"ts": "2026-12-20T01:00:00Z", "action": "opened"}]
    )
    proc2 = _run(root2)
    assert proc2.returncode == 1 and "TIMELINE_MISSING_FIELDS" in _codes(proc2)


def test_timeline_missing_file(tmp_path):
    root = _root(tmp_path)
    d = root / "bus/evidence/incidents" / INC
    _write_json(d / "incident.json", _incident())
    proc = _run(root)
    assert proc.returncode == 1 and "TIMELINE_MISSING" in _codes(proc)


def test_closed_requires_validator_timeline_record(tmp_path):
    root = _root(tmp_path)
    inc = _incident(
        status="closed",
        closed_at="2026-12-20T03:00:00Z",
        close_reason="not a problem",
        decided_by="ceo",
    )
    _write_incident(root, inc, _timeline(closed=False))
    proc = _run(root)
    assert proc.returncode == 1
    assert "TIMELINE_VALIDATOR_RECORD_MISSING" in _codes(proc)


# ── closed route (B) ────────────────────────────────────────────────────


def test_closed_route_b_valid(tmp_path):
    root = _root(tmp_path)
    inc = _incident(
        status="closed",
        closed_at="2026-12-20T03:00:00Z",
        close_reason="false alarm; not a problem",
        decided_by="ceo",
    )
    _write_incident(root, inc, _timeline(closed=True))
    proc = _run(root)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_closed_route_b_missing_reason_or_decided(tmp_path):
    root = _root(tmp_path)
    inc = _incident(status="closed", closed_at="2026-12-20T03:00:00Z", decided_by="ceo")
    _write_incident(root, inc, _timeline(closed=True))
    proc = _run(root)
    assert proc.returncode == 1 and "CLOSE_REASON_REQUIRED" in _codes(proc)

    root2 = _root(tmp_path / "r2")
    inc2 = _incident(
        status="closed", closed_at="2026-12-20T03:00:00Z", close_reason="nope"
    )
    _write_incident(root2, inc2, _timeline(closed=True))
    proc2 = _run(root2)
    assert proc2.returncode == 1 and "DECIDED_BY_REQUIRED" in _codes(proc2)


def test_closed_crit_requires_postmortem(tmp_path):
    root = _root(tmp_path)
    inc = _incident(
        severity="CRIT",
        status="closed",
        closed_at="2026-12-20T03:00:00Z",
        close_reason="not a problem",
        decided_by="ceo",
    )
    _write_incident(root, inc, _timeline(closed=True), postmortem=False)
    proc = _run(root)
    assert proc.returncode == 1 and "POSTMORTEM_MISSING" in _codes(proc)

    _write(root / "bus/evidence/incidents" / INC / "postmortem.md", "# pm\n")
    proc2 = _run(root)
    assert proc2.returncode == 0, proc2.stdout + proc2.stderr


# ── linked closed intent fixture (route A) ──────────────────────────────


def _make_closed_intent(
    root: Path,
    intent_ref: str = INTENT,
    with_ref_line: bool = True,
    truncate: int | None = None,
) -> Path:
    d = root / "bus/evidence/sdlc-loop" / intent_ref
    d.mkdir(parents=True, exist_ok=True)
    spec = (
        "# spec — fixture\n\n> **Intent:** %s · **Spec version:** v0.1 · **Status:** approved\n"
        % intent_ref
    )
    _write(d / "spec.md", spec)
    intent_md = "# intent\n\n"
    if with_ref_line:
        intent_md += f"- **Incident ref:** {INC}\n"
    _write(d / "intent.md", intent_md)
    spec_sha = _sha(d / "spec.md")

    def sec_record(gate: str) -> dict:
        return {
            "schema_version": 1,
            "intent": intent_ref,
            "gate": gate,
            "verifier": {"id": "cybersec-sai", "role": "cybersec"},
            "maker": {"id": "engineering-changful", "role": "engineering"},
            "verdict": "pass",
            "head_sha": HEAD,
            "spec_version": "v0.1",
            "checked_at": "2026-01-01T00:00:00Z",
            "findings": {"blocking": 0, "non_blocking": 0, "items": []},
            "artifacts": [{"path": "spec.md", "sha256": spec_sha}],
            "severity_max": "low",
            "unresolved_high_critical": 0,
        }

    sec_paths = {}
    for gate in ("G5", "G6"):
        p = d / "records" / f"sec-{gate}.json"
        _write_json(p, sec_record(gate))
        sec_paths[gate] = {"path": f"records/sec-{gate}.json", "sha256": _sha(p)}

    specs = [
        ("G0", "idea", "intent", ("ceo-tebo", "ceo"), [("product-produck", "product")]),
        ("G1", "intent", "spec", ("ceo-tebo", "ceo"), [("product-produck", "product")]),
        (
            "G2",
            "spec",
            "plan",
            ("product-produck", "product"),
            [("architect-songsak", "cto"), ("cybersec-sai", "cybersec")],
        ),
        (
            "G3",
            "plan",
            "build",
            ("engineering-changful", "engineering"),
            [("product-produck", "product"), ("architect-songsak", "cto")],
        ),
        (
            "G4",
            "build",
            "test",
            ("engineering-changful", "engineering"),
            [("qa", "qa")],
        ),
        (
            "G5",
            "test",
            "review",
            ("engineering-changful", "engineering"),
            [("qa", "qa")],
        ),
        (
            "G6",
            "review",
            "deploy",
            ("qa", "qa"),
            [("minimal-change-engineer", "reviewer"), ("cybersec-sai", "cybersec")],
        ),
        (
            "G7",
            "deploy",
            "monitor",
            ("devops-automator", "devops-sre"),
            [("ceo-tebo", "ceo")],
        ),
        ("G8", "monitor", "closed", ("sre", "sre-monitor"), [("ceo-tebo", "ceo")]),
    ]
    lines = []
    for i, (gate, frm, to, actor, checkers) in enumerate(specs):
        ts = f"2026-01-01T00:00:{i:02d}Z"
        entry = {
            "schema_version": 1,
            "ts": ts,
            "recorded_at": ts,
            "intent": intent_ref,
            "gate": gate,
            "from": frm,
            "to": to,
            "verdict": "pass",
            "actor": {"id": actor[0], "role": actor[1], "record": None},
            "checker": [{"id": c[0], "role": c[1], "record": None} for c in checkers],
            "security_record": sec_paths.get(gate),
            "artifacts": [{"path": "spec.md", "sha256": spec_sha}],
            "refs": {
                "pr": None,
                "head": HEAD if gate in ("G4", "G5", "G6") else None,
                "ci_run": None,
            },
            "approval": None,
            "automation": None,
            "recorded_by": "manual-bootstrap",
            "prior_attempts": [],
            "supersedes": None,
        }
        lines.append(json.dumps(entry))
    if truncate is not None:
        lines = lines[:truncate]
    _write(d / "transitions.jsonl", "\n".join(lines) + "\n")
    return d


def test_linked_intent_fixture_validates_closed(tmp_path):
    root = _root(tmp_path)
    d = _make_closed_intent(root)
    # sanity: writer validate says closed
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/sdlc-transition.py"),
            "validate",
            "--intent-dir",
            str(d),
        ],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout.strip().splitlines()[-1])["cursor"] == "closed"


def test_closed_route_a_converted_valid(tmp_path):
    root = _root(tmp_path)
    _make_closed_intent(root)
    inc = _incident(
        status="closed",
        closed_at="2026-12-20T03:00:00Z",
        intent_ref=INTENT,
        postmortem_ref="postmortem.md",
    )
    _write_incident(root, inc, _timeline(closed=True), postmortem=True)
    proc = _run(root)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_route_a_missing_incident_ref_line_and_mismatch(tmp_path):
    root = _root(tmp_path)
    _make_closed_intent(root, with_ref_line=False)
    inc = _incident(
        status="closed",
        closed_at="2026-12-20T03:00:00Z",
        intent_ref=INTENT,
        postmortem_ref="postmortem.md",
    )
    _write_incident(root, inc, _timeline(closed=True), postmortem=True)
    proc = _run(root)
    assert proc.returncode == 1 and "INTENT_INCIDENT_REF_MISSING" in _codes(proc)

    root2 = _root(tmp_path / "r2")
    d = _make_closed_intent(root2, with_ref_line=False)
    _write(d / "intent.md", f"- **Incident ref:** INC-20261220-99\n")
    _write_incident(root2, inc, _timeline(closed=True), postmortem=True)
    proc2 = _run(root2)
    assert proc2.returncode == 1 and "INTENT_INCIDENT_REF_MISMATCH" in _codes(proc2)


def test_route_a_linked_intent_not_closed(tmp_path):
    root = _root(tmp_path)
    _make_closed_intent(root, truncate=4)  # ends at G3 → cursor build
    inc = _incident(
        status="closed",
        closed_at="2026-12-20T03:00:00Z",
        intent_ref=INTENT,
        postmortem_ref="postmortem.md",
    )
    _write_incident(root, inc, _timeline(closed=True), postmortem=True)
    proc = _run(root)
    assert proc.returncode == 1
    assert "INTENT_NOT_CLOSED" in _codes(proc) or "INTENT_G8_MISSING" in _codes(proc)


def test_route_a_missing_postmortem(tmp_path):
    root = _root(tmp_path)
    _make_closed_intent(root)
    inc = _incident(
        status="closed",
        closed_at="2026-12-20T03:00:00Z",
        intent_ref=INTENT,
        postmortem_ref="postmortem.md",
    )
    _write_incident(root, inc, _timeline(closed=True), postmortem=False)
    proc = _run(root)
    assert proc.returncode == 1 and "POSTMORTEM_MISSING" in _codes(proc)


# ── alert_ref two-way / previous_intent / IO ────────────────────────────


def _alert_ev(**kw):
    ev = {
        "schema_version": 1,
        "ts": "2026-12-20T01:00:00Z",
        "event": "opened",
        "alert_id": "ALERT-20261220-01",
        "service": "busd",
        "metric": "queue.failed_dead",
        "level": "critical",
        "sop05": "CRIT",
        "actor_role": "evaluator",
        "incident_ref": None,
    }
    ev.update(kw)
    return ev


def test_alert_ref_two_way(tmp_path):
    root = _root(tmp_path)
    inc = _incident(alert_ref="ALERT-20261220-01")
    _write_incident(root, inc, _timeline())
    _write_alert(
        root,
        [
            _alert_ev(),
            _alert_ev(event="escalated", ts="2026-12-20T01:05:00Z", incident_ref=INC),
        ],
    )
    proc = _run(root)
    assert proc.returncode == 0, proc.stdout + proc.stderr

    # latest event does not point back → fail
    root2 = _root(tmp_path / "r2")
    _write_incident(root2, inc, _timeline())
    _write_alert(root2, [_alert_ev()])
    proc2 = _run(root2)
    assert proc2.returncode == 1 and "ALERT_REF_NOT_TWO_WAY" in _codes(proc2)

    # reverse: alert points to incident but incident.alert_ref null → fail
    root3 = _root(tmp_path / "r3")
    _write_incident(root3, _incident(), _timeline())
    _write_alert(root3, [_alert_ev(incident_ref=INC)])
    proc3 = _run(root3)
    assert proc3.returncode == 1 and "ALERT_REF_REVERSE_MISMATCH" in _codes(proc3)


def test_previous_intent_rules(tmp_path):
    root = _root(tmp_path)
    inc = _incident(previous_intent="INT-20261220-90")
    _write_incident(root, inc, _timeline())
    proc = _run(root)
    assert proc.returncode == 1 and "PREVIOUS_INTENT_MISSING" in _codes(proc)

    # detected_by=alert + previous_intent null requires note
    root2 = _root(tmp_path / "r2")
    _write_incident(root2, _incident(detected_by="alert"), _timeline())
    proc2 = _run(root2)
    assert proc2.returncode == 1 and "PREVIOUS_INTENT_NOTE_REQUIRED" in _codes(proc2)
    root3 = _root(tmp_path / "r3")
    _write_incident(
        root3,
        _incident(
            detected_by="alert", previous_intent_note="no prior intent; first run"
        ),
        _timeline(),
    )
    assert _run(root3).returncode == 0


def test_usage_and_io_exit_2(tmp_path):
    root = _root(tmp_path)
    proc = _run(root, "INC-20261220-99")  # dir missing → IO error 2
    assert proc.returncode == 2
    bad = _run(root, "BAD")
    assert bad.returncode == 1
