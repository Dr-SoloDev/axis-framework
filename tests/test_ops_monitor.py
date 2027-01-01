"""Tests for scripts/ops-monitor.py (Phase 5.1 — I-1/I-13/I-14/I-15/I-16/I-4).

Hermetic: tmp runtime roots + local loopback HTTP servers only.
No external network, no LLM, no skips, no xfail.
"""

from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
OPS = REPO_ROOT / "scripts" / "ops-monitor.py"
INBOX = REPO_ROOT / "scripts" / "inbox.py"
REPO_CONFIG = REPO_ROOT / "config" / "ops-monitor.json"


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _run(args: list[str], env_extra: dict | None = None, cwd: Path | None = None):
    env = dict(os.environ)
    env.pop("SOLOCORP_RUNTIME_ROOT", None)
    env.pop("SOLOCORP_INBOX_STRICT", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, str(OPS), *args],
        cwd=str(cwd or REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=90,
        env=env,
    )


def _out(proc) -> dict:
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    assert lines, f"no stdout; stderr={proc.stderr}"
    return json.loads(lines[-1])


def _write_json(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return path


def _git(root: Path, *args: str, env: dict | None = None):
    e = dict(os.environ)
    e.update(
        {
            "GIT_AUTHOR_NAME": "T",
            "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "T",
            "GIT_COMMITTER_EMAIL": "t@example.com",
        }
    )
    if env:
        e.update(env)
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        env=e,
        timeout=20,
    )


def _make_runtime(tmp_path: Path, *, baselines=None, services=None, config_edit=None):
    root = tmp_path / "runtime"
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q", "-b", "main")
    (root / "README.md").write_text("base\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    for rel in (
        "bus/system",
        "bus/inbox/queues",
        "bus/inbox/config",
        "bus/inbox/store",
        "bus/inbox/sent",
        "bus/evidence/sdlc-loop/phase5",
        "config",
        "loop_runner",
        "logs",
    ):
        (root / rel).mkdir(parents=True, exist_ok=True)
    _write_json(
        root / "bus/inbox/config/routes.json",
        {
            "routes": {
                "ceo": ["__all__"],
                "coo": ["__all__"],
                "__human__": ["__all__"],
                "architect": ["ceo", "coo", "__human__", "cybersec"],
                "cybersec": ["ceo", "coo", "architect", "__human__"],
            }
        },
    )
    cfg = json.loads(REPO_CONFIG.read_text(encoding="utf-8"))
    # Hermetic: config/ops-monitor.json may carry a time-bound CEO waiver
    # (baseline_waiver §10.5 Option B). Tests here assert the un-waived
    # semantics, so a waiver committed later must not flip their outcome.
    cfg.pop("baseline_waiver", None)
    cfg["probes"]["busd"]["enabled"] = False
    cfg["probes"]["app"]["enabled"] = False
    if services is not None:
        cfg["services"] = list(services)
    if baselines is not None:
        cfg["baselines"] = dict(baselines)
    if config_edit:
        config_edit(cfg)
    cfg_path = root / "config/ops-monitor.json"
    _write_json(cfg_path, cfg)
    return root, cfg_path, cfg


def _write_sample(
    root: Path,
    ts: str,
    service: str,
    *,
    probe_ok=True,
    latency_ms=None,
    metrics=None,
    error=None,
) -> None:
    day = ts[:10]
    path = root / "bus/monitor/samples" / f"{day}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    obj = {
        "schema_version": 1,
        "ts": ts,
        "service": service,
        "probe_ok": probe_ok,
        "latency_ms": latency_ms,
        "metrics": metrics or {},
        "collector": "test",
        "collector_version": "0.1.0",
    }
    if error:
        obj["error"] = error
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + "\n")


def _write_heartbeat(path: Path, ts: str, *, consecutive_errors=0, last_exit=0) -> None:
    _write_json(
        path,
        {
            "ts": ts,
            "last_ok_ts": ts,
            "consecutive_errors": consecutive_errors,
            "last_exit": last_exit,
        },
    )


def _events(root: Path) -> list[dict]:
    path = root / "bus/monitor/alerts.jsonl"
    if not path.is_file():
        return []
    return [
        json.loads(ln)
        for ln in path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]


def _events_named(root: Path, event: str, metric: str | None = None) -> list[dict]:
    return [
        e
        for e in _events(root)
        if e.get("event") == event and (metric is None or e.get("metric") == metric)
    ]


# ── collect ─────────────────────────────────────────────────────────────


def _make_collect_assets(root: Path, now: datetime) -> None:
    db = root / "loop_runner/state.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE loops (id TEXT PRIMARY KEY, last_run TEXT, last_result TEXT, failures INTEGER DEFAULT 0)"
    )
    conn.execute(
        "INSERT INTO loops VALUES ('__scheduler__', ?, 'fired', 0)",
        (now.astimezone().replace(tzinfo=None).isoformat(),),
    )
    conn.execute(
        "INSERT INTO loops VALUES ('daily_brief', ?, 'ok', 0)",
        (now.astimezone().replace(tzinfo=None).isoformat(),),
    )
    conn.commit()
    conn.close()
    day = now.astimezone(timezone.utc).date().isoformat()
    ledger = root / "bus/system/token-ledger.jsonl"
    ledger.write_text(
        json.dumps(
            {"ok": True, "requests": 2, "output": 100, "cost": 0.01, "ts": _iso(now)}
        )
        + "\n",
        encoding="utf-8",
    )
    _write_json(
        root / "bus/system/llm_quota.json",
        {"locked_until_ms": 1, "reason": "free-limit", "model": "m"},
    )
    # make sure repo commit exists
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "assets", "--allow-empty")


