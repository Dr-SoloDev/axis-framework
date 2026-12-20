"""Tests for scripts/baseline-report.py (Phase 5.2-prep — 7-day baseline / E1 artifact).

Hermetic: synthetic tmp_path runtime roots only (never the real runtime root),
fixed ``--now``, no network, no LLM, no skips.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "baseline-report.py"
START = "2026-12-21"
END = "2026-12-27"
DATES = [(date(2026, 12, 21) + timedelta(days=i)).isoformat() for i in range(7)]
NOW = "2026-12-28T06:00:00Z"
SERVICES = ["busd", "app", "mcp", "loop_runner", "repo", "cost"]
N = 4  # samples per service per day in fixtures (config expected = 4)
HEAD_SHA = "a" * 40


# ── fixture builders ───────────────────────────────────────────────────────


def _write_json(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _config() -> dict:
    return {
        "schema_version": 1,
        "services": list(SERVICES),
        "posture": {"app": "service", "mcp": "group"},
        "collection": {
            "interval_minutes": 5,
            "service_expected_samples_per_day": N,
            "app_expected_samples_per_day": N,
            "coverage_min_pct": 90,
            "blindcheck_stale_minutes": 15,
        },
        "thresholds": {
            "deviation_needs_fix_pct": 30,
            "deviation_crisis_pct": 50,
            "cost_caps": {
                "requests": 400,
                "warn_requests": 200,
                "output_tokens": 2000000,
                "cost_usd": 1.0,
            },
            "hard_signals": {
                "availability_fail_consecutive": 2,
                "queue_dead_min": 1,
                "disk_free_critical_pct": 10,
            },
        },
        "baselines": {},
    }


def _samples_for_day(day_idx: int, day: str) -> list[dict]:
    """Deterministic samples: busd queue_pending = 1..28, latency cycle 10/20/30/40,
    cost requests_daily daily totals 5,7,9,11,13,15,17 (running total per day)."""
    out: list[dict] = []
    cost_total = 2 * (day_idx + 1) + 3  # 5 .. 17
    for j in range(N):
        ts = f"{day}T00:{5 * j:02d}:00Z"
        seq = day_idx * N + j + 1  # 1..28
        lat = [10.0, 20.0, 30.0, 40.0][j]
        cost_val = cost_total - (N - 1 - j)  # running total: total-3 .. total
        out.append(
            {
                "schema_version": 1,
                "ts": ts,
                "service": "busd",
                "probe_ok": True,
                "latency_ms": lat,
                "metrics": {
                    "status": "ok",
                    "queue_pending": seq,
                    "queue_failed": 0,
                    "queue_dead": 0,
                    "facts_count": 279,
                    "routing_rules": 22,
                    "rules_in_sync": True,
                    "oldest_routed_age_seconds": None,
                    "uptime_seconds": 100 + seq,
                    "version": "0.6.2",
                    "status_code": 200,
                    "process_count": 1,
                    "rss_mb": 65.0,
                    "cpu_ticks_total": 100 + seq,
                },
                "collector": "test",
                "collector_version": "0.1.0",
            }
        )
        out.append(
            {
                "schema_version": 1,
                "ts": ts,
                "service": "app",
                "probe_ok": True,
                "latency_ms": 50.0,
                "metrics": {
                    "status": "ok",
                    "app_version": "0.1.0",
                    "provider_state": "unconfigured",
                    "registry_valid": True,
                    "modules_total": 12,
                    "modules_enabled": 3,
                    "modules_disabled": 9,
                    "modules_connected": 0,
                    "modules_error": 0,
                    "process_count": 1,
                    "rss_mb": 54.0,
                    "cpu_ticks_total": 50 + seq,
                    "status_code": 200,
                },
                "collector": "test",
                "collector_version": "0.1.0",
            }
        )
        out.append(
            {
                "schema_version": 1,
                "ts": ts,
                "service": "mcp",
                "probe_ok": True,
                "latency_ms": None,
                "metrics": {
                    "mcp_processes": 27,
                    "mcp_groups": 3,
                    "mcp_duplicates": 3,
                    "probe_scope": "process-only (test)",
                },
                "collector": "test",
                "collector_version": "0.1.0",
            }
        )
        out.append(
            {
                "schema_version": 1,
                "ts": ts,
                "service": "loop_runner",
                "probe_ok": True,
                "latency_ms": None,
                "metrics": {
                    "state_db_present": True,
                    "scheduler_present": True,
                    "scheduler_age_seconds": 100.0,
                    "loops_count": 12,
                    "loop_failures_total": 5,
                    "loop_failures_new": None,
                    "verdict_fail_count": 0,
                    "verdict_not_due_count": 10,
                    "watchdog_fail_lines_recent": 199,
                },
                "collector": "test",
                "collector_version": "0.1.0",
            }
        )
        out.append(
            {
                "schema_version": 1,
                "ts": ts,
                "service": "repo",
                "probe_ok": True,
                "latency_ms": None,
                "metrics": {
                    "head_sha": HEAD_SHA,
                    "dirty_count": 0,
                    "disk_free_pct": 87.0,
                    "freshness_exit": 0,
                    "freshness_script_present": True,
                    "ci_evidence_mode": "recorded-local-only",
                },
                "collector": "test",
                "collector_version": "0.1.0",
            }
        )
        out.append(
            {
                "schema_version": 1,
                "ts": ts,
                "service": "cost",
                "probe_ok": True,
                "latency_ms": None,
                "metrics": {
                    "ledger_present": True,
                    "requests_daily": cost_val,
                    "output_tokens_daily": cost_val * 100,
                    "cost_usd_daily": round(cost_val * 0.001, 3),
                    "failed_calls_daily": 0,
                    "quota_locked": False,
                    "quota_stale_file": False,
                    "quota_reason": "ok",
                    "quota_model": "test",
                },
                "collector": "test",
                "collector_version": "0.1.0",
            }
        )
    return out


def _daily_for_day(root: Path, day: str, blind_events: int = 0) -> dict:
    svc = {
        s: {
            "samples": N,
            "expected": N,
            "coverage_pct": 100.0,
            "coverage_ok": True,
            "probe_ok": N,
            "probe_failed": 0,
            "metrics": {},
        }
        for s in SERVICES
    }
    reasons = [f"blind_event:{blind_events}"] if blind_events else []
    return {
        "schema_version": 1,
        "date": day,
        "generated_at": "2026-12-28T05:00:00Z",
        "runtime_root": str(root),
        "services": svc,
        "coverage_min_pct": 90.0,
        "blind_events": blind_events,
        "blind_waiver": None,
        "blindcheck_heartbeat": {
            "present": True,
            "ts": f"{day}T23:55:00Z",
            "last_result": "ok",
            "age_seconds": 60.0,
            "stale_minutes": 15.0,
        },
        "valid": blind_events == 0,
        "day_valid": blind_events == 0,
        "invalid_reasons": reasons,
    }


def _b0_checklist_items() -> list[dict]:
    return [
        {
            "id": f"B0-{i}",
            "item": f"B0 item {i}",
            "status": "pass",
            "evidence": f"bus/evidence/2026-12-20/phase5/b0-{i}-evidence.md",
        }
        for i in range(1, 13)
    ]


def _make_env(
    tmp_path: Path, *, blind_by_day: dict | None = None, write_pin: bool = True
) -> dict:
    root = tmp_path / "runtime"
    out = tmp_path / "out"
    (root / "config").mkdir(parents=True)
    (root / "bus" / "monitor" / "samples").mkdir(parents=True)
    (root / "bus" / "monitor" / "daily").mkdir(parents=True)
    cfg_path = _write_json(root / "config" / "ops-monitor.json", _config())
    for i, day in enumerate(DATES):
        blind = (blind_by_day or {}).get(day, 0)
        lines = [json.dumps(s, ensure_ascii=False) for s in _samples_for_day(i, day)]
        (root / "bus" / "monitor" / "samples" / f"{day}.jsonl").write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )
        _write_json(
            root / "bus" / "monitor" / "daily" / f"{day}.json",
            _daily_for_day(root, day, blind),
        )
    b0_path = (
        root / "bus" / "evidence" / "sdlc-loop" / "phase5" / "phase5-b0-checklist.json"
    )
    _write_json(b0_path, _b0_checklist_items())
    pin = {
        "schema": "phase5-b0-12-day1-pin/1",
        "runtime_root": str(root),
        "runtime_commit": HEAD_SHA,
        "runner_commit": "f" * 40,
        "main_head_sha": "f" * 40,
        "config_sdlc_loop_sha256": "e" * 64,
        "config_ops_monitor_sha256": _sha256(cfg_path),
        "manifest_sha256": "d" * 64,
        "window_start": "2026-12-21T00:00:00Z",
        "window_end_exclusive": "2026-12-28T00:00:00Z",
        "pinned_at": "2026-12-20T06:41:02Z",
        "pinned_by": "sre",
    }
    pin_path = (
        root / "bus" / "evidence" / "2026-12-20" / "phase5" / "b0-12-day1-pin.json"
    )
    if write_pin:
        _write_json(pin_path, pin)
    return {
        "root": root,
        "out": out,
        "pin": pin_path,
        "pin_obj": pin,
        "b0": b0_path,
        "config_path": cfg_path,
    }


def _run(
    env: dict,
    *extra: str,
    start: str = START,
    end: str = END,
    now: str = NOW,
    out: Path | None = None,
):
    args = [
        sys.executable,
        str(SCRIPT),
        "--start-date",
        start,
        "--end-date",
        end,
        "--runtime-root",
        str(env["root"]),
        "--out-dir",
        str(out if out is not None else env["out"]),
        "--now",
        now,
        *extra,
    ]
    proc_env = dict(os.environ)
    proc_env.pop("SOLOCORP_RUNTIME_ROOT", None)
    return subprocess.run(
        args,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=90,
        env=proc_env,
    )


def _last_json(proc) -> dict:
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    assert lines, f"no stdout; rc={proc.returncode}; stderr={proc.stderr}"
    return json.loads(lines[-1])


def _artifact(env: dict) -> dict:
    path = env["out"] / "baseline-7d-2026-12-21--2026-12-27.json"
    assert path.is_file(), (
        f"artifact missing; out={list(env['out'].glob('*')) if env['out'].is_dir() else 'no out dir'}"
    )
    return json.loads(path.read_text(encoding="utf-8"))


def _entry(a: dict, metric: str):
    for e in a["baseline_B_table"]:
        if e["metric"] == metric:
            return e
    return None


def _unavail(a: dict, metric: str):
    for u in a["unavailable"]:
        if u.get("metric") == metric:
            return u
    return None


def _no_artifacts(out: Path) -> bool:
    if not out.exists():
        return True
    names = [p.name for p in out.iterdir()]
    return (
        not any(n.startswith("baseline-7d-") for n in names)
        and "SHA256SUMS.txt" not in names
    )


def _edit_daily(env: dict, day: str, mutator) -> None:
    path = env["root"] / "bus" / "monitor" / "daily" / f"{day}.json"
    obj = json.loads(path.read_text(encoding="utf-8"))
    mutator(obj)
    _write_json(path, obj)


def _edit_pin(env: dict, mutator) -> None:
    obj = dict(env["pin_obj"])
    mutator(obj)
    _write_json(env["pin"], obj)


def _rewrite_samples(env: dict, day: str, mutator) -> None:
    path = env["root"] / "bus" / "monitor" / "samples" / f"{day}.jsonl"
    lines = [
        json.loads(ln)
        for ln in path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    out = []
    for s in lines:
        r = mutator(s)
        if r is not None:
            out.append(r)
    path.write_text(
        "\n".join(json.dumps(s, ensure_ascii=False) for s in out) + "\n",
        encoding="utf-8",
    )


def _tree_snapshot(root: Path) -> dict[str, str]:
    snap = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            snap[str(p.relative_to(root))] = _sha256(p)
    return snap


# ── tests ──────────────────────────────────────────────────────────────────


def test_happy_path_artifact_fields_and_math(tmp_path):
    env = _make_env(tmp_path)
    proc = _run(env)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    payload = _last_json(proc)
    assert payload["ok"] is True and payload["days_valid"] == 7

    out = env["out"]
    json_path = out / "baseline-7d-2026-12-21--2026-12-27.json"
    md_path = out / "baseline-7d-2026-12-21--2026-12-27.md"
    sums_path = out / "SHA256SUMS.txt"
    assert json_path.is_file() and md_path.is_file() and sums_path.is_file()

    a = _artifact(env)
    assert a["schema"] == "phase5-baseline-7d/1"
    assert a["generated_at"] == NOW
    assert a["maker"] == "sre"
    assert a["window"]["start_date"] == "2026-12-21"
    assert a["window"]["end_date"] == "2026-12-27"
    assert a["window"]["start_utc"] == "2026-12-21T00:00:00Z"
    assert a["window"]["end_utc_exclusive"] == "2026-12-28T00:00:00Z"
    assert a["window"]["dates"] == DATES and a["window"]["days"] == 7

    # pin provenance (copy + sha)
    assert a["pin"]["sha256"] == _sha256(env["pin"])
    assert a["pin"]["runtime_commit"] == HEAD_SHA
    assert a["pin"]["config_ops_monitor_sha256"] == _sha256(env["config_path"])
    assert a["pin"]["pin_copy"]["pinned_by"] == "sre"
    assert a["config"]["matches_pin"] is True
    assert a["config"]["services"] == SERVICES
    # C1: top-level waivers[] contract (empty when none applied)
    assert a["waivers"] == []
    # C4: B0-1..B0-12 checklist required and recorded
    b0 = a["b0_checklist"]
    assert b0["count"] == 12 and b0["all_pass"] is True
    assert [it["id"] for it in b0["items"]] == [f"B0-{i}" for i in range(1, 13)]
    assert b0["sha256"] == _sha256(env["b0"])
    assert b0["path"] == str(env["b0"])
    # C4: MCP coverage note surfaces observed probe_scope
    assert a["mcp_coverage_note"]["observed_probe_scope"] == ["process-only (test)"]
    assert "axis-status" in a["mcp_coverage_note"]["note"]
    assert "partial" in a["mcp_coverage_note"]["note"]

    # coverage: 7 days × 6 services, all 100%
    assert len(a["coverage"]["per_day"]) == 7
    for rec in a["coverage"]["per_day"]:
        for svc in SERVICES:
            s = rec["services"][svc]
            assert (
                s["samples"] == N
                and s["expected"] == N
                and s["coverage_pct"] == 100.0
                and s["coverage_ok"] is True
            )
    assert a["coverage"]["availability"]["busd"]["probe_success_pct"] == 100.0
    assert a["coverage"]["availability"]["busd"]["samples"] == 28

    # level metric: queue_pending = 1..28 → median 14.5, p95 (nearest-rank) = 27
    q = _entry(a, "queue.pending")
    assert q["category"] == "level" and q["n"] == 28
    assert q["B"] == 14.5 and q["median"] == 14.5
    assert q["p95"] == 27.0 and q["min"] == 1.0 and q["max"] == 28.0

    # latency: 7×(10,20,30,40) → median 25, p95 40, p99 40
    lat = _entry(a, "perf.latency_p95.busd")
    assert lat["category"] == "latency" and lat["n"] == 28
    assert lat["B"] == 40.0 and lat["p95"] == 40.0 and lat["median"] == 25.0
    assert lat["p99"] == 40.0 and lat["min"] == 10.0 and lat["max"] == 40.0
    assert _entry(a, "perf.latency_p95.app")["B"] == 50.0

    # zero-baseline metrics: B = occurrences (0), not a median
    z = _entry(a, "repo.dirty_count")
    assert (
        z["category"] == "zero_baseline"
        and z["B"] == 0
        and z["occurrences"] == 0
        and z["n"] == 28
    )
    assert _entry(a, "queue.dead")["category"] == "zero_baseline"
    assert _entry(a, "repo.freshness_exit")["B"] == 0
    assert _entry(a, "app.modules_error")["B"] == 0

    # daily totals: cost requests_daily daily totals [5,7,9,11,13,15,17]
    c = _entry(a, "cost.requests_daily")
    assert c["category"] == "daily_total" and c["n"] == 7
    assert c["B"] == 11.0 and c["median"] == 11.0
    assert c["p95"] == 17.0 and c["max"] == 17.0 and c["min"] == 5.0
    assert c["daily_values"] == {
        "2026-12-21": 5.0,
        "2026-12-22": 7.0,
        "2026-12-23": 9.0,
        "2026-12-24": 11.0,
        "2026-12-25": 13.0,
        "2026-12-26": 15.0,
        "2026-12-27": 17.0,
    }

    # C2: evaluator-aligned cost ids (ops-monitor.py: cost.usd_daily, cost.failed_calls)
    cu = _entry(a, "cost.usd_daily")
    assert cu is not None and cu["source_key"] == "cost_usd_daily"
    assert cu["B"] == 0.011 and cu["n"] == 7
    cf = _entry(a, "cost.failed_calls")
    assert cf is not None and cf["source_key"] == "failed_calls_daily"
    assert cf["B"] == 0.0 and cf["n"] == 7
    assert _entry(a, "cost.cost_usd_daily") is None
    assert _entry(a, "cost.failed_calls_daily") is None
    assert cu["safe_to_copy_to_baselines"] is True
    assert _entry(a, "res.disk_free_pct")["safe_to_copy_to_baselines"] is False

    # C2: baseline keys whitelist (safe-to-copy only; no misattribution risk)
    bk = a["baseline_keys"]
    assert bk["schema"] == "phase5-baseline-keys/1"
    assert set(bk["safe_to_copy"].keys()) == {
        "queue.pending",
        "perf.latency_p95.busd",
        "perf.latency_p95.app",
        "cost.requests_daily",
        "cost.output_tokens_daily",
        "cost.usd_daily",
        "cost.failed_calls",
    }
    assert bk["safe_to_copy"]["queue.pending"] == 14.5
    assert bk["safe_to_copy"]["perf.latency_p95.busd"] == 40.0
    assert bk["safe_to_copy"]["cost.usd_daily"] == 0.011
    excluded = {e["metric"] for e in bk["excluded_from_baselines"]}
    for bad in (
        "res.disk_free_pct",
        "work.scheduler_age_seconds",
        "queue.failed",
        "res.rss_mb.busd",
    ):
        assert bad in excluded
        assert bad not in bk["safe_to_copy"]
    assert set(bk["composite_mapping"]) == {
        "queue.failed_dead",
        "work.loop_health",
        "health.availability.<svc>",
        "sec.auth_failures",
    }

    # M1: non-numeric sample fields are context only — not in unavailable
    assert _unavail(a, "busd.version") is None
    assert _unavail(a, "mcp.probe_scope") is None
    assert _unavail(a, "repo.head_sha") is None
    nn = a["non_numeric_fields"]
    assert nn["busd"]["version"]["kind"] == "string"
    assert nn["busd"]["version"]["distinct_values"] == ["0.6.2"]
    assert nn["mcp"]["probe_scope"]["kind"] == "string"
    assert nn["loop_runner"]["loop_failures_new"]["kind"] == "null"
    # unavailable is now only true metric candidates (6 static + 4 latency + 1 null-only catalog)
    assert {u["metric"] for u in a["unavailable"]} == {
        "sec.auth_failures",
        "health.error_rate",
        "sec.secret_scan",
        "sec.security_incident",
        "res.cpu_pct",
        "res.restart_count",
        "perf.latency_p95.mcp",
        "perf.latency_p95.loop_runner",
        "perf.latency_p95.repo",
        "perf.latency_p95.cost",
        "queue.oldest_routed_age",
    }

    # unavailable: static I-11 metrics + null-only + non-HTTP latencies — never counted as pass
    for m in (
        "sec.auth_failures",
        "health.error_rate",
        "sec.secret_scan",
        "sec.security_incident",
    ):
        u = _unavail(a, m)
        assert u is not None and u["counted_as_pass"] is False, m
    u_age = _unavail(a, "queue.oldest_routed_age")
    assert (
        u_age is not None
        and "null" in u_age["reason"]
        and u_age["counted_as_pass"] is False
    )
    assert _entry(a, "queue.oldest_routed_age") is None  # never zero-filled
    for svc in ("mcp", "loop_runner", "repo", "cost"):
        u = _unavail(a, f"perf.latency_p95.{svc}")
        assert u is not None and u["counted_as_pass"] is False
        assert _entry(a, f"perf.latency_p95.{svc}") is None

    # flags (bools not treated as numeric)
    assert a["flags"]["loop_runner"]["state_db_present"]["all_true"] is True
    assert a["flags"]["loop_runner"]["state_db_present"]["n"] == 28

    # proposed thresholds — proposal only
    p = a["proposed_thresholds_v1"]
    assert p["status"] == "proposal_only_not_active"
    pe = {e["metric"]: e for e in p["entries"]}
    # latency p95=40 → cap = ceil(40×1.5)=60, warn=30
    assert pe["perf.latency_p95.busd"]["cap_proposal"] == 60.0
    assert pe["perf.latency_p95.busd"]["warn_proposal"] == 30.0
    # queue.pending p95=27 → cap 40.5, warn 20.25
    assert (
        pe["queue.pending"]["cap_proposal"] == 40.5
        and pe["queue.pending"]["warn_proposal"] == 20.25
    )
    # zero-baseline metric: no relative cap
    assert (
        pe["repo.dirty_count"]["cap_proposal"] is None
        and pe["repo.dirty_count"]["category"] == "zero_baseline"
    )

    # conclusion + acceptance pending
    conc = a["conclusion"]
    assert conc["days_valid"] == 7 and conc["status"] == "valid_7_of_7"
    assert conc["blocking_findings"] == []
    assert conc["acceptance"]["status"] == "pending"

    # artifacts verify: SHA256SUMS format + hashes
    sums_lines = sums_path.read_text(encoding="utf-8").splitlines()
    assert len(sums_lines) == 2
    by_name = {ln.split("  ", 1)[1]: ln.split("  ", 1)[0] for ln in sums_lines}
    assert by_name[json_path.name] == _sha256(json_path)
    assert by_name[md_path.name] == _sha256(md_path)
    if shutil.which("sha256sum"):
        chk = subprocess.run(
            ["sha256sum", "-c", "SHA256SUMS.txt"],
            cwd=str(out),
            capture_output=True,
            text=True,
        )
        assert chk.returncode == 0, chk.stdout + chk.stderr

    # markdown sanity
    md = md_path.read_text(encoding="utf-8")
    assert "# 7-Day Baseline Report — 2026-12-21 → 2026-12-27" in md
    assert "proposal only" in md.lower() and "PROPOSED thresholds" not in md
    assert "Unavailable metrics (NOT counted as pass" in md
    assert "queue.pending" in md and "perf.latency_p95.busd" in md
    assert "## B0 checklist (B0-1..B0-12" in md and "| B0-12 |" in md
    assert "## Waivers (top-level `waivers[]`" in md
    assert "## Baseline keys whitelist" in md and "`cost.usd_daily`" in md
    assert "**MCP coverage note:**" in md and "process-only (test)" in md
    assert "non-numeric context fields" in md


def test_deterministic_with_fixed_now(tmp_path):
    env = _make_env(tmp_path)
    out1 = tmp_path / "out1"
    out2 = tmp_path / "out2"
    p1 = _run(env, out=out1)
    p2 = _run(env, out=out2)
    assert p1.returncode == 0 and p2.returncode == 0
    name = "baseline-7d-2026-12-21--2026-12-27"
    for suffix in (".json", ".md"):
        b1 = (out1 / (name + suffix)).read_bytes()
        b2 = (out2 / (name + suffix)).read_bytes()
        assert b1 == b2
    a = json.loads((out1 / (name + ".json")).read_text(encoding="utf-8"))
    assert a["generated_at"] == NOW
    sums1 = (out1 / "SHA256SUMS.txt").read_bytes()
    sums2 = (out2 / "SHA256SUMS.txt").read_bytes()
    assert sums1 == sums2


def test_coverage_below_90_fails_closed(tmp_path):
    env = _make_env(tmp_path)

    def mut(d):
        d["services"]["busd"].update(
            {"samples": 2, "coverage_pct": 50.0, "coverage_ok": False}
        )
        d["invalid_reasons"] = ["coverage_below_90:busd"]
        d["day_valid"] = False
        d["valid"] = False

    _edit_daily(env, "2026-12-23", mut)
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert payload["ok"] is False and payload["artifact_written"] is False
    joined = " | ".join(payload["findings"])
    assert "coverage_below_90: 2026-12-23: busd" in joined
    assert "coverage_not_ok: 2026-12-23: busd" in joined
    assert _no_artifacts(env["out"])
    assert not env["out"].exists()


def test_day_valid_false_fails(tmp_path):
    env = _make_env(tmp_path)

    def mut(d):
        d["day_valid"] = False
        d["valid"] = False
        d["invalid_reasons"] = ["blindcheck_heartbeat_stale"]

    _edit_daily(env, "2026-12-25", mut)
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert any(
        f.startswith("day_invalid: 2026-12-25") and "blindcheck_heartbeat_stale" in f
        for f in payload["findings"]
    )
    assert _no_artifacts(env["out"])


def test_blind_event_without_waiver_fails(tmp_path):
    env = _make_env(tmp_path, blind_by_day={"2026-12-24": 1})
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert (
        "blind_event_without_ceo_waiver: 2026-12-24: blind_events=1"
        in payload["findings"]
    )
    assert _no_artifacts(env["out"])


def test_evaluator_metric_key_alignment(tmp_path):
    """C2 — artifact primary ids match the evaluator's relative/baseline lookups."""
    ops_src = (REPO_ROOT / "scripts" / "ops-monitor.py").read_text(encoding="utf-8")
    for lit in (
        "cost.usd_daily",
        "cost.failed_calls",
        "cost.requests_daily",
        "cost.output_tokens_daily",
        "queue.pending",
        "perf.latency_p95.",
    ):
        assert lit in ops_src, f"evaluator source missing expected id {lit!r}"
    env = _make_env(tmp_path)
    proc = _run(env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    a = _artifact(env)
    safe = a["baseline_keys"]["safe_to_copy"]
    assert "cost.usd_daily" in safe and "cost.failed_calls" in safe
    for metric in safe:
        if metric.startswith("perf.latency_p95."):
            assert "perf.latency_p95." in ops_src
        else:
            assert (f'"{metric}"' in ops_src) or (f"'{metric}'" in ops_src), metric
    for e in a["baseline_B_table"]:
        assert e["safe_to_copy_to_baselines"] is (e["metric"] in safe)
    # no evaluator-mismatched legacy ids remain in the B table
    metrics = {e["metric"] for e in a["baseline_B_table"]}
    assert "cost.cost_usd_daily" not in metrics
    assert "cost.failed_calls_daily" not in metrics


def test_blind_event_with_ceo_waiver_passes_and_is_recorded(tmp_path):
    env = _make_env(tmp_path, blind_by_day={"2026-12-24": 1})
    waivers = tmp_path / "waivers.json"
    _write_json(
        waivers,
        {
            "waivers": [
                {
                    "date": "2026-12-24",
                    "reason": "known blind-check false positive during collector maintenance window",
                    "approved_by": "ceo",
                    "evidence": "note://ceo-waiver-2026-12-24",
                }
            ]
        },
    )
    proc = _run(env, "--waivers", str(waivers))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    a = _artifact(env)
    assert a["blind"]["events_total"] == 1
    assert a["blind"]["per_day"]["2026-12-24"] == 1
    expected_waiver = {
        "date": "2026-12-24",
        "approved_by": "ceo",
        "reason": "known blind-check false positive during collector maintenance window",
        "evidence": "note://ceo-waiver-2026-12-24",
    }
    assert a["blind"]["waivers_applied"] == [expected_waiver]
    # C1: top-level waivers[] is the plan §10.5 #2 / daily-aggregator contract
    assert a["waivers"] == [expected_waiver]
    assert (
        a["conclusion"]["days_valid"] == 7
        and a["conclusion"]["status"] == "valid_7_of_7"
    )
    assert a["conclusion"]["blocking_findings"] == []

    # C1 round-trip: copy the generated artifact into a fake runtime root and
    # verify loop_runner/loops/ops_monitor.py::_load_ceo_waivers reads it.
    from loop_runner.loops.ops_monitor import _load_ceo_waivers

    fake_root = tmp_path / "waiver_root"
    phase5_dir = fake_root / "bus" / "evidence" / "sdlc-loop" / "phase5"
    phase5_dir.mkdir(parents=True)
    src = env["out"] / "baseline-7d-2026-12-21--2026-12-27.json"
    shutil.copy(src, phase5_dir / src.name)
    loaded = _load_ceo_waivers(fake_root)
    assert "2026-12-24" in loaded, loaded
    assert loaded["2026-12-24"]["approved_by"] == "ceo"
    assert (
        loaded["2026-12-24"]["reason"]
        == "known blind-check false positive during collector maintenance window"
    )
    assert loaded["2026-12-24"]["source"] == src.name


def test_waiver_approved_by_not_ceo_fails(tmp_path):
    env = _make_env(tmp_path, blind_by_day={"2026-12-24": 1})
    waivers = tmp_path / "waivers.json"
    _write_json(
        waivers,
        {
            "waivers": [
                {
                    "date": "2026-12-24",
                    "reason": "x",
                    "approved_by": "coo",
                    "evidence": "n",
                }
            ]
        },
    )
    proc = _run(env, "--waivers", str(waivers))
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert any(
        f.startswith("waiver_not_ceo_or_incomplete: 2026-12-24")
        for f in payload["findings"]
    )
    assert (
        "blind_event_without_ceo_waiver: 2026-12-24: blind_events=1"
        in payload["findings"]
    )
    assert _no_artifacts(env["out"])


@pytest.mark.parametrize("missing", ["daily", "samples"])
def test_missing_daily_or_samples_fails(tmp_path, missing):
    env = _make_env(tmp_path)
    day = "2026-12-22" if missing == "samples" else "2026-12-26"
    if missing == "daily":
        (env["root"] / "bus" / "monitor" / "daily" / f"{day}.json").unlink()
    else:
        (env["root"] / "bus" / "monitor" / "samples" / f"{day}.jsonl").unlink()
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    key = "daily_unreadable" if missing == "daily" else "samples_missing"
    assert any(f.startswith(f"{key}: {day}") for f in payload["findings"]), payload[
        "findings"
    ]
    assert _no_artifacts(env["out"])


@pytest.mark.parametrize(
    "start,end,span",
    [
        ("2026-12-21", "2026-12-26", 6),
        ("2026-12-21", "2026-12-28", 8),
        ("2026-12-27", "2026-12-20", -6),
    ],
)
def test_window_not_7_consecutive_days_fails(tmp_path, start, end, span):
    env = _make_env(tmp_path)
    proc = _run(env, start=start, end=end)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert any(
        f.startswith(f"window_not_7_consecutive_utc_days: {start}..{end} = {span}")
        for f in payload["findings"]
    )
    assert _no_artifacts(env["out"])


def test_window_mismatch_pin_fails(tmp_path):
    env = _make_env(tmp_path)
    _edit_pin(env, lambda p: p.update({"window_start": "2026-12-20T00:00:00Z"}))
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert any(f.startswith("pin_window_start_mismatch") for f in payload["findings"])

    env2 = _make_env(tmp_path / "b")
    _edit_pin(
        env2, lambda p: p.update({"window_end_exclusive": "2026-12-29T00:00:00Z"})
    )
    proc2 = _run(env2)
    assert proc2.returncode == 1
    payload2 = _last_json(proc2)
    assert any(
        f.startswith("pin_window_end_exclusive_mismatch") for f in payload2["findings"]
    )
    assert _no_artifacts(env2["out"])


def test_pin_missing_or_bad_fails(tmp_path):
    env = _make_env(tmp_path, write_pin=False)
    proc = _run(env)
    assert proc.returncode == 1
    assert any(f.startswith("pin_unreadable") for f in _last_json(proc)["findings"])

    env_bad = _make_env(tmp_path / "bad")
    env_bad["pin"].write_text("not json {", encoding="utf-8")
    proc_bad = _run(env_bad)
    assert proc_bad.returncode == 1
    assert any(f.startswith("pin_unreadable") for f in _last_json(proc_bad)["findings"])

    env_schema = _make_env(tmp_path / "schema")
    _edit_pin(env_schema, lambda p: p.update({"schema": "wrong/1"}))
    proc_s = _run(env_schema)
    assert proc_s.returncode == 1
    assert any(
        f.startswith("pin_schema_invalid") for f in _last_json(proc_s)["findings"]
    )

    env_key = _make_env(tmp_path / "key")
    _edit_pin(env_key, lambda p: p.pop("runtime_commit"))
    proc_k = _run(env_key)
    assert proc_k.returncode == 1
    assert "pin_field_missing: runtime_commit" in _last_json(proc_k)["findings"]


def test_config_sha_mismatch_fails(tmp_path):
    env = _make_env(tmp_path)
    _edit_pin(env, lambda p: p.update({"config_ops_monitor_sha256": "0" * 64}))
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert any(f.startswith("config_sha256_mismatch") for f in payload["findings"])
    assert _no_artifacts(env["out"])


def test_missing_metric_is_unavailable_never_zero_filled(tmp_path):
    env = _make_env(tmp_path)
    for day in DATES:
        # drop rss_mb entirely from app samples; make busd latency non-numeric
        def mut(s):
            if s["service"] == "app":
                s["metrics"].pop("rss_mb", None)
            if s["service"] == "busd":
                s["latency_ms"] = None
            return s

        _rewrite_samples(env, day, mut)
    proc = _run(env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    a = _artifact(env)
    assert _entry(a, "res.rss_mb.app") is None  # absent, not zero-filled
    u = _unavail(a, "res.rss_mb.app")
    assert u is not None and u["counted_as_pass"] is False
    assert "absent" in u["reason"]
    assert _entry(a, "perf.latency_p95.busd") is None
    u2 = _unavail(a, "perf.latency_p95.busd")
    assert (
        u2 is not None
        and "no numeric latency_ms" in u2["reason"]
        and u2["counted_as_pass"] is False
    )
    # app rss for the other service is still present
    assert _entry(a, "res.rss_mb.busd") is not None


def test_fail_closed_leaves_out_dir_untouched(tmp_path):
    env = _make_env(tmp_path, blind_by_day={"2026-12-24": 1})
    env["out"].mkdir(parents=True)
    sentinel = env["out"] / "sentinel.txt"
    sentinel.write_text("keep-me\n", encoding="utf-8")
    proc = _run(env)
    assert proc.returncode == 1
    assert sorted(p.name for p in env["out"].iterdir()) == ["sentinel.txt"]
    assert sentinel.read_text(encoding="utf-8") == "keep-me\n"

    env2 = _make_env(tmp_path / "fresh", blind_by_day={"2026-12-24": 1})
    assert not env2["out"].exists()
    proc2 = _run(env2)
    assert proc2.returncode == 1
    assert not env2["out"].exists()


def test_notes_and_maker_recorded(tmp_path):
    env = _make_env(tmp_path)
    notes = tmp_path / "notes.md"
    notes.write_text(
        "changed X during window\noperator note: disk reclaimed\n", encoding="utf-8"
    )
    proc = _run(env, "--notes", str(notes), "--maker", "sre-test")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    a = _artifact(env)
    assert a["maker"] == "sre-test"
    assert "changed X during window" in a["anomalies_notes"]
    assert "operator note: disk reclaimed" in a["anomalies_notes"]
    assert any(
        "repo head_sha observed in samples" in str(n) for n in a["anomalies_notes"]
    )

    env2 = _make_env(tmp_path / "b")
    notes_json = tmp_path / "notes.json"
    _write_json(notes_json, {"notes": ["n1", {"k": "v"}]})
    proc2 = _run(env2, "--notes", str(notes_json))
    assert proc2.returncode == 0
    a2 = _artifact(env2)
    assert "n1" in a2["anomalies_notes"] and {"k": "v"} in a2["anomalies_notes"]


def test_repo_head_mismatch_vs_pin_fails_closed(tmp_path):
    # C3 — observed repo head_sha must equal pin.runtime_commit (§10.2 restart trigger)
    env = _make_env(tmp_path)

    def mut(s):
        if s["service"] == "repo":
            s["metrics"]["head_sha"] = "b" * 40
        return s

    _rewrite_samples(env, "2026-12-24", mut)
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert payload["artifact_written"] is False
    mismatch = [
        f for f in payload["findings"] if f.startswith("repo_head_sha_mismatch_pin:")
    ]
    assert mismatch, payload["findings"]
    assert "b" * 40 in mismatch[0] and HEAD_SHA in mismatch[0]
    assert _no_artifacts(env["out"])

    # pin expects a different commit than every observed sample → also fail-closed
    env2 = _make_env(tmp_path / "pin")
    _edit_pin(env2, lambda p: p.update({"runtime_commit": "c" * 40}))
    proc2 = _run(env2)
    assert proc2.returncode == 1
    findings2 = _last_json(proc2)["findings"]
    assert any(f.startswith("repo_head_sha_mismatch_pin:") for f in findings2)
    assert _no_artifacts(env2["out"])


def test_happy_path_head_sha_matches_pin_note(tmp_path):
    env = _make_env(tmp_path)
    proc = _run(env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    a = _artifact(env)
    assert any(
        f"repo head_sha observed in samples: {HEAD_SHA}" in str(n)
        and f"matches pin.runtime_commit={HEAD_SHA}" in str(n)
        for n in a["anomalies_notes"]
    )


def test_b0_checklist_missing_fails_closed(tmp_path):
    env = _make_env(tmp_path)
    env["b0"].unlink()
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert any(f.startswith("b0_checklist_missing:") for f in payload["findings"])
    assert _no_artifacts(env["out"])


@pytest.mark.parametrize(
    "case,expect",
    [
        ("missing_item", "b0_checklist_incomplete: missing ids B0-7"),
        ("nonpass_status", "b0_checklist_item_not_pass: B0-5"),
        ("empty_evidence", "b0_checklist_incomplete: B0-3 missing/empty evidence"),
        ("bad_json", "b0_checklist_unreadable:"),
        ("wrong_shape", "b0_checklist_invalid:"),
        ("extra_id", "b0_checklist_invalid: unexpected ids B0-13"),
    ],
)
def test_b0_checklist_incomplete_or_invalid_fails_closed(tmp_path, case, expect):
    env = _make_env(tmp_path)
    items = _b0_checklist_items()
    if case == "missing_item":
        items = [it for it in items if it["id"] != "B0-7"]
        _write_json(env["b0"], items)
    elif case == "nonpass_status":
        items[4]["status"] = "pending"  # B0-5
        _write_json(env["b0"], items)
    elif case == "empty_evidence":
        items[2]["evidence"] = " "  # B0-3
        _write_json(env["b0"], items)
    elif case == "bad_json":
        env["b0"].write_text("not json {", encoding="utf-8")
    elif case == "wrong_shape":
        _write_json(env["b0"], {"not": "a checklist"})
    elif case == "extra_id":
        items.append({"id": "B0-13", "item": "x", "status": "pass", "evidence": "e"})
        _write_json(env["b0"], items)
    proc = _run(env)
    assert proc.returncode == 1
    payload = _last_json(proc)
    assert any(f.startswith(expect) for f in payload["findings"]), payload["findings"]
    assert _no_artifacts(env["out"])


def test_b0_checklist_custom_path_option(tmp_path):
    env = _make_env(tmp_path)
    saved = env["b0"].read_text(encoding="utf-8")
    env["b0"].unlink()
    alt = tmp_path / "custom-b0.json"
    alt.write_text(saved, encoding="utf-8")
    proc_default = _run(env)
    assert proc_default.returncode == 1
    assert any(
        f.startswith("b0_checklist_missing:")
        for f in _last_json(proc_default)["findings"]
    )
    proc_alt = _run(env, "--b0-checklist", str(alt))
    assert proc_alt.returncode == 0, proc_alt.stdout + proc_alt.stderr
    a = _artifact(env)
    assert a["b0_checklist"]["path"] == str(alt)
    assert a["b0_checklist"]["all_pass"] is True


def test_inputs_are_read_only(tmp_path):
    env = _make_env(tmp_path)
    before = _tree_snapshot(env["root"])
    proc = _run(env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    after = _tree_snapshot(env["root"])
    assert before == after
    # artifacts went to --out-dir only
    assert any(p.name.startswith("baseline-7d-") for p in env["out"].iterdir())


def test_usage_error_exit_2(tmp_path):
    env = _make_env(tmp_path)
    args = [
        sys.executable,
        str(SCRIPT),
        "--start-date",
        START,
        "--runtime-root",
        str(env["root"]),
    ]
    proc = subprocess.run(
        args, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=60
    )
    assert proc.returncode == 2
