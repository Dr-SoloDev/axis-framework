"""Ops Monitor Daily — Phase 5.1 (PHASE5-PLAN-v0.2 §5.2/§10).

Daily aggregate for the production monitoring baseline:
- reads committed samples under ``bus/monitor/samples/<YYYY-MM-DD>.jsonl``
- computes per-service coverage vs denominator/posture (>=90% required)
- checks blind-check heartbeat liveness (<=15 min stale -> invalid)
- counts blind events (opened ``monitor.blind`` in UTC day) -> invalid unless
  a CEO waiver exists in a baseline artifact ``waivers[]``
- writes ``bus/monitor/daily/<YYYY-MM-DD>.json`` (valid/day_valid + reasons)
- trust L1 · report-only · no LLM · no network
- fail-closed: missing/invalid config or unreadable state raises (loop FAIL)
"""

from __future__ import annotations

import json
import os
import statistics
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ..runner import Loop
from ..state import last_run

DEFAULT_RUNTIME_ROOT = "/data/projects/Lab-solocorp-os2.4"
DEFAULT_SERVICES = ["busd", "app", "mcp", "loop_runner", "repo", "cost"]


def _parse_iso(raw) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _p95(values: list[float]) -> float | None:
    if not values:
        return None
    vals = sorted(values)
    idx = max(0, min(len(vals) - 1, int(0.95 * len(vals) + 0.999999) - 1))
    return vals[idx]


def _load_config(root: Path, config_path: str | None = None) -> dict:
    path = Path(config_path) if config_path else root / "config" / "ops-monitor.json"
    if not path.is_file():
        raise RuntimeError(f"ops_monitor: config missing: {path}")
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"ops_monitor: config unreadable/invalid: {exc}") from exc
    if not isinstance(cfg, dict) or cfg.get("schema_version") != 1:
        raise RuntimeError("ops_monitor: config schema_version must be 1")
    if not isinstance(cfg.get("services"), list) or not cfg["services"]:
        raise RuntimeError("ops_monitor: config services missing/invalid")
    return cfg


def _read_samples_for_day(root: Path, day: str) -> tuple[list[dict], int]:
    path = root / "bus" / "monitor" / "samples" / f"{day}.jsonl"
    if not path.is_file():
        return [], 0
    samples: list[dict] = []
    malformed = 0
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise RuntimeError(f"ops_monitor: samples unreadable: {exc}") from exc
    for line in lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            malformed += 1
            continue
        if not isinstance(obj, dict) or "service" not in obj or "ts" not in obj:
            malformed += 1
            continue
        samples.append(obj)
    return samples, malformed


def _metric_stats(samples: list[dict]) -> dict[str, dict]:
    bucket: dict[str, list[float]] = {}
    for s in samples:
        metrics = s.get("metrics")
        if not isinstance(metrics, dict):
            continue
        for k, v in metrics.items():
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                continue
            bucket.setdefault(str(k), []).append(float(v))
    out = {}
    for key, vals in sorted(bucket.items()):
        out[key] = {
            "n": len(vals),
            "min": min(vals),
            "median": float(statistics.median(vals)),
            "p95": _p95(vals),
            "max": max(vals),
        }
    return out


def _load_ceo_waivers(root: Path) -> dict[str, dict]:
    """Load CEO waivers from baseline artifacts ``waivers[]`` (plan §10.5)."""
    waivers: dict[str, dict] = {}
    phase5 = root / "bus" / "evidence" / "sdlc-loop" / "phase5"
    if not phase5.is_dir():
        return waivers
    for path in sorted(phase5.glob("baseline-7d-*.json")):
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(obj, dict):
            continue
        for w in obj.get("waivers") or []:
            if not isinstance(w, dict):
                continue
            wdate = w.get("date")
            if (
                isinstance(wdate, str)
                and w.get("approved_by") == "ceo"
                and isinstance(w.get("reason"), str)
                and w["reason"].strip()
            ):
                waivers[wdate] = {
                    "date": wdate,
                    "approved_by": "ceo",
                    "reason": w["reason"],
                    "evidence": w.get("evidence"),
                    "source": path.name,
                }
    return waivers


def _blind_events_for_day(root: Path, day: str) -> int:
    path = root / "bus" / "monitor" / "alerts.jsonl"
    if not path.is_file():
        return 0
    count = 0
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise RuntimeError(f"ops_monitor: alerts unreadable: {exc}") from exc
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"ops_monitor: alerts.jsonl corrupt line {lineno}: {exc}"
            ) from exc
        if not isinstance(ev, dict):
            continue
        if ev.get("event") != "opened" or ev.get("metric") != "monitor.blind":
            continue
        ts = _parse_iso(ev.get("ts"))
        if ts is not None and ts.date().isoformat() == day:
            count += 1
    return count


def _blindcheck_heartbeat_state(
    root: Path, now: datetime, stale_minutes: float
) -> tuple[dict, str | None]:
    path = root / "bus" / "monitor" / "blindcheck-heartbeat.json"
    if not path.is_file():
        return {"present": False}, "blindcheck_heartbeat_missing"
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"present": True, "valid_json": False}, "blindcheck_heartbeat_invalid"
    if not isinstance(obj, dict):
        return {"present": True, "valid_json": False}, "blindcheck_heartbeat_invalid"
    ts = _parse_iso(obj.get("ts"))
    if ts is None:
        return {"present": True, "ts": obj.get("ts")}, "blindcheck_heartbeat_invalid_ts"
    age = (now - ts).total_seconds()
    state = {
        "present": True,
        "ts": obj.get("ts"),
        "last_result": obj.get("last_result"),
        "age_seconds": round(age, 1),
        "stale_minutes": stale_minutes,
    }
    if obj.get("last_result") == "error":
        return state, "blindcheck_heartbeat_error"
    if age > stale_minutes * 60:
        return state, "blindcheck_heartbeat_stale"
    return state, None