def test_collect_writes_samples_heartbeat_and_no_secret(tmp_path):
    root, cfg_path, cfg = _make_runtime(tmp_path)
    now = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    _make_collect_assets(root, now)
    secret = "sk-THISISASECRETTOKENVALUE123456"
    env = {"SOLOCORP_API_KEY": secret, "SOLOCORP_RUNTIME_ROOT": str(root)}
    proc = _run(
        [
            "collect",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(now),
        ],
        env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = _out(proc)
    assert out["ok"] is True and out["samples"] == 6
    sample_file = root / "bus/monitor/samples/2026-12-20.jsonl"
    assert sample_file.is_file()
    lines = [
        json.loads(ln)
        for ln in sample_file.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert {s["service"] for s in lines} == {
        "busd",
        "app",
        "mcp",
        "loop_runner",
        "repo",
        "cost",
    }
    assert secret not in sample_file.read_text(encoding="utf-8")
    for s in lines:
        assert s["schema_version"] == 1 and s["ts"] == _iso(now) and "metrics" in s
    hb = json.loads(
        (root / "bus/monitor/collector-heartbeat.json").read_text(encoding="utf-8")
    )
    assert (
        hb["ts"] == _iso(now) and hb["consecutive_errors"] == 0 and hb["last_exit"] == 0
    )


def test_collect_http_probes_busd_and_app(tmp_path):
    root, cfg_path, _ = _make_runtime(tmp_path)
    now = datetime(2026, 12, 20, 12, 5, tzinfo=timezone.utc)
    _make_collect_assets(root, now)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/v1/health":
                body = {
                    "status": "ok",
                    "db": {"queue_pending": 1, "queue_failed": 0, "queue_dead": 0},
                    "facts_count": 10,
                    "routing_rules": 2,
                    "rules_in_sync": True,
                    "oldest_routed_age_seconds": None,
                    "uptime_seconds": 5,
                    "version": "0.6.2",
                }
            elif self.path == "/healthz":
                body = {
                    "status": "ok",
                    "app_version": "0.1.0",
                    "provider_state": "unconfigured",
                    "registry_valid": True,
                    "modules": {
                        "total": 13,
                        "enabled": 3,
                        "disabled": 10,
                        "connected": 0,
                        "error": 0,
                    },
                }
            else:
                self.send_response(404)
                self.end_headers()
                return
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["probes"]["busd"] = {
            "enabled": True,
            "url": f"http://127.0.0.1:{port}/v1/health",
            "timeout_s": 2.0,
        }
        cfg["probes"]["app"] = {
            "enabled": True,
            "url": f"http://127.0.0.1:{port}/healthz",
            "timeout_s": 2.0,
        }
        _write_json(cfg_path, cfg)
        proc = _run(
            [
                "collect",
                "--runtime-root",
                str(root),
                "--config",
                str(cfg_path),
                "--now",
                _iso(now),
            ]
        )
    finally:
        server.shutdown()
        server.server_close()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = [
        json.loads(ln)
        for ln in (root / "bus/monitor/samples/2026-12-20.jsonl")
        .read_text()
        .splitlines()
        if ln.strip()
    ]
    busd = next(s for s in lines if s["service"] == "busd")
    app = next(s for s in lines if s["service"] == "app")
    assert busd["probe_ok"] is True and busd["metrics"]["queue_pending"] == 1
    assert (
        busd["metrics"]["loops_active"] if "loops_active" in busd["metrics"] else True
    )  # placeholder not required
    assert "loops_active" not in busd["metrics"]
    assert app["probe_ok"] is True and app["metrics"]["modules_total"] == 13
    assert app["latency_ms"] is not None


def test_collect_probe_failure_exit_1_and_error_sample(tmp_path):
    root, cfg_path, _ = _make_runtime(tmp_path)
    now = datetime(2026, 12, 20, 12, 10, tzinfo=timezone.utc)
    _make_collect_assets(root, now)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    # find a closed loopback port
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    cfg["probes"]["busd"] = {
        "enabled": True,
        "url": f"http://127.0.0.1:{port}/v1/health",
        "timeout_s": 1.0,
    }
    _write_json(cfg_path, cfg)
    proc = _run(
        [
            "collect",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(now),
        ]
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    out = _out(proc)
    assert out["ok"] is False and "busd" in out["failed_probes"]
    lines = [
        json.loads(ln)
        for ln in (root / "bus/monitor/samples/2026-12-20.jsonl")
        .read_text()
        .splitlines()
        if ln.strip()
    ]
    busd = next(s for s in lines if s["service"] == "busd")
    assert busd["probe_ok"] is False and busd.get("error")
    hb = json.loads((root / "bus/monitor/collector-heartbeat.json").read_text())
    assert hb["consecutive_errors"] == 1 and hb["last_exit"] == 1


def test_collect_config_invalid_and_runtime_root_missing_exit_2(tmp_path):
    root, cfg_path, _ = _make_runtime(tmp_path)
    proc = _run(
        [
            "collect",
            "--runtime-root",
            str(root),
            "--config",
            str(tmp_path / "missing.json"),
            "--now",
            "2026-12-20T12:00:00Z",
        ]
    )
    assert proc.returncode == 2
    bad = tmp_path / "bad.json"
    bad.write_text("{bad", encoding="utf-8")
    proc2 = _run(
        [
            "collect",
            "--runtime-root",
            str(root),
            "--config",
            str(bad),
            "--now",
            "2026-12-20T12:00:00Z",
        ]
    )
    assert proc2.returncode == 2
    proc3 = _run(
        [
            "collect",
            "--runtime-root",
            str(tmp_path / "nope"),
            "--now",
            "2026-12-20T12:00:00Z",
        ]
    )
    assert proc3.returncode == 2
    # external URL rejected (no external network)
    cfg = json.loads(cfg_path.read_text())
    cfg["probes"]["busd"] = {
        "enabled": True,
        "url": "https://example.com/v1/health",
        "timeout_s": 1,
    }
    _write_json(cfg_path, cfg)
    proc4 = _run(
        [
            "collect",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            "2026-12-20T12:00:00Z",
        ]
    )
    assert proc4.returncode == 2


def test_runtime_root_requires_git_repo_and_bus_dir(tmp_path):
    # not a git repo
    notgit = tmp_path / "notgit"
    notgit.mkdir()
    proc = _run(
        [
            "blind-check",
            "--runtime-root",
            str(notgit),
            "--config",
            str(tmp_path / "cfg.json"),
            "--now",
            _iso(NOW),
        ]
    )
    assert proc.returncode == 2
    # git repo but missing bus/
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    proc2 = _run(
        [
            "blind-check",
            "--runtime-root",
            str(repo),
            "--config",
            str(tmp_path / "cfg.json"),
            "--now",
            _iso(NOW),
        ]
    )
    assert proc2.returncode == 2


def test_inbox_strict_send_asserts_queues_routes_no_auto_create(tmp_path):
    root = tmp_path / "runtime"
    (root / "bus/inbox/config").mkdir(parents=True)
    _write_json(root / "bus/inbox/config/routes.json", {"routes": {"ceo": ["__all__"]}})
    env = {
        **os.environ,
        "SOLOCORP_RUNTIME_ROOT": str(root),
        "SOLOCORP_INBOX_STRICT": "1",
    }
    # queues dir missing → exit 3 fail-closed, never auto-created
    p1 = subprocess.run(
        [sys.executable, str(INBOX), "send", "ceo", "architect", "subj", "body"],
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )
    assert p1.returncode == 3
    assert not (root / "bus/inbox/queues").exists()
    # with queues dir + valid route → success and message id
    (root / "bus/inbox/queues").mkdir(parents=True)
    p2 = subprocess.run(
        [sys.executable, str(INBOX), "send", "ceo", "architect", "subj", "body"],
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )
    assert p2.returncode == 0, p2.stdout + p2.stderr
    assert "msg-" in p2.stdout
    # unknown target profile → exit 3 fail-closed
    p3 = subprocess.run(
        [sys.executable, str(INBOX), "send", "ceo", "sre", "subj", "body"],
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )
    assert p3.returncode == 3


# ── D1 decision table / evaluator ───────────────────────────────────────


NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def _eval(root, cfg_path, now=NOW):
    return _run(
        [
            "evaluate",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(now),
        ]
    )


def _setup_heartbeat(root, now=NOW):
    _write_heartbeat(
        root / "bus/monitor/blindcheck-heartbeat.json", _iso(now - timedelta(minutes=1))
    )


def test_evaluate_d1_single_vs_consecutive_availability(tmp_path):
    # single probe failure → minor (no delivery); consecutive 2 → critical (delivered)
    root, cfg_path, _ = _make_runtime(tmp_path, baselines={"queue.pending": 10})
    _setup_heartbeat(root)
    _write_sample(
        root,
        _iso(NOW - timedelta(minutes=10)),
        "busd",
        probe_ok=True,
        metrics={"queue_pending": 10},
    )
    _write_sample(
        root, _iso(NOW - timedelta(minutes=5)), "busd", probe_ok=False, metrics={}
    )
    proc = _eval(root, cfg_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    evs = _events(root)
    opened = [e for e in evs if e["event"] == "opened"]
    assert (
        len(opened) == 1
        and opened[0]["level"] == "minor"
        and opened[0]["sop05"] == "LOW"
    )
    assert opened[0]["delivered_to"] == [] and opened[0]["message_id"] is None

    # consecutive false (second sample false) → critical D1-4
    root2, cfg2, _ = _make_runtime(tmp_path / "r2", baselines={"queue.pending": 10})
    _setup_heartbeat(root2)
    _write_sample(
        root2, _iso(NOW - timedelta(minutes=10)), "busd", probe_ok=False, metrics={}
    )
    _write_sample(
        root2, _iso(NOW - timedelta(minutes=5)), "busd", probe_ok=False, metrics={}
    )
    proc2 = _eval(root2, cfg2)
    assert proc2.returncode == 0, proc2.stdout + proc2.stderr
    ev2 = [e for e in _events(root2) if e["event"] == "opened"]
    assert ev2 and ev2[0]["level"] == "critical" and ev2[0]["sop05"] == "CRIT"
    assert ev2[0]["delivered_to"] == ["__human__", "ceo", "architect"]
    assert ev2[0]["message_id"]


def test_evaluate_relative_band_sustain_and_escalation(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 100}
    )
    t1 = NOW
    _setup_heartbeat(root, t1)
    _write_sample(
        root, _iso(t1 - timedelta(minutes=15)), "busd", metrics={"queue_pending": 140}
    )
    p1 = _eval(root, cfg_path, t1)
    assert p1.returncode == 0, p1.stdout + p1.stderr
    opened = _events_named(root, "opened")
    assert len(opened) == 1 and opened[0]["metric"] == "queue.pending"
    assert opened[0]["level"] == "needs_fix" and opened[0]["sop05"] == "MED"
    alert_id = opened[0]["alert_id"]

    # second window: 220 vs 100 = +120% → D1-3 crisis immediate → escalated same alert
    t2 = t1 + timedelta(minutes=40)
    _setup_heartbeat(root, t2)
    _write_sample(
        root, _iso(t2 - timedelta(minutes=15)), "busd", metrics={"queue_pending": 220}
    )
    p2 = _eval(root, cfg_path, t2)
    assert p2.returncode == 0, p2.stdout + p2.stderr
    esc = _events_named(root, "escalated")
    assert len(esc) == 1 and esc[0]["alert_id"] == alert_id
    assert (
        esc[0]["from_level"] == "needs_fix"
        and esc[0]["to_level"] == "crisis"
        and esc[0]["reason"] == "level-up"
    )
    assert len(_events_named(root, "opened")) == 1


def test_evaluate_sustained_two_windows_goes_major_d1_2(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 100}
    )
    _setup_heartbeat(root)
    # previous window [11:00,11:30) median 140, current [11:30,12:00) median 140
    _write_sample(root, "2026-12-20T11:10:00Z", "busd", metrics={"queue_pending": 140})
    _write_sample(root, "2026-12-20T11:20:00Z", "busd", metrics={"queue_pending": 140})
    _write_sample(root, "2026-12-20T11:40:00Z", "busd", metrics={"queue_pending": 140})
    _write_sample(root, "2026-12-20T11:50:00Z", "busd", metrics={"queue_pending": 140})
    proc = _eval(root, cfg_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    opened = _events_named(root, "opened")
    assert opened and opened[0]["level"] == "major" and opened[0]["sop05"] == "HIGH"
    assert opened[0]["snapshot"]["band"] == "D1-2"
    assert opened[0]["snapshot"]["sustain_count"] == 2


def test_evaluate_cost_cap_bands_precedence_over_relative(tmp_path):
    # cap 400, baseline 100: value 360 = 90% cap (would be +260% relative → crisis if relative won)
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["cost"], baselines={"cost.requests_daily": 100}
    )
    _setup_heartbeat(root)
    _write_sample(
        root, _iso(NOW - timedelta(minutes=5)), "cost", metrics={"requests_daily": 360}
    )
    proc = _eval(root, cfg_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    opened = _events_named(root, "opened")
    assert opened and opened[0]["metric"] == "cost.requests_daily"
    assert opened[0]["level"] == "needs_fix"  # cap ≥80% wins precedence

    root2, cfg2, _ = _make_runtime(
        tmp_path / "r2", services=["cost"], baselines={"cost.requests_daily": 100}
    )
    _setup_heartbeat(root2)
    _write_sample(
        root2, _iso(NOW - timedelta(minutes=5)), "cost", metrics={"requests_daily": 400}
    )
    proc2 = _eval(root2, cfg2)
    assert proc2.returncode == 0
    op2 = _events_named(root2, "opened")
    assert op2 and op2[0]["level"] == "critical" and op2[0]["sop05"] == "CRIT"
    assert op2[0]["snapshot"]["band"] == "hard"

    root3, cfg3, _ = _make_runtime(
        tmp_path / "r3", services=["cost"], baselines={"cost.requests_daily": 100}
    )
    _setup_heartbeat(root3)
    _write_sample(
        root3, _iso(NOW - timedelta(minutes=5)), "cost", metrics={"requests_daily": 200}
    )
    proc3 = _eval(root3, cfg3)
    assert proc3.returncode == 0
    op3 = _events_named(root3, "opened")
    assert op3 and op3[0]["level"] == "minor" and op3[0]["delivered_to"] == []


def test_evaluate_hard_signals_queue_dead_disk_scheduler_pins(tmp_path):
    # queue dead ≥1 → critical D1-4
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    _setup_heartbeat(root)
    _write_sample(
        root,
        _iso(NOW - timedelta(minutes=5)),
        "busd",
        metrics={"queue_pending": 10, "queue_dead": 1},
    )
    _eval(root, cfg_path)
    op = _events_named(root, "opened")
    assert (
        op and op[0]["metric"] == "queue.failed_dead" and op[0]["level"] == "critical"
    )

    # disk free <10 → critical; freshness exit !=0 → needs_fix
    root2, cfg2, _ = _make_runtime(
        tmp_path / "r2", services=["repo"], baselines={"queue.pending": 10}
    )
    _setup_heartbeat(root2)
    _write_sample(
        root2,
        _iso(NOW - timedelta(minutes=5)),
        "repo",
        metrics={
            "disk_free_pct": 5.0,
            "freshness_exit": 1,
            "dirty_count": 0,
            "head_sha": "a" * 40,
        },
    )
    _eval(root2, cfg2)
    evs = _events_named(root2, "opened")
    metrics = {e["metric"]: e["level"] for e in evs}
    assert metrics.get("res.disk_free_pct") == "critical"
    assert metrics.get("sec.integrity_pins") == "needs_fix"

    # scheduler stale > 60m → critical
    root3, cfg3, _ = _make_runtime(
        tmp_path / "r3", services=["loop_runner"], baselines={"queue.pending": 10}
    )
    _setup_heartbeat(root3)
    _write_sample(
        root3,
        _iso(NOW - timedelta(minutes=5)),
        "loop_runner",
        metrics={"scheduler_present": True, "scheduler_age_seconds": 4000},
    )
    _eval(root3, cfg3)
    op3 = _events_named(root3, "opened")
    assert (
        op3 and op3[0]["metric"] == "work.loop_health" and op3[0]["level"] == "critical"
    )


def test_evaluate_dedupe_renotify_30m_and_resolve(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    t0 = NOW
    _setup_heartbeat(root, t0)
    _write_sample(
        root,
        _iso(t0 - timedelta(minutes=5)),
        "busd",
        metrics={"queue_pending": 10, "queue_dead": 1},
    )
    assert _eval(root, cfg_path, t0).returncode == 0
    opened = _events_named(root, "opened")
    assert len(opened) == 1 and opened[0]["level"] == "critical"
    alert_id = opened[0]["alert_id"]

    # +5 min, condition still true (hard) → no duplicate opened, no renotify yet
    t1 = t0 + timedelta(minutes=5)
    _setup_heartbeat(root, t1)
    _write_sample(
        root,
        _iso(t1 - timedelta(minutes=5)),
        "busd",
        metrics={"queue_pending": 10, "queue_dead": 1},
    )
    assert _eval(root, cfg_path, t1).returncode == 0
    assert len(_events_named(root, "opened")) == 1
    assert len(_events_named(root, "renotified")) == 0

    # +31 min → renotify once (same alert id)
    t2 = t0 + timedelta(minutes=31)
    _setup_heartbeat(root, t2)
    _write_sample(
        root,
        _iso(t2 - timedelta(minutes=5)),
        "busd",
        metrics={"queue_pending": 10, "queue_dead": 1},
    )
    assert _eval(root, cfg_path, t2).returncode == 0
    ren = _events_named(root, "renotified")
    assert len(ren) == 1 and ren[0]["alert_id"] == alert_id
    assert ren[0]["message_id"]

    # condition back in band → auto resolved
    t3 = t2 + timedelta(minutes=5)
    _setup_heartbeat(root, t3)
    _write_sample(
        root,
        _iso(t3 - timedelta(minutes=5)),
        "busd",
        metrics={"queue_pending": 10, "queue_dead": 0},
    )
    assert _eval(root, cfg_path, t3).returncode == 0
    res = _events_named(root, "resolved")
    assert (
        res and res[0]["alert_id"] == alert_id and res[0]["actor_role"] == "evaluator"
    )
    # alert-state cache rebuilt
    state = json.loads((root / "bus/monitor/alert-state.json").read_text())
    assert state["active_count"] == 0
    # evidence snapshot + sha sidecar written
    ev_path = root / "bus/evidence/sdlc-loop/phase5/alerts" / f"{alert_id}.json"
    assert ev_path.is_file() and (ev_path.with_suffix(".sha256")).is_file()


def test_evaluate_flapping_reattaches_same_alert_without_new_opened(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    t0 = NOW
    _setup_heartbeat(root, t0)
    _write_sample(
        root, _iso(t0 - timedelta(minutes=5)), "busd", metrics={"queue_dead": 1}
    )
    _eval(root, cfg_path, t0)
    opened = _events_named(root, "opened")
    assert len(opened) == 1
    alert_id = opened[0]["alert_id"]

    t1 = t0 + timedelta(minutes=5)
    _setup_heartbeat(root, t1)
    _write_sample(
        root, _iso(t1 - timedelta(minutes=5)), "busd", metrics={"queue_dead": 0}
    )
    _eval(root, cfg_path, t1)
    assert len(_events_named(root, "resolved")) == 1

    # re-trigger within 30 min of resolve → reattach via escalated (no new opened)
    t2 = t1 + timedelta(minutes=5)
    _setup_heartbeat(root, t2)
    _write_sample(
        root, _iso(t2 - timedelta(minutes=5)), "busd", metrics={"queue_dead": 1}
    )
    _eval(root, cfg_path, t2)
    assert len(_events_named(root, "opened")) == 1
    esc = _events_named(root, "escalated")
    assert any(
        e["alert_id"] == alert_id and e["reason"] == "flapping-reattach" for e in esc
    )


def test_evaluate_auto_resolve_then_new_occurrence_after_cooldown_opens_new(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    t0 = NOW
    _setup_heartbeat(root, t0)
    _write_sample(
        root, _iso(t0 - timedelta(minutes=5)), "busd", metrics={"queue_dead": 1}
    )
    _eval(root, cfg_path, t0)
    t1 = t0 + timedelta(minutes=5)
    _setup_heartbeat(root, t1)
    _write_sample(
        root, _iso(t1 - timedelta(minutes=5)), "busd", metrics={"queue_dead": 0}
    )
    _eval(root, cfg_path, t1)
    # after cooldown >30m and fresh trigger
    t2 = t1 + timedelta(minutes=40)
    _setup_heartbeat(root, t2)
    _write_sample(
        root, _iso(t2 - timedelta(minutes=5)), "busd", metrics={"queue_dead": 1}
    )
    _eval(root, cfg_path, t2)
    assert len(_events_named(root, "opened")) == 2


def test_evaluate_config_missing_and_baseline_missing_exit_2(tmp_path):
    root, cfg_path, _ = _make_runtime(tmp_path)
    # config missing
    proc = _run(
        [
            "evaluate",
            "--runtime-root",
            str(root),
            "--config",
            str(tmp_path / "missing.json"),
            "--now",
            _iso(NOW),
        ]
    )
    assert proc.returncode == 2
    assert any(
        e["metric"] == "monitor.config_invalid" for e in _events_named(root, "opened")
    )
    # baseline missing
    root2, cfg2, _ = _make_runtime(tmp_path / "r2")
    proc2 = _run(
        [
            "evaluate",
            "--runtime-root",
            str(root2),
            "--config",
            str(cfg2),
            "--now",
            _iso(NOW),
        ]
    )
    assert proc2.returncode == 2
    assert any(
        e["metric"] == "monitor.no_baseline" for e in _events_named(root2, "opened")
    )
    # bad schema
    root3, cfg3, _ = _make_runtime(tmp_path / "r3")
    bad = json.loads(cfg3.read_text())
    bad["schema_version"] = 9
    _write_json(cfg3, bad)
    proc3 = _run(
        [
            "evaluate",
            "--runtime-root",
            str(root3),
            "--config",
            str(cfg3),
            "--now",
            _iso(NOW),
        ]
    )
    assert proc3.returncode == 2


def test_evaluate_config_invalid_event_delivery_fail_closed_no_auto_create(tmp_path):
    root, cfg_path, _ = _make_runtime(tmp_path)
    # remove queues dir: delivery assertion must fail, not recreate it
    import shutil

    shutil.rmtree(root / "bus/inbox/queues")
    proc = _run(
        [
            "evaluate",
            "--runtime-root",
            str(root),
            "--config",
            str(tmp_path / "missing.json"),
            "--now",
            _iso(NOW),
        ]
    )
    assert proc.returncode == 2
    assert not (root / "bus/inbox/queues").exists()
    assert any(e["metric"] == "monitor.config_invalid" for e in _events(root))
    assert any(e["event"] == "delivery_failed" for e in _events(root))


def test_evaluate_delivery_failure_exit_3_then_retry_success(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    _setup_heartbeat(root)
    _write_sample(
        root, _iso(NOW - timedelta(minutes=5)), "busd", metrics={"queue_dead": 1}
    )
    import shutil

    shutil.rmtree(root / "bus/inbox/queues")
    proc = _eval(root, cfg_path)
    assert proc.returncode == 3, proc.stdout + proc.stderr
    opened = _events_named(root, "opened")
    assert len(opened) == 1  # opened recorded even though delivery failed
    df = _events_named(root, "delivery_failed")
    assert df and df[0]["alert_id"] == opened[0]["alert_id"]
    assert not (root / "bus/inbox/queues").exists()  # no auto-create

    # restore queues: next evaluate retries pending delivery and succeeds
    (root / "bus/inbox/queues").mkdir(parents=True)
    proc2 = _eval(root, cfg_path)
    assert proc2.returncode == 0, proc2.stdout + proc2.stderr
    ren = _events_named(root, "renotified")
    assert ren and ren[-1].get("retry") is True and ren[-1]["message_id"]


def test_evaluate_blindcheck_heartbeat_stale_opens_critical(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    # no blindcheck heartbeat file
    _write_sample(
        root, _iso(NOW - timedelta(minutes=5)), "busd", metrics={"queue_pending": 10}
    )
    proc = _eval(root, cfg_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    op = _events_named(root, "opened", "monitor.blindcheck_dead")
    assert op and op[0]["level"] == "critical" and op[0]["sop05"] == "CRIT"


def test_ack_resolve_role_allowlist_and_event_sourcing(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    _setup_heartbeat(root)
    _write_sample(
        root, _iso(NOW - timedelta(minutes=5)), "busd", metrics={"queue_dead": 1}
    )
    _eval(root, cfg_path)
    alert_id = _events_named(root, "opened")[0]["alert_id"]

    # invalid role → exit 2, no event
    bad = _run(
        [
            "ack",
            alert_id,
            "--role",
            "nobody",
            "--note",
            "x",
            "--runtime-root",
            str(root),
            "--now",
            _iso(NOW),
        ]
    )
    assert bad.returncode == 2
    assert not _events_named(root, "acked")

    ok = _run(
        [
            "ack",
            alert_id,
            "--role",
            "architect",
            "--actor",
            "architect-songsak",
            "--note",
            "investigating",
            "--runtime-root",
            str(root),
            "--now",
            _iso(NOW),
        ]
    )
    assert ok.returncode == 0, ok.stdout + ok.stderr
    acked = _events_named(root, "acked")
    assert (
        acked
        and acked[0]["actor_role"] == "architect"
        and acked[0]["actor"] == "architect-songsak"
    )

    # resolve requires note (argparse fails exit 2)
    no_note = _run(
        [
            "resolve",
            alert_id,
            "--role",
            "architect",
            "--runtime-root",
            str(root),
            "--now",
            _iso(NOW),
        ]
    )
    assert no_note.returncode == 2
    empty_note = _run(
        [
            "resolve",
            alert_id,
            "--role",
            "architect",
            "--note",
            "  ",
            "--runtime-root",
            str(root),
            "--now",
            _iso(NOW),
        ]
    )
    assert empty_note.returncode == 2
    res = _run(
        [
            "resolve",
            alert_id,
            "--role",
            "ceo",
            "--note",
            "fixed",
            "--runtime-root",
            str(root),
            "--now",
            _iso(NOW),
        ]
    )
    assert res.returncode == 0
    resolved = _events_named(root, "resolved")
    assert (
        resolved
        and resolved[0]["actor_role"] == "ceo"
        and resolved[0]["note"] == "fixed"
    )
    # resolving again (no active alert) → exit 2
    again = _run(
        [
            "resolve",
            alert_id,
            "--role",
            "ceo",
            "--note",
            "x",
            "--runtime-root",
            str(root),
            "--now",
            _iso(NOW),
        ]
    )
    assert again.returncode == 2


def test_ack_unknown_alert_exit_2(tmp_path):
    root, cfg_path, _ = _make_runtime(tmp_path)
    proc = _run(
        [
            "ack",
            "ALERT-20261220-99",
            "--role",
            "ceo",
            "--runtime-root",
            str(root),
            "--now",
            _iso(NOW),
        ]
    )
    assert proc.returncode == 2


def test_record_threshold_change_requires_cto_and_ceo(tmp_path):
    root, _, _ = _make_runtime(tmp_path)
    base = [
        "record-threshold-change",
        "--runtime-root",
        str(root),
        "--now",
        _iso(NOW),
        "--old-sha256",
        "a" * 64,
        "--new-sha256",
        "b" * 64,
        "--changed-keys",
        "thresholds.deviation_needs_fix_pct",
        "--reason",
        "calibrate",
        "--pr",
        "999",
        "--baseline-impact",
        "none",
    ]
    bad = _run([*base, "--approvers", "architect"])
    assert bad.returncode == 2
    bad2 = _run([*base, "--approvers", "ceo,coo"])
    assert bad2.returncode == 2
    ok = _run([*base, "--approvers", "architect,ceo"])
    assert ok.returncode == 0, ok.stdout + ok.stderr
    log = root / "bus/evidence/sdlc-loop/phase5/threshold-changes.jsonl"
    entry = json.loads(log.read_text().splitlines()[0])
    assert (
        entry["approvers"] == ["architect", "ceo"] and entry["old_sha256"] == "a" * 64
    )
    assert entry["pr"] == 999 and entry["changed_keys"] == [
        "thresholds.deviation_needs_fix_pct"
    ]


# ── blind-check ─────────────────────────────────────────────────────────


def _make_blind_fixture(tmp_path, t0: datetime):
    root, cfg_path, cfg = _make_runtime(tmp_path, services=["busd", "app"])
    for svc in ("busd", "app"):
        _write_sample(root, _iso(t0), svc, probe_ok=True, metrics={})
    _write_heartbeat(root / "bus/monitor/collector-heartbeat.json", _iso(t0))
    return root, cfg_path


def test_blind_check_ok_then_stale_within_10_to_15_min(tmp_path):
    t0 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    root, cfg_path = _make_blind_fixture(tmp_path, t0)
    # t0 + 9 min → still fresh (<10 min) → exit 0
    p0 = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=9)),
        ]
    )
    assert p0.returncode == 0, p0.stdout + p0.stderr
    assert _out(p0)["blind"] is False
    hb = json.loads((root / "bus/monitor/blindcheck-heartbeat.json").read_text())
    assert hb["last_result"] == "ok"

    # t0 + 11 min → stale > 10 min → blind alert critical delivered, exit 1 (≤10-15 min negative test)
    p1 = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=11)),
        ]
    )
    assert p1.returncode == 1, p1.stdout + p1.stderr
    out = _out(p1)
    assert out["blind"] is True and any(
        "sample_stale" in r or "heartbeat_stale" in r for r in out["reasons"]
    )
    op = _events_named(root, "opened", "monitor.blind")
    assert op and op[0]["level"] == "critical" and op[0]["sop05"] == "CRIT"
    assert op[0]["delivered_to"] == ["__human__", "ceo", "architect"]
    hb2 = json.loads((root / "bus/monitor/blindcheck-heartbeat.json").read_text())
    assert hb2["last_result"] == "blind"


def test_blind_check_collector_error_runs_trigger(tmp_path):
    t0 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    root, cfg_path, _ = _make_runtime(tmp_path, services=["busd"])
    _write_sample(root, _iso(t0), "busd", probe_ok=True, metrics={})
    _write_heartbeat(
        root / "bus/monitor/collector-heartbeat.json",
        _iso(t0),
        consecutive_errors=3,
        last_exit=1,
    )
    p = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=1)),
        ]
    )
    assert p.returncode == 1
    assert any("collector_errors:3" in r for r in _out(p)["reasons"])


