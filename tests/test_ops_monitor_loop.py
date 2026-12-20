"""Tests for loop_runner/loops/ops_monitor.py (Phase 5.1 — I-2 daily aggregate)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from loop_runner.loops import ALL_LOOPS
from loop_runner.loops import ops_monitor as mod
from loop_runner.loops.ops_monitor import OpsMonitorLoop

REPO_ROOT = Path(__file__).resolve().parent.parent
REPO_CONFIG = REPO_ROOT / "config" / "ops-monitor.json"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_json(path: Path, obj) -> Path:
    return _write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _make_root(tmp_path: Path, *, services=("busd", "app"), posture_app="service"):
    root = tmp_path / "runtime"
    root.mkdir(parents=True)
    (root / "bus/monitor").mkdir(parents=True)
    (root / "config").mkdir(parents=True)
    cfg = json.loads(REPO_CONFIG.read_text(encoding="utf-8"))
    cfg["services"] = list(services)
    cfg["posture"]["app"] = posture_app
    _write_json(root / "config/ops-monitor.json", cfg)
    return root, cfg


def _day_samples(
    root: Path, day: str, service: str, count: int, *, probe_ok=True, metrics=None
) -> None:
    path = root / "bus/monitor/samples" / f"{day}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    base = datetime.fromisoformat(day + "T00:00:00+00:00")
    lines = []
    for i in range(count):
        ts = (base + timedelta(minutes=5 * (i % 288))).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines.append(
            json.dumps(
                {
                    "schema_version": 1,
                    "ts": ts,
                    "service": service,
                    "probe_ok": probe_ok,
                    "latency_ms": 10.0,
                    "metrics": metrics or {},
                    "collector": "test",
                    "collector_version": "0.1.0",
                }
            )
        )
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def _heartbeat(root: Path, ts: str, last_result="ok") -> None:
    _write_json(
        root / "bus/monitor/blindcheck-heartbeat.json",
        {
            "ts": ts,
            "last_check_ts": ts,
            "last_result": last_result,
            "reasons": [],
        },
    )


def _blind_alert(root: Path, ts: str) -> None:
    path = root / "bus/monitor/alerts.jsonl"
    ev = {
        "schema_version": 1,
        "ts": ts,
        "event": "opened",
        "alert_id": "ALERT-20261220-01",
        "service": "monitor",
        "metric": "monitor.blind",
        "level": "critical",
        "sop05": "CRIT",
        "actor_role": "evaluator",
    }
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev) + "\n")


def test_loop_registered_metadata():
    ids = [loop.loop_id for loop in ALL_LOOPS]
    assert "ops_monitor" in ids
    loop = next(l for l in ALL_LOOPS if l.loop_id == "ops_monitor")
    assert loop.trust_level == 1
    assert loop.model_hint is None


def test_daily_valid_with_coverage_and_heartbeat(tmp_path):
    root, _ = _make_root(tmp_path)
    day = "2026-12-20"
    _day_samples(root, day, "busd", 260, metrics={"queue_pending": 1})
    _day_samples(root, day, "app", 260)
    now = datetime(2026, 12, 21, 6, 0, tzinfo=timezone.utc)
    _heartbeat(root, "2026-12-21T05:55:00Z")
    res = OpsMonitorLoop(root=str(root), day=day, now="2026-12-21T06:00:00Z").run()
    assert res.startswith("✅"), res
    agg = json.loads(
        (root / f"bus/monitor/daily/{day}.json").read_text(encoding="utf-8")
    )
    assert (
        agg["valid"] is True
        and agg["day_valid"] is True
        and agg["invalid_reasons"] == []
    )
    assert agg["services"]["busd"]["samples"] == 260
    assert agg["services"]["busd"]["expected"] == 288
    assert agg["services"]["busd"]["coverage_pct"] >= 90
    assert agg["services"]["busd"]["metrics"]["queue_pending"]["median"] == 1
    assert agg["blind_events"] == 0


def test_daily_coverage_below_90_invalid(tmp_path):
    root, _ = _make_root(tmp_path)
    day = "2026-12-20"
    _day_samples(root, day, "busd", 250)  # 86.8%
    _day_samples(root, day, "app", 260)
    _heartbeat(root, "2026-12-21T05:55:00Z")
    res = OpsMonitorLoop(root=str(root), day=day, now="2026-12-21T06:00:00Z").run()
    assert res.startswith("❌")
    agg = json.loads((root / f"bus/monitor/daily/{day}.json").read_text())
    assert agg["valid"] is False and "coverage_below_90:busd" in agg["invalid_reasons"]
    assert agg["services"]["busd"]["coverage_ok"] is False


def test_daily_app_on_demand_na_denominator(tmp_path):
    root, _ = _make_root(tmp_path, services=("app",), posture_app="on_demand")
    day = "2026-12-20"
    _day_samples(root, day, "app", 0)
    _heartbeat(root, "2026-12-21T05:55:00Z")
    res = OpsMonitorLoop(root=str(root), day=day, now="2026-12-21T06:00:00Z").run()
    assert res.startswith("✅"), res
    agg = json.loads((root / f"bus/monitor/daily/{day}.json").read_text())
    assert agg["services"]["app"]["expected"] is None
    assert agg["services"]["app"]["coverage_pct"] is None
    assert agg["services"]["app"]["coverage_ok"] is True


def test_daily_blind_event_invalid_unless_ceo_waiver(tmp_path):
    root, _ = _make_root(tmp_path, services=("busd",))
    day = "2026-12-20"
    _day_samples(root, day, "busd", 288)
    _heartbeat(root, "2026-12-21T05:55:00Z")
    _blind_alert(root, f"{day}T12:00:00Z")
    res = OpsMonitorLoop(root=str(root), day=day, now="2026-12-21T06:00:00Z").run()
    assert res.startswith("❌")
    agg = json.loads((root / f"bus/monitor/daily/{day}.json").read_text())
    assert "blind_event:1" in agg["invalid_reasons"] and agg["valid"] is False

    # CEO waiver recorded in baseline artifact covers the blind day
    _write_json(
        root / "bus/evidence/sdlc-loop/phase5/baseline-7d-2026-12-20--2026-12-26.json",
        {
            "waivers": [
                {
                    "date": day,
                    "reason": "planned collector maintenance",
                    "approved_by": "ceo",
                    "evidence": "bus/evidence/sdlc-loop/phase5/waiver-evidence.json",
                }
            ]
        },
    )
    res2 = OpsMonitorLoop(root=str(root), day=day, now="2026-12-21T06:00:00Z").run()
    assert res2.startswith("✅"), res2
    agg2 = json.loads((root / f"bus/monitor/daily/{day}.json").read_text())
    assert agg2["valid"] is True and agg2["blind_waiver"]["approved_by"] == "ceo"
    assert agg2["blind_events"] == 1


def test_daily_blindcheck_heartbeat_missing_or_stale_invalid(tmp_path):
    root, _ = _make_root(tmp_path, services=("busd",))
    day = "2026-12-20"
    _day_samples(root, day, "busd", 288)
    res = OpsMonitorLoop(root=str(root), day=day, now="2026-12-21T06:00:00Z").run()
    assert res.startswith("❌")
    agg = json.loads((root / f"bus/monitor/daily/{day}.json").read_text())
    assert "blindcheck_heartbeat_missing" in agg["invalid_reasons"]

    _heartbeat(root, "2026-12-21T04:00:00Z")  # 2h stale
    res2 = OpsMonitorLoop(root=str(root), day=day, now="2026-12-21T06:00:00Z").run()
    assert res2.startswith("❌")
    agg2 = json.loads((root / f"bus/monitor/daily/{day}.json").read_text())
    assert "blindcheck_heartbeat_stale" in agg2["invalid_reasons"]


def test_daily_malformed_sample_invalid(tmp_path):
    root, _ = _make_root(tmp_path, services=("busd",))
    day = "2026-12-20"
    _day_samples(root, day, "busd", 288)
    with open(root / f"bus/monitor/samples/{day}.jsonl", "a", encoding="utf-8") as fh:
        fh.write("{bad json\n")
    _heartbeat(root, "2026-12-21T05:55:00Z")
    OpsMonitorLoop(root=str(root), day=day, now="2026-12-21T06:00:00Z").run()
    agg = json.loads((root / f"bus/monitor/daily/{day}.json").read_text())
    assert any(r.startswith("malformed_samples:") for r in agg["invalid_reasons"])


def test_daily_missing_config_fail_closed(tmp_path):
    root = tmp_path / "runtime"
    root.mkdir()
    with pytest.raises(RuntimeError, match="config missing"):
        OpsMonitorLoop(root=str(root), day="2026-12-20").run()


# ── should_run date-gate (same pattern as evidence_retention loop) ───────


def _freeze_clock(monkeypatch, now: datetime) -> None:
    class _FakeDate:
        @classmethod
        def today(cls):
            return now.date()

    class _FakeDateTime:
        @classmethod
        def now(cls):
            return now

    monkeypatch.setattr(mod, "date", _FakeDate)
    monkeypatch.setattr(mod, "datetime", _FakeDateTime)


def test_should_run_date_gate(monkeypatch):
    monkeypatch.setattr(mod, "last_run", lambda loop_id: None)
    _freeze_clock(monkeypatch, datetime(2026, 12, 15, 5, 59))
    assert OpsMonitorLoop().should_run() is False
    _freeze_clock(monkeypatch, datetime(2026, 12, 15, 6, 0))
    assert OpsMonitorLoop().should_run() is True
    monkeypatch.setattr(mod, "last_run", lambda loop_id: datetime(2026, 12, 15, 6, 30))
    assert OpsMonitorLoop().should_run() is False
    _freeze_clock(monkeypatch, datetime(2026, 12, 16, 7, 0))
    monkeypatch.setattr(mod, "last_run", lambda loop_id: datetime(2026, 12, 15, 6, 30))
    assert OpsMonitorLoop().should_run() is True