def aggregate_day(root: Path, day: str, cfg: dict, now: datetime) -> dict:
    """Build daily aggregate + validity; caller writes file."""
    try:
        day_date = date.fromisoformat(day)
    except ValueError as exc:
        raise RuntimeError(f"ops_monitor: invalid day {day!r}") from exc
    collection = (
        cfg.get("collection") if isinstance(cfg.get("collection"), dict) else {}
    )
    posture = cfg.get("posture") if isinstance(cfg.get("posture"), dict) else {}
    interval_min = float(collection.get("interval_minutes", 5))
    expected_default = int(
        collection.get("service_expected_samples_per_day") or round(1440 / interval_min)
    )
    app_expected_cfg = collection.get("app_expected_samples_per_day")
    coverage_min = float(collection.get("coverage_min_pct", 90))
    stale_min = float(collection.get("blindcheck_stale_minutes", 15))
    services = [str(s) for s in cfg.get("services") or DEFAULT_SERVICES]

    samples, malformed = _read_samples_for_day(root, day)
    by_svc: dict[str, list[dict]] = {s: [] for s in services}
    for s in samples:
        svc = str(s.get("service"))
        by_svc.setdefault(svc, []).append(s)

    reasons: list[str] = []
    if malformed:
        reasons.append(f"malformed_samples:{malformed}")

    service_reports: dict[str, dict] = {}
    for svc in services:
        svc_samples = by_svc.get(svc, [])
        count = len(svc_samples)
        if svc == "app" and posture.get("app") == "on_demand":
            expected = None
        elif svc == "app" and app_expected_cfg is not None:
            expected = int(app_expected_cfg)
        else:
            expected = expected_default
        if expected is None:
            coverage_pct = None
            coverage_ok = True
        else:
            coverage_pct = round(count / expected * 100.0, 2) if expected > 0 else 0.0
            coverage_ok = coverage_pct >= coverage_min
        if not coverage_ok:
            reasons.append(f"coverage_below_90:{svc}")
        probe_ok_count = sum(1 for s in svc_samples if s.get("probe_ok") is True)
        service_reports[svc] = {
            "samples": count,
            "expected": expected,
            "coverage_pct": coverage_pct,
            "coverage_ok": coverage_ok,
            "probe_ok": probe_ok_count,
            "probe_failed": count - probe_ok_count,
            "metrics": _metric_stats(svc_samples),
        }

    blind_events = _blind_events_for_day(root, day)
    waivers = _load_ceo_waivers(root)
    waiver = waivers.get(day)
    if blind_events > 0 and waiver is None:
        reasons.append(f"blind_event:{blind_events}")
    hb_state, hb_reason = _blindcheck_heartbeat_state(root, now, stale_min)
    if hb_reason:
        reasons.append(hb_reason)

    valid = len(reasons) == 0
    return {
        "schema_version": 1,
        "date": day,
        "generated_at": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runtime_root": str(root),
        "services": service_reports,
        "coverage_min_pct": coverage_min,
        "blind_events": blind_events,
        "blind_waiver": waiver,
        "blindcheck_heartbeat": hb_state,
        "valid": valid,
        "day_valid": valid,
        "invalid_reasons": reasons,
    }


class OpsMonitorLoop(Loop):
    loop_id = "ops_monitor"
    interval = timedelta(hours=20)  # fallback; date-gate makes it daily
    trust_level = 1  # L1 report-only
    model_hint = None  # no LLM

    def __init__(
        self,
        root: str | None = None,
        day: str | None = None,
        now: str | None = None,
        config_path: str | None = None,
    ) -> None:
        self.root = root
        self.day = day
        self.now = now
        self.config_path = config_path

    def _runtime_root(self) -> Path:
        raw = (
            self.root or os.environ.get("SOLOCORP_RUNTIME_ROOT") or DEFAULT_RUNTIME_ROOT
        )
        p = Path(raw)
        if not p.is_dir():
            raise RuntimeError(f"ops_monitor: runtime root not found: {p}")
        return p

    def should_run(self) -> bool:
        last = last_run(self.loop_id)
        if last is not None and last.date() >= date.today():
            return False  # ran today already
        return datetime.now().hour >= 6  # morning >=06:00

    def run(self) -> str:
        root = self._runtime_root()
        cfg = _load_config(root, self.config_path)
        now_dt = (
            _parse_iso(self.now)
            if self.now
            else datetime.now(timezone.utc).replace(microsecond=0)
        )
        if now_dt is None:
            raise RuntimeError(f"ops_monitor: invalid now value {self.now!r}")
        target_day = self.day or (now_dt.date() - timedelta(days=1)).isoformat()
        agg = aggregate_day(root, target_day, cfg, now_dt)
        out_dir = root / "bus" / "monitor" / "daily"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{target_day}.json"
        tmp = out_path.with_name(out_path.name + f".tmp.{os.getpid()}")
        data = (json.dumps(agg, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        with open(tmp, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, out_path)
        if agg["valid"]:
            return (
                f"✅ ops_monitor daily {target_day}: valid · "
                f"services={len(agg['services'])} blind_events={agg['blind_events']}"
            )
        return f"❌ ops_monitor daily {target_day}: invalid — " + ", ".join(
            agg["invalid_reasons"]
        )