def test_blind_check_missing_heartbeat_and_delivery_fail_exit_3(tmp_path):
    t0 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    root, cfg_path, _ = _make_runtime(tmp_path, services=["busd"])
    _write_sample(root, _iso(t0), "busd", probe_ok=True, metrics={})
    import shutil

    shutil.rmtree(root / "bus/inbox/queues")
    p = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=1)),
        ]
    )
    assert p.returncode == 3, p.stdout + p.stderr
    assert not (root / "bus/inbox/queues").exists()
    assert _events_named(root, "opened", "monitor.blind")
    assert _events_named(root, "delivery_failed", "monitor.blind")


def test_blind_check_resolves_when_fresh(tmp_path):
    t0 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    root, cfg_path = _make_blind_fixture(tmp_path, t0)
    p1 = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=11)),
        ]
    )
    assert p1.returncode == 1
    # fresh samples + heartbeat restored
    for svc in ("busd", "app"):
        _write_sample(
            root, _iso(t0 + timedelta(minutes=12)), svc, probe_ok=True, metrics={}
        )
    _write_heartbeat(
        root / "bus/monitor/collector-heartbeat.json", _iso(t0 + timedelta(minutes=12))
    )
    # first fresh run: 1/2 consecutive fresh checks → still open (fail-closed)
    p2 = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=13)),
        ]
    )
    assert p2.returncode == 0, p2.stdout + p2.stderr
    assert _out(p2)["action"].startswith("pending-resolve:")
    assert not _events_named(root, "resolved", "monitor.blind")
    # second fresh run: 2/2 → resolved, note records the open duration
    for svc in ("busd", "app"):
        _write_sample(
            root, _iso(t0 + timedelta(minutes=17)), svc, probe_ok=True, metrics={}
        )
    _write_heartbeat(
        root / "bus/monitor/collector-heartbeat.json", _iso(t0 + timedelta(minutes=17))
    )
    p3 = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=18)),
        ]
    )
    assert p3.returncode == 0, p3.stdout + p3.stderr
    assert _out(p3)["action"].startswith("resolved:")
    resolved = _events_named(root, "resolved", "monitor.blind")
    assert resolved
    assert "2 consecutive fresh checks" in resolved[-1]["note"]
    assert "since 2026-12-20T12:11:00Z" in resolved[-1]["note"]


def test_blind_check_resolve_intervals_configurable(tmp_path):
    """blind_resolve_intervals=1 → resolve on the first fresh run (knob is wired)"""
    t0 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    root, cfg_path, _ = _make_runtime(
        tmp_path,
        services=["busd", "app"],
        config_edit=lambda c: c["collection"].update({"blind_resolve_intervals": 1}),
    )
    for svc in ("busd", "app"):
        _write_sample(root, _iso(t0), svc, probe_ok=True, metrics={})
    _write_heartbeat(root / "bus/monitor/collector-heartbeat.json", _iso(t0))
    p1 = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=11)),
        ]
    )
    assert p1.returncode == 1
    for svc in ("busd", "app"):
        _write_sample(
            root, _iso(t0 + timedelta(minutes=12)), svc, probe_ok=True, metrics={}
        )
    _write_heartbeat(
        root / "bus/monitor/collector-heartbeat.json", _iso(t0 + timedelta(minutes=12))
    )
    p2 = _run(
        [
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(t0 + timedelta(minutes=13)),
        ]
    )
    assert p2.returncode == 0, p2.stdout + p2.stderr
    assert _out(p2)["action"].startswith("resolved:")
    assert _events_named(root, "resolved", "monitor.blind")


# ── COO C1/C2 regression tests ──────────────────────────────────────────


def _queue_line_count(root: Path) -> int:
    total = 0
    qdir = root / "bus/inbox/queues"
    if qdir.is_dir():
        for p in qdir.glob("*.jsonl"):
            total += len(
                [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
            )
    return total


def test_c1_no_baseline_system_alert_is_deduped_no_storm(tmp_path):
    root, cfg_path, _ = _make_runtime(tmp_path, services=["busd"])
    _setup_heartbeat(root)
    # first evaluate with empty baselines → 1 opened + delivered
    p1 = _eval(root, cfg_path, NOW)
    assert p1.returncode == 2
    opened = _events_named(root, "opened", "monitor.no_baseline")
    assert len(opened) == 1
    assert opened[0]["delivered_to"] == ["__human__", "ceo", "architect"]
    # count inbox messages for one delivery (each recipient gets 1 message)
    q1 = _queue_line_count(root)
    assert q1 >= 3

    # second consecutive evaluate within renotify window → no new opened, no delivery
    p2 = _eval(root, cfg_path, NOW + timedelta(minutes=5))
    assert p2.returncode == 2
    assert len(_events_named(root, "opened", "monitor.no_baseline")) == 1
    assert len(_events_named(root, "renotified", "monitor.no_baseline")) == 0
    assert _queue_line_count(root) == q1
    # replay: still exactly one active alert, same alert id
    assert [
        e["alert_id"] for e in _events_named(root, "opened", "monitor.no_baseline")
    ] == [opened[0]["alert_id"]]

    # after renotify window (>30m) → renotify only (same alert id), still no new opened
    p3 = _eval(root, cfg_path, NOW + timedelta(minutes=31))
    assert p3.returncode == 2
    assert len(_events_named(root, "opened", "monitor.no_baseline")) == 1
    ren = _events_named(root, "renotified", "monitor.no_baseline")
    assert len(ren) == 1 and ren[0]["alert_id"] == opened[0]["alert_id"]
    assert _queue_line_count(root) > q1


def test_c1_system_alert_resolves_when_baseline_appears(tmp_path):
    root, cfg_path, cfg = _make_runtime(tmp_path, services=["busd"])
    _setup_heartbeat(root)
    assert _eval(root, cfg_path, NOW).returncode == 2
    assert len(_events_named(root, "opened", "monitor.no_baseline")) == 1
    cfg["baselines"] = {"queue.pending": 10}
    _write_json(cfg_path, cfg)
    p = _eval(root, cfg_path, NOW + timedelta(minutes=5))
    assert p.returncode == 0, p.stdout + p.stderr
    res = _events_named(root, "resolved", "monitor.no_baseline")
    assert res and res[0]["actor_role"] == "evaluator"
    # once resolved, absent baseline later opens again (condition changed)
    cfg["baselines"] = {}
    _write_json(cfg_path, cfg)
    assert _eval(root, cfg_path, NOW + timedelta(minutes=6)).returncode == 2
    assert len(_events_named(root, "opened", "monitor.no_baseline")) == 2


def test_c2_alert_id_allocation_atomic_across_threads(tmp_path):
    import importlib.util
    from concurrent.futures import ThreadPoolExecutor

    root, cfg_path, cfg = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    spec = importlib.util.spec_from_file_location("ops_monitor_mod_c2", OPS)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)

    def open_one(i: int):
        return mod._open_alert_atomic(
            root,
            cfg,
            ts=_iso(NOW),
            service="busd",
            metric=f"test.concurrent.{i}",
            level="needs_fix",
            sop05="MED",
            snapshot={
                "value": i,
                "baseline": 0,
                "deviation_pct": None,
                "band": "D1-1",
                "sustain_count": 1,
                "window_start": _iso(NOW),
            },
            note="thread test",
            recipients=[],
            subject="s",
            body_builder=lambda aid, i=i: f"alert_id={aid} i={i}",
        )

    with ThreadPoolExecutor(max_workers=12) as ex:
        results = list(ex.map(open_one, range(24)))
    ids = [r[0] for r in results]
    assert len(ids) == len(set(ids)) == 24
    opened = _events_named(root, "opened")
    assert len(opened) == 24
    assert {e["alert_id"] for e in opened} == set(ids)
    fold = mod._fold_alerts(mod._read_events(root))
    assert len(fold) == 24


def test_c2_alert_id_unique_across_concurrent_evaluate_and_blind_check(tmp_path):
    root, cfg_path, _ = _make_runtime(
        tmp_path, services=["busd"], baselines={"queue.pending": 10}
    )
    now = NOW
    _write_sample(
        root,
        _iso(now - timedelta(minutes=15)),
        "busd",
        probe_ok=True,
        metrics={"queue_dead": 1},
    )
    _write_heartbeat(
        root / "bus/monitor/blindcheck-heartbeat.json", _iso(now - timedelta(minutes=1))
    )
    env = {**os.environ, "SOLOCORP_RUNTIME_ROOT": str(root)}
    base = [sys.executable, str(OPS)]
    ev = subprocess.Popen(
        [
            *base,
            "evaluate",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(now),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    bc = subprocess.Popen(
        [
            *base,
            "blind-check",
            "--runtime-root",
            str(root),
            "--config",
            str(cfg_path),
            "--now",
            _iso(now),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    out_e, err_e = ev.communicate(timeout=90)
    out_b, err_b = bc.communicate(timeout=90)
    assert ev.returncode == 0, out_e + err_e
    assert bc.returncode == 1, out_b + err_b
    opened = _events_named(root, "opened")
    ids = [e["alert_id"] for e in opened]
    assert len(ids) == len(set(ids)), f"duplicate alert_id: {ids}"
    metrics = {e["metric"] for e in opened}
    assert "queue.failed_dead" in metrics and "monitor.blind" in metrics
    assert len(ids) >= 2
