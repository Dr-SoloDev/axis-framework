#!/usr/bin/env python3
"""Phase 5.2-prep — 7-day baseline report generator (E1 artifact tool).

Reads the runtime-root monitoring data **read-only** and produces the E1
baseline artifact required by ``PHASE5-PLAN-v0.2`` §10.6:

  baseline-7d-<start>--<end>.json   full machine-readable baseline
  baseline-7d-<start>--<end>.md     human-readable report
  SHA256SUMS.txt                    sha256 of both files (``sha256sum -c`` format)

Guarantees:
- read-only on inputs — only the three artifact files (and their directory,
  created on success) are written, and only after every validation passes
- stdlib only · deterministic (fixed ``--now`` ⇒ byte-identical output except
  ``generated_at``) · no LLM · no network · no runtime-root writes besides
  ``--out-dir`` (default ``<runtime-root>/bus/evidence/sdlc-loop/phase5``)
- fail-closed: any validation failure exits non-zero, prints the findings and
  writes NO artifact files
- missing metrics are never filled with 0 — they are reported as unavailable
  (``counted_as_pass: false``) per plan §10.5 #4/#5 / runbook §13

Exit codes:
  0  success — artifact written (JSON + MD + SHA256SUMS.txt)
  1  validation failure (fail-closed; nothing written)
  2  usage / argument error (argparse)
  3  write error (nothing half-written: temp files removed best effort)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SCHEMA = "phase5-baseline-7d/1"
PIN_SCHEMA = "phase5-b0-12-day1-pin/1"
DEFAULT_RUNTIME_ROOT = "/data/projects/Lab-solocorp-os2.4"
DEFAULT_SERVICES = ["busd", "app", "mcp", "loop_runner", "repo", "cost"]
DEFAULT_PIN_REL = Path("bus/evidence/2026-12-20/phase5/b0-12-day1-pin.json")
DEFAULT_OUT_REL = Path("bus/evidence/sdlc-loop/phase5")
DEFAULT_B0_REL = Path("bus/evidence/sdlc-loop/phase5/phase5-b0-checklist.json")
PIN_REQUIRED_KEYS = (
    "runtime_root",
    "runtime_commit",
    "runner_commit",
    "config_sdlc_loop_sha256",
    "config_ops_monitor_sha256",
    "manifest_sha256",
    "window_start",
    "window_end_exclusive",
)
DAY_EXIT_USAGE = 2
DAY_EXIT_VALIDATION = 1
DAY_EXIT_WRITE = 3

# ── metric catalog metadata ────────────────────────────────────────────────
# key → (metric_id, category, unit, note)
# category: level | zero_baseline (latency and daily_total are computed
# separately from ``latency_ms`` and the cost daily-* fields).
LEVEL = "level"
ZERO = "zero_baseline"
LATENCY = "latency"
DAILY = "daily_total"
NO_OBS = "no_observations"

_META: dict[tuple[str, str], tuple[str, str, str, str | None]] = {
    ("busd", "queue_pending"): ("queue.pending", LEVEL, "samples", None),
    ("busd", "queue_failed"): ("queue.failed", ZERO, "samples", "expected 0"),
    ("busd", "queue_dead"): (
        "queue.dead",
        ZERO,
        "samples",
        "dead >=1 is a D1-4 hard signal",
    ),
    ("busd", "oldest_routed_age_seconds"): (
        "queue.oldest_routed_age",
        LEVEL,
        "s",
        "null = no routed backlog (null samples are not filled with 0)",
    ),
    ("busd", "facts_count"): ("busd.facts_count", LEVEL, "facts", None),
    ("busd", "routing_rules"): ("busd.routing_rules", LEVEL, "rules", None),
    ("busd", "status_code"): ("busd.status_code", LEVEL, "http", None),
    ("busd", "uptime_seconds"): (
        "busd.uptime_seconds",
        LEVEL,
        "s",
        "process uptime (restart detector)",
    ),
    ("busd", "process_count"): ("res.process_count.busd", LEVEL, "procs", None),
    ("busd", "rss_mb"): ("res.rss_mb.busd", LEVEL, "MB", None),
    ("busd", "cpu_ticks_total"): (
        "res.cpu_ticks_total.busd",
        LEVEL,
        "ticks",
        "monotonic CPU tick counter",
    ),
    ("app", "modules_total"): ("app.modules_total", LEVEL, "modules", None),
    ("app", "modules_enabled"): ("app.modules_enabled", LEVEL, "modules", None),
    ("app", "modules_disabled"): ("app.modules_disabled", LEVEL, "modules", None),
    ("app", "modules_connected"): ("app.modules_connected", LEVEL, "modules", None),
    ("app", "modules_error"): ("app.modules_error", ZERO, "modules", "expected 0"),
    ("app", "status_code"): ("app.status_code", LEVEL, "http", None),
    ("app", "process_count"): ("res.process_count.app", LEVEL, "procs", None),
    ("app", "rss_mb"): ("res.rss_mb.app", LEVEL, "MB", None),
    ("app", "cpu_ticks_total"): (
        "res.cpu_ticks_total.app",
        LEVEL,
        "ticks",
        "monotonic CPU tick counter",
    ),
    ("mcp", "mcp_processes"): (
        "mcp.processes",
        LEVEL,
        "procs",
        "axis_mcp host process scan (process-only probe)",
    ),
    ("mcp", "mcp_groups"): ("mcp.groups", LEVEL, "groups", None),
    ("mcp", "mcp_duplicates"): (
        "mcp.duplicates",
        LEVEL,
        "groups",
        "known duplicate sets — B0-9 disposition",
    ),
    ("loop_runner", "scheduler_age_seconds"): (
        "work.scheduler_age_seconds",
        LEVEL,
        "s",
        "scheduler heartbeat age (absolute hard signal >3600 s)",
    ),
    ("loop_runner", "loops_count"): ("work.loops_count", LEVEL, "loops", None),
    ("loop_runner", "loop_failures_total"): (
        "work.loop_failures_total",
        LEVEL,
        "failures",
        "monotonic counter",
    ),
    ("loop_runner", "verdict_fail_count"): (
        "work.verdict_fail_count",
        LEVEL,
        "verdicts",
        "FAIL verdicts for the day",
    ),
    ("loop_runner", "verdict_not_due_count"): (
        "work.verdict_not_due_count",
        LEVEL,
        "verdicts",
        "NOT_DUE = heartbeat, not a failure",
    ),
    ("loop_runner", "watchdog_fail_lines_recent"): (
        "work.watchdog_fail_lines_recent",
        LEVEL,
        "lines",
        "known-fail condition (B0-9 disposition) — context only",
    ),
    ("repo", "dirty_count"): (
        "repo.dirty_count",
        ZERO,
        "files",
        "expected 0 (clean runtime root)",
    ),
    ("repo", "freshness_exit"): (
        "repo.freshness_exit",
        ZERO,
        "exit_code",
        "expected 0 (validate-rehearsal-freshness)",
    ),
    ("repo", "disk_free_pct"): (
        "res.disk_free_pct",
        LEVEL,
        "%",
        "absolute: <20% D1-1 · <10% D1-4",
    ),
    ("cost", "requests_daily"): (
        "cost.requests_daily",
        DAILY,
        "requests",
        "daily running total (last sample per UTC day)",
    ),
    ("cost", "output_tokens_daily"): (
        "cost.output_tokens_daily",
        DAILY,
        "tokens",
        "daily running total (last sample per UTC day)",
    ),
    ("cost", "cost_usd_daily"): (
        "cost.usd_daily",
        DAILY,
        "USD",
        "daily running total (last sample per UTC day) — evaluator-aligned id (ops-monitor.py cost.usd_daily)",
    ),
    ("cost", "failed_calls_daily"): (
        "cost.failed_calls",
        DAILY,
        "calls",
        "daily running total (last sample per UTC day) — evaluator-aligned id (ops-monitor.py cost.failed_calls)",
    ),
}

DAILY_TOTAL_KEYS = {
    "requests_daily",
    "output_tokens_daily",
    "cost_usd_daily",
    "failed_calls_daily",
}

# B0 checklist (plan §10.6 "B0 checklist ครบ") — 12 items required.
B0_REQUIRED_IDS = tuple(f"B0-{i}" for i in range(1, 13))
B0_NONPASS_STATUSES = {
    "pending",
    "todo",
    "tbd",
    "missing",
    "fail",
    "failed",
    "blocked",
    "open",
    "not started",
    "not_started",
    "n/a",
    "na",
    "wip",
    "partial",
    "in_progress",
    "in-progress",
}
B0_PASS_TOKENS = (
    "pass",
    "done",
    "complete",
    "completed",
    "green",
    "ok",
    "waived",
    "accepted",
    "approved",
    "✅",
)

# Evaluator-aligned ids that are safe to copy into config.baselines in 5.2.
# The evaluator (scripts/ops-monitor.py) resolves these exact ids in
# relative_cond / baseline_for; any other B-table row is absolute/hard-trigger
# context only and would hit the generic alias fallback (misattributing
# svc="busd") if copied into baselines. See the artifact ``baseline_keys``.
BASELINE_SAFE_EXACT = {
    "queue.pending",
    "cost.requests_daily",
    "cost.output_tokens_daily",
    "cost.usd_daily",
    "cost.failed_calls",
}
BASELINE_SAFE_PREFIXES = ("perf.latency_p95.",)

# Metrics that have no data source in Phase 5.1 — reported as unavailable,
# NEVER counted as pass (plan §10.5 #4/#5, runbook §13 I-11).
STATIC_UNAVAILABLE = [
    {
        "metric": "sec.auth_failures",
        "reason": "no structured durable source in 5.1 (runbook §13 I-11; no auth-failure counter exists) — NOT counted as pass",
    },
    {
        "metric": "health.error_rate",
        "reason": "no structured service error-rate metric in 5.1 (runbook §13) — NOT counted as pass",
    },
    {
        "metric": "sec.secret_scan",
        "reason": "no continuous probe in 5.1 — CI/manual secret-scan evidence only (runbook §13) — NOT counted as pass",
    },
    {
        "metric": "sec.security_incident",
        "reason": "no sample metric in 5.1 — incidents are tracked under the incident path (plan §8) — NOT counted as pass",
    },
    {
        "metric": "res.cpu_pct",
        "reason": "5.1 samples expose cpu_ticks_total (monotonic counter), not cpu_pct — NOT counted as pass",
    },
    {
        "metric": "res.restart_count",
        "reason": "no systemd restart-count probe in 5.1 (uptime_seconds resets are observable only) — NOT counted as pass",
    },
]


# ── helpers ────────────────────────────────────────────────────────────────


class _Validation:
    """Accumulates fail-closed findings."""

    def __init__(self) -> None:
        self.findings: list[str] = []

    def add(self, finding: str) -> None:
        if finding not in self.findings:
            self.findings.append(finding)

    def ok(self) -> bool:
        return not self.findings


def _parse_iso(value) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _iso_z(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _p95(values: list[float]) -> float | None:
    """Nearest-rank p95 — same formula as scripts/ops-monitor.py / loop_runner."""
    if not values:
        return None
    vals = sorted(float(v) for v in values)
    idx = max(0, min(len(vals) - 1, int(0.95 * len(vals) + 0.999999) - 1))
    return vals[idx]


def _p99(values: list[float]) -> float | None:
    if not values:
        return None
    vals = sorted(float(v) for v in values)
    idx = max(0, min(len(vals) - 1, int(0.99 * len(vals) + 0.999999) - 1))
    return vals[idx]


def _r(value):  # round for stable output
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    return round(float(value), 3)


def _is_num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _load_json_file(path: Path) -> tuple[object | None, str | None]:
    if not path.is_file():
        return None, f"file missing: {path}"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"file unreadable: {path}: {exc}"
    try:
        return json.loads(raw.decode("utf-8")), None
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {path}: {exc}"


def _atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + f".tmp.{os.getpid()}")
    try:
        with open(tmp, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def _metric_meta(service: str, key: str) -> tuple[str, str, str, str | None]:
    meta = _META.get((service, key))
    if meta is not None:
        return meta
    # Generic fallback for unknown numeric metrics — never dropped, never guessed.
    unit = "value"
    for suffix, u in (
        ("_mb", "MB"),
        ("_pct", "%"),
        ("_seconds", "s"),
        ("_ms", "ms"),
        ("_ticks", "ticks"),
        ("_count", "count"),
        ("_total", "count"),
    ):
        if key.endswith(suffix):
            unit = u
            break
    return (
        f"{service}.{key}",
        LEVEL,
        unit,
        "unmapped metric key (generic level stats)",
    )


def _b0_status_ok(status) -> bool:
    if not isinstance(status, str) or not status.strip():
        return False
    low = status.strip().lower()
    if low in B0_NONPASS_STATUSES:
        return False
    return any(tok in low for tok in B0_PASS_TOKENS)


def _validate_b0_checklist(path: Path) -> tuple[list[str], dict | None]:
    """Validate the B0-1..B0-12 checklist (plan §10.6 "B0 checklist ครบ").

    Accepts a JSON list of 12 items ``{id, item, status, evidence}`` (or
    ``{"items": [...]}`` / ``{"checklist": [...]}``). Returns (findings, block).
    """
    findings: list[str] = []
    obj, err = _load_json_file(path)
    if err:
        if "missing" in err:
            return [f"b0_checklist_missing: {err}"], None
        return [f"b0_checklist_unreadable: {err}"], None
    raw_items = None
    if isinstance(obj, list):
        raw_items = obj
    elif isinstance(obj, dict):
        for key in ("items", "checklist"):
            if isinstance(obj.get(key), list):
                raw_items = obj[key]
                break
    if raw_items is None:
        return [
            'b0_checklist_invalid: expected a JSON list of 12 items {id,item,status,evidence} or {"items":[...]}'
        ], None

    items: dict[str, dict] = {}
    for idx, it in enumerate(raw_items):
        if not isinstance(it, dict):
            findings.append(f"b0_checklist_invalid: item[{idx}] not an object")
            continue
        iid = it.get("id")
        if not isinstance(iid, str) or not iid.strip():
            findings.append(f"b0_checklist_invalid: item[{idx}] missing id")
            continue
        iid = iid.strip()
        if iid in items:
            findings.append(f"b0_checklist_invalid: duplicate id {iid}")
            continue
        item_txt = it.get("item")
        if not isinstance(item_txt, str) or not item_txt.strip():
            findings.append(f"b0_checklist_incomplete: {iid} missing/empty item")
        status = it.get("status")
        if not isinstance(status, str) or not status.strip():
            findings.append(f"b0_checklist_incomplete: {iid} missing/empty status")
        elif not _b0_status_ok(status):
            findings.append(f"b0_checklist_item_not_pass: {iid} status={status!r}")
        evidence = it.get("evidence")
        ev_ok = (isinstance(evidence, str) and bool(evidence.strip())) or (
            isinstance(evidence, (list, dict)) and bool(evidence)
        )
        if not ev_ok:
            findings.append(f"b0_checklist_incomplete: {iid} missing/empty evidence")
        items[iid] = {
            "id": iid,
            "item": item_txt,
            "status": status,
            "evidence": evidence,
        }

    missing = [i for i in B0_REQUIRED_IDS if i not in items]
    extra = sorted(i for i in items if i not in B0_REQUIRED_IDS)
    if missing:
        findings.append(
            f"b0_checklist_incomplete: missing ids {', '.join(missing)} ({len(items)}/12 present)"
        )
    if extra:
        findings.append(f"b0_checklist_invalid: unexpected ids {', '.join(extra)}")
    if findings:
        return findings, None
    ordered = [items[i] for i in B0_REQUIRED_IDS]
    return [], {
        "path": str(path),
        "sha256": _sha256_file(path),
        "count": len(ordered),
        "all_pass": True,
        "items": ordered,
        "note": "B0-1..B0-12 checklist (PHASE5-PLAN-v0.2 §10.1/§10.6) — required for the E1 baseline artifact",
    }


# ── core ───────────────────────────────────────────────────────────────────


def generate(args) -> tuple[int, dict]:
    """Return (exit_code, payload). Writes artifacts only on full success."""
    v = _Validation()
    root = Path(args.runtime_root).expanduser()

    # 1) window — exactly 7 consecutive UTC dates, inclusive
    try:
        start = date.fromisoformat(args.start_date)
        end = date.fromisoformat(args.end_date)
    except (TypeError, ValueError) as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "exit_code": DAY_EXIT_USAGE,
                    "error": f"bad --start-date/--end-date: {exc}",
                },
                ensure_ascii=False,
            )
        )
        return DAY_EXIT_USAGE, {}
    span = (end - start).days + 1
    if span != 7:
        v.add(f"window_not_7_consecutive_utc_days: {start}..{end} = {span} day(s)")
        dates = []
    else:
        dates = [start + timedelta(days=i) for i in range(7)]
    window_end_exclusive = end + timedelta(days=1)

    if not root.is_dir():
        v.add(f"runtime_root_missing: {root}")
    # Everything above is required before loading anything else.
    if not v.ok():
        return DAY_EXIT_VALIDATION, _fail_payload(v.findings)

    # 2) pin (provenance — plan §10.6 / B0-12)
    pin_path = Path(args.pin).expanduser() if args.pin else root / DEFAULT_PIN_REL
    pin: dict = {}
    pin_sha = None
    pin_obj, pin_err = _load_json_file(pin_path)
    if pin_err:
        v.add(f"pin_unreadable: {pin_err}")
    elif not isinstance(pin_obj, dict):
        v.add("pin_invalid: not a JSON object")
    else:
        pin = pin_obj
        pin_sha = _sha256_file(pin_path)
        if pin.get("schema") != PIN_SCHEMA:
            v.add(f"pin_schema_invalid: {pin.get('schema')!r} != {PIN_SCHEMA!r}")
        for key in PIN_REQUIRED_KEYS:
            val = pin.get(key)
            if not isinstance(val, str) or not val.strip():
                v.add(f"pin_field_missing: {key}")
        try:
            if Path(str(pin.get("runtime_root", ""))).resolve() != root.resolve():
                v.add(
                    f"pin_runtime_root_mismatch: pin={pin.get('runtime_root')!r} root={str(root)!r}"
                )
        except OSError:
            v.add("pin_runtime_root_unresolvable")
        p_ws = _parse_iso(pin.get("window_start"))
        p_we = _parse_iso(pin.get("window_end_exclusive"))
        if (
            p_ws is None
            or p_ws.date() != start
            or (p_ws.hour, p_ws.minute, p_ws.second) != (0, 0, 0)
        ):
            v.add(
                f"pin_window_start_mismatch: pin={pin.get('window_start')!r} expected={start.isoformat()}T00:00:00Z"
            )
        if (
            p_we is None
            or p_we.date() != window_end_exclusive
            or (p_we.hour, p_we.minute, p_we.second) != (0, 0, 0)
        ):
            v.add(
                f"pin_window_end_exclusive_mismatch: pin={pin.get('window_end_exclusive')!r} "
                f"expected={window_end_exclusive.isoformat()}T00:00:00Z"
            )

    # 3) config (services/posture/rules — read-only; sha verified against pin)
    cfg_path = root / "config" / "ops-monitor.json"
    cfg_obj, cfg_err = _load_json_file(cfg_path)
    cfg: dict = {}
    cfg_sha = None
    if cfg_err:
        v.add(f"config_unreadable: {cfg_err}")
    elif not isinstance(cfg_obj, dict) or cfg_obj.get("schema_version") != 1:
        v.add("config_invalid: schema_version must be 1")
    elif not isinstance(cfg_obj.get("services"), list) or not cfg_obj["services"]:
        v.add("config_invalid: services list missing/empty")
    else:
        cfg = cfg_obj
        cfg_sha = _sha256_file(cfg_path)
        pin_cfg_sha = pin.get("config_ops_monitor_sha256")
        if isinstance(pin_cfg_sha, str) and pin_cfg_sha and pin_cfg_sha != cfg_sha:
            v.add(f"config_sha256_mismatch: config={cfg_sha} pin={pin_cfg_sha}")

    if not v.ok():
        return DAY_EXIT_VALIDATION, _fail_payload(v.findings)

    services = [str(s) for s in cfg["services"]]
    posture = cfg.get("posture") if isinstance(cfg.get("posture"), dict) else {}
    collection = (
        cfg.get("collection") if isinstance(cfg.get("collection"), dict) else {}
    )
    thresholds = (
        cfg.get("thresholds") if isinstance(cfg.get("thresholds"), dict) else {}
    )
    coverage_min = float(collection.get("coverage_min_pct", 90))
    interval_minutes = float(collection.get("interval_minutes", 5))

    # 3b) B0-1..B0-12 checklist — REQUIRED for the E1 baseline artifact (plan §10.6
    # "B0 checklist ครบ"). Fail-closed when missing/malformed/incomplete/non-pass.
    b0_path = (
        Path(args.b0_checklist).expanduser()
        if getattr(args, "b0_checklist", None)
        else root / DEFAULT_B0_REL
    )
    b0_findings, b0_block = _validate_b0_checklist(b0_path)
    for finding in b0_findings:
        v.add(finding)

    # 4) optional CEO waivers file (plan §10.5 #2)
    waivers_list: list[dict] = []
    if args.waivers:
        w_path = Path(args.waivers).expanduser()
        w_obj, w_err = _load_json_file(w_path)
        if w_err:
            v.add(f"waivers_unreadable: {w_err}")
        elif not isinstance(w_obj, dict) or not isinstance(w_obj.get("waivers"), list):
            v.add('waivers_invalid: expected {"waivers":[...]}')
        else:
            waivers_list = [w for w in w_obj["waivers"] if isinstance(w, dict)]

    # 5) per-day load + validation
    day_records: list[dict] = []
    samples_by_day: dict[str, list[dict]] = {}
    applied_waivers: list[dict] = []
    blind_per_day: dict[str, int] = {}
    heartbeats: list[dict] = []

    for d in dates:
        day = d.isoformat()
        samples_path = root / "bus" / "monitor" / "samples" / f"{day}.jsonl"
        daily_path = root / "bus" / "monitor" / "daily" / f"{day}.json"
        day_samples: list[dict] = []
        samples_ok = False
        if not samples_path.is_file():
            v.add(f"samples_missing: {day}")
        else:
            try:
                text = samples_path.read_text(encoding="utf-8")
            except OSError as exc:
                v.add(f"samples_unreadable: {day}: {exc}")
                text = None
            if text is not None:
                samples_ok = True
                malformed = 0
                for line in text.splitlines():
                    if not line.strip():
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        malformed += 1
                        continue
                    if (
                        not isinstance(obj, dict)
                        or "service" not in obj
                        or "ts" not in obj
                    ):
                        malformed += 1
                        continue
                    ts = _parse_iso(obj.get("ts"))
                    if ts is None:
                        malformed += 1
                        continue
                    if ts.date() != d:
                        v.add(f"sample_ts_out_of_day: {day}: {obj.get('ts')}")
                    day_samples.append(obj)
                if malformed:
                    v.add(f"samples_malformed: {day}: {malformed} line(s)")
        samples_by_day[day] = day_samples

        daily_obj, daily_err = _load_json_file(daily_path)
        if daily_err:
            v.add(f"daily_unreadable: {day}: {daily_err}")
            continue
        if not isinstance(daily_obj, dict):
            v.add(f"daily_invalid: {day}: not a JSON object")
            continue
        if daily_obj.get("date") != day:
            v.add(f"daily_date_mismatch: {day}: {daily_obj.get('date')!r}")
        day_valid = daily_obj.get("day_valid") is True
        reasons = daily_obj.get("invalid_reasons")
        reasons = [str(r) for r in reasons] if isinstance(reasons, list) else []
        blind_events = daily_obj.get("blind_events")
        blind_events = (
            blind_events
            if isinstance(blind_events, int) and not isinstance(blind_events, bool)
            else 0
        )
        blind_per_day[day] = blind_events
        hb = daily_obj.get("blindcheck_heartbeat")
        heartbeats.append(
            {"date": day, "daily_report": hb if isinstance(hb, dict) else None}
        )

        waiver = None
        for w in waivers_list:
            if w.get("date") != day:
                continue
            approved = w.get("approved_by")
            reason = w.get("reason")
            if approved == "ceo" and isinstance(reason, str) and reason.strip():
                waiver = {
                    "date": day,
                    "approved_by": "ceo",
                    "reason": reason.strip(),
                    "evidence": w.get("evidence"),
                }
                break
            v.add(f"waiver_not_ceo_or_incomplete: {day}: approved_by={approved!r}")

        other_reasons = [
            r
            for r in reasons
            if not (r.startswith("blind_event:") and blind_events > 0)
        ]
        if other_reasons:
            v.add(f"day_invalid: {day}: " + ", ".join(other_reasons))
        if blind_events > 0:
            if waiver is None:
                v.add(
                    f"blind_event_without_ceo_waiver: {day}: blind_events={blind_events}"
                )
            else:
                applied_waivers.append(waiver)
        if not day_valid and not reasons:
            v.add(f"day_valid_false: {day}")
        elif not day_valid and not other_reasons and not (blind_events > 0 and waiver):
            v.add(
                f"day_valid_false: {day}: "
                + ",".join(reasons or ["(no reason recorded)"])
            )

        # coverage per configured service (from the daily aggregate)
        daily_services = (
            daily_obj.get("services")
            if isinstance(daily_obj.get("services"), dict)
            else {}
        )
        day_services: dict[str, dict] = {}
        for svc in services:
            srep = daily_services.get(svc)
            if not isinstance(srep, dict):
                v.add(f"daily_service_missing: {day}: {svc}")
                continue
            expected = srep.get("expected")
            cov_pct = srep.get("coverage_pct")
            cov_ok = srep.get("coverage_ok") is True
            if expected is None:
                # allowed only for N/A posture (app on_demand)
                if not (svc == "app" and posture.get("app") == "on_demand"):
                    v.add(f"daily_expected_missing: {day}: {svc}")
            else:
                if not cov_ok:
                    v.add(f"coverage_not_ok: {day}: {svc}")
                if not _is_num(cov_pct) or cov_pct < coverage_min:
                    v.add(f"coverage_below_{coverage_min:g}: {day}: {svc}: {cov_pct}")
            our_count = sum(1 for s in day_samples if s.get("service") == svc)
            if samples_ok and srep.get("samples") != our_count:
                v.add(
                    f"daily_samples_mismatch: {day}: {svc}: daily={srep.get('samples')} samples={our_count}"
                )
            day_services[svc] = {
                "samples": srep.get("samples"),
                "expected": expected,
                "coverage_pct": cov_pct,
                "coverage_ok": cov_ok,
                "probe_ok": srep.get("probe_ok"),
                "probe_failed": srep.get("probe_failed"),
            }
        day_records.append(
            {
                "date": day,
                "day_valid": day_valid,
                "blind_events": blind_events,
                "waiver_applied": waiver is not None,
                "invalid_reasons": reasons,
                "services": day_services,
                "blindcheck_heartbeat": hb if isinstance(hb, dict) else None,
            }
        )

    # 5b) runtime-commit drift vs Day-1 pin (C3 — plan §10.2 restart-baseline
    # trigger "runtime root commit เปลี่ยน"): every observed repo head_sha must
    # equal pin.runtime_commit; mismatch = fail-closed (exit 1, no artifact).
    observed_heads: set[str] = set()
    for d in dates:
        for s in samples_by_day.get(d.isoformat(), []):
            if s.get("service") != "repo":
                continue
            m = s.get("metrics")
            if isinstance(m, dict):
                h = m.get("head_sha")
                if isinstance(h, str) and h.strip():
                    observed_heads.add(h.strip())
    pin_head = (
        pin.get("runtime_commit")
        if isinstance(pin.get("runtime_commit"), str)
        else None
    )
    if observed_heads and pin_head:
        mismatched = sorted(h for h in observed_heads if h != pin_head)
        if mismatched:
            v.add(
                "repo_head_sha_mismatch_pin: observed="
                + ",".join(mismatched)
                + f" expected(pin.runtime_commit)={pin_head} — runtime commit drift is a "
                "§10.2 restart-baseline trigger (fail-closed)"
            )

    if not v.ok():
        return DAY_EXIT_VALIDATION, _fail_payload(v.findings)

    # 6) optional notes (free-form md/text lines, or JSON list / {"notes":[...]})
    notes: list = []
    if args.notes:
        n_path = Path(args.notes).expanduser()
        if not n_path.is_file():
            return DAY_EXIT_VALIDATION, _fail_payload(
                [f"notes_unreadable: file missing: {n_path}"]
            )
        try:
            raw = n_path.read_text(encoding="utf-8")
        except OSError as exc:
            return DAY_EXIT_VALIDATION, _fail_payload([f"notes_unreadable: {exc}"])
        stripped = raw.strip()
        parsed = None
        if stripped[:1] in "[{":
            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError:
                parsed = None
        if isinstance(parsed, list):
            notes = [n for n in parsed]
        elif isinstance(parsed, dict) and isinstance(parsed.get("notes"), list):
            notes = parsed["notes"]
        else:
            notes = [ln.strip() for ln in raw.splitlines() if ln.strip()]

    now_dt = (
        _parse_iso(args.now)
        if args.now
        else datetime.now(timezone.utc).replace(microsecond=0)
    )
    if now_dt is None:
        print(
            json.dumps(
                {
                    "ok": False,
                    "exit_code": DAY_EXIT_USAGE,
                    "error": f"bad --now: {args.now!r}",
                },
                ensure_ascii=False,
            )
        )
        return DAY_EXIT_USAGE, {}
    generated_at = _iso_z(now_dt)

    # 7) statistics — availability / latency / B table / flags / unavailable
    all_samples: list[dict] = [s for d in dates for s in samples_by_day[d.isoformat()]]
    by_svc: dict[str, list[dict]] = {
        svc: [s for s in all_samples if s.get("service") == svc] for svc in services
    }

    # availability (probe success ratio) per service
    availability: dict[str, dict] = {}
    for svc in services:
        svc_samples = by_svc[svc]
        ok_n = sum(1 for s in svc_samples if s.get("probe_ok") is True)
        total = len(svc_samples)
        expected_total = 0
        expected_na = False
        for rec in day_records:
            exp = rec["services"].get(svc, {}).get("expected")
            if exp is None:
                expected_na = True
            elif _is_num(exp):
                expected_total += int(exp)
        downtime_min = None
        if not expected_na:
            missing_or_failed = max(0, expected_total - ok_n)
            downtime_min = round(missing_or_failed * interval_minutes, 1)
        availability[svc] = {
            "samples": total,
            "probe_ok": ok_n,
            "probe_failed": total - ok_n,
            "probe_success_ratio": _r(ok_n / total) if total else None,
            "probe_success_pct": _r(ok_n / total * 100.0) if total else None,
            "expected_samples": None if expected_na else expected_total,
            "coverage_pct": _r(total / expected_total * 100.0)
            if expected_total
            else None,
            "downtime_estimate_minutes": downtime_min,
            "downtime_estimate_note": (
                "estimate = (expected_samples - probe_ok) × interval_minutes; expected = daily denominator "
                "from daily aggregates (posture-based); report-only"
            ),
        }

    b_table: list[dict] = []
    unavailable: list[dict] = []
    flags: dict[str, dict] = {}
    non_numeric_fields: dict[str, dict] = {}
    seen_by_svc: dict[str, set[str]] = {}

    for svc in services:
        svc_samples = by_svc[svc]
        # latency: probe latency_ms (nearest-rank p95 = B per plan §10.4)
        lat_vals = [
            float(s["latency_ms"]) for s in svc_samples if _is_num(s.get("latency_ms"))
        ]
        lat_metric = f"perf.latency_p95.{svc}"
        if lat_vals:
            b_table.append(
                {
                    "service": svc,
                    "metric": lat_metric,
                    "source_key": "latency_ms",
                    "category": LATENCY,
                    "unit": "ms",
                    "n": len(lat_vals),
                    "B": _r(_p95(lat_vals)),
                    "median": _r(statistics.median(lat_vals)),
                    "p95": _r(_p95(lat_vals)),
                    "p99": _r(_p99(lat_vals)),
                    "min": _r(min(lat_vals)),
                    "max": _r(max(lat_vals)),
                    "b_rule": "B = 7-day p95 of probe latency_ms (plan §10.4 latency)",
                    "note": "B is the p95 column itself",
                }
            )
        else:
            unavailable.append(
                {
                    "metric": lat_metric,
                    "service": svc,
                    "reason": "no numeric latency_ms samples (non-HTTP/process/file probe emits none — see probe_scope)",
                    "counted_as_pass": False,
                }
            )

        # discover metric keys (seen, even if values are null/bool)
        seen_keys: set[str] = set()
        bool_values: dict[str, list[bool]] = {}
        raw_values: dict[str, list] = {}
        for s in svc_samples:
            m = s.get("metrics")
            if not isinstance(m, dict):
                continue
            for k, val in m.items():
                if k == "latency_ms":
                    continue
                seen_keys.add(str(k))
                if isinstance(val, bool):
                    bool_values.setdefault(str(k), []).append(val)
                else:
                    raw_values.setdefault(str(k), []).append(val)

        for key in sorted(seen_keys):
            metric_id, category, unit, note = _metric_meta(svc, key)
            if category == DAILY:  # cost daily running totals → last sample per UTC day
                per_day: dict[str, float] = {}
                for d in dates:
                    day = d.isoformat()
                    best_ts = None
                    best_val = None
                    for s in by_svc[svc]:
                        if s.get("service") != svc:
                            continue
                        m = (
                            s.get("metrics")
                            if isinstance(s.get("metrics"), dict)
                            else {}
                        )
                        val = m.get(key)
                        if not _is_num(val):
                            continue
                        ts = _parse_iso(s.get("ts"))
                        if ts is None or ts.date() != d:
                            continue
                        if best_ts is None or ts >= best_ts:
                            best_ts = ts
                            best_val = float(val)
                    if best_val is not None:
                        per_day[day] = best_val
                vals = [
                    per_day[d.isoformat()] for d in dates if d.isoformat() in per_day
                ]
                if vals:
                    b_table.append(
                        {
                            "service": svc,
                            "metric": metric_id,
                            "source_key": key,
                            "category": DAILY,
                            "unit": unit,
                            "n": len(vals),
                            "B": _r(statistics.median(vals)),
                            "median": _r(statistics.median(vals)),
                            "p95": _r(_p95(vals)),
                            "min": _r(min(vals)),
                            "max": _r(max(vals)),
                            "daily_values": {
                                d: _r(per_day[d]) for d in sorted(per_day)
                            },
                            "b_rule": "B = median of 7 daily totals (last numeric sample per UTC day; plan §10.4 daily totals)",
                            "note": note,
                        }
                    )
                else:
                    unavailable.append(
                        {
                            "metric": metric_id,
                            "service": svc,
                            "reason": "no numeric samples in window",
                            "counted_as_pass": False,
                        }
                    )
                continue

            vals = []
            non_num = 0
            for s in svc_samples:
                m = s.get("metrics") if isinstance(s.get("metrics"), dict) else {}
                val = m.get(key)
                if _is_num(val):
                    vals.append(float(val))
                elif val is None:
                    non_num += 1
            if not vals:
                if (svc, key) not in _META:
                    # Non-metric / non-numeric sample field (string, null-only,
                    # mixed) → context only, NOT a "ตรวจไม่ได้" metric candidate.
                    raw = raw_values.get(key, [])
                    if not raw or all(x is None for x in raw):
                        kind = "null"
                    elif any(isinstance(x, str) for x in raw):
                        kind = "string"
                    else:
                        kind = "mixed"
                    entry: dict = {"kind": kind, "n": len(raw) or len(svc_samples)}
                    if kind == "string":
                        entry["distinct_values"] = sorted(
                            {str(x) for x in raw if isinstance(x, str)}
                        )[:10]
                    non_numeric_fields.setdefault(svc, {})[key] = entry
                    continue
                reason = (
                    f"no numeric samples in window ({non_num} null/non-numeric observation(s))"
                    + (f" — {note}" if note else "")
                )
                unavailable.append(
                    {
                        "metric": metric_id,
                        "service": svc,
                        "reason": reason,
                        "counted_as_pass": False,
                    }
                )
                continue
            if category == ZERO:
                occurrences = sum(1 for x in vals if x != 0)
                b_table.append(
                    {
                        "service": svc,
                        "metric": metric_id,
                        "source_key": key,
                        "category": ZERO,
                        "unit": unit,
                        "n": len(vals),
                        "B": occurrences,
                        "occurrences": occurrences,
                        "non_zero_samples": occurrences,
                        "sum": _r(sum(vals)),
                        "max": _r(max(vals)),
                        "min": _r(min(vals)),
                        "b_rule": "zero-baseline: B = number of non-zero occurrences over window (expected 0; absolute D1 triggers — plan §10.4)",
                        "note": note,
                    }
                )
            else:
                b_table.append(
                    {
                        "service": svc,
                        "metric": metric_id,
                        "source_key": key,
                        "category": LEVEL,
                        "unit": unit,
                        "n": len(vals),
                        "B": _r(statistics.median(vals)),
                        "median": _r(statistics.median(vals)),
                        "p95": _r(_p95(vals)),
                        "min": _r(min(vals)),
                        "max": _r(max(vals)),
                        "b_rule": "B = 7-day median (counter/level; plan §10.4)",
                        "note": note,
                    }
                )

        seen_by_svc[svc] = seen_keys
        if bool_values:
            flags[svc] = {
                k: {
                    "n": len(vals),
                    "true": sum(1 for x in vals if x is True),
                    "all_true": all(vals),
                }
                for k, vals in sorted(bool_values.items())
            }

    # catalog metrics with no observations at all → unavailable (never zero-filled)
    for (svc, key), (metric_id, category, unit, note) in sorted(_META.items()):
        if svc not in seen_by_svc:
            continue
        if key in seen_by_svc[svc]:
            continue
        reason = "no observations in samples (metric key absent in window)"
        if note:
            reason += f" — {note}"
        unavailable.append(
            {
                "metric": metric_id,
                "service": svc,
                "reason": reason,
                "counted_as_pass": False,
            }
        )

    svc_order = {s: i for i, s in enumerate(services)}
    b_table.sort(key=lambda e: (svc_order.get(e["service"], 99), e["metric"]))

    # C2 — evaluator-aligned baseline whitelist (safe to copy into
    # config/baselines in 5.2; everything else is absolute-trigger context).
    safe_map: dict[str, float] = {}
    safe_entries: list[dict] = []
    excluded_entries: list[dict] = []
    for e in b_table:
        metric = e["metric"]
        is_safe = metric in BASELINE_SAFE_EXACT or any(
            metric.startswith(p) for p in BASELINE_SAFE_PREFIXES
        )
        e["safe_to_copy_to_baselines"] = is_safe
        if is_safe and _is_num(e.get("B")):
            safe_map[metric] = e["B"]
            safe_entries.append(
                {
                    "metric": metric,
                    "service": e["service"],
                    "category": e["category"],
                    "B": e["B"],
                }
            )
        else:
            excluded_entries.append(
                {
                    "metric": metric,
                    "service": e["service"],
                    "category": e["category"],
                    "reason": (
                        "absolute/hard-trigger context only — evaluator has no relative lookup; copying "
                        "into config.baselines would hit the generic alias fallback and can misattribute "
                        "svc='busd' (scripts/ops-monitor.py generic baselines loop)"
                    ),
                }
            )
    baseline_keys = {
        "schema": "phase5-baseline-keys/1",
        "note": (
            "Whitelist for populating config.baselines in 5.2. Only safe_to_copy ids are resolved by "
            "the evaluator's relative_cond/baseline_for; all other B-table rows are context or "
            "absolute/hard-trigger only (see composite_mapping) and must NOT be copied into baselines."
        ),
        "evaluator_alignment": (
            "cost.* ids match the evaluator ids exactly (cost.usd_daily, cost.failed_calls, "
            "cost.requests_daily, cost.output_tokens_daily); source_key keeps the original sample "
            "metric key (e.g. cost_usd_daily, failed_calls_daily). perf.latency_p95.<svc> and "
            "queue.pending match exact evaluator lookups."
        ),
        "safe_to_copy": safe_map,
        "safe_to_copy_entries": safe_entries,
        "excluded_from_baselines": excluded_entries,
        "composite_mapping": {
            "queue.failed_dead": {
                "artifact_metrics": ["queue.failed", "queue.dead"],
                "evaluator_use": "absolute hard triggers only (no baseline_for)",
            },
            "work.loop_health": {
                "artifact_metrics": [
                    "work.scheduler_age_seconds",
                    "work.loops_count",
                    "work.loop_failures_total",
                    "work.verdict_fail_count",
                    "work.verdict_not_due_count",
                    "work.watchdog_fail_lines_recent",
                ],
                "evaluator_use": "absolute/delta triggers only (no baseline_for)",
            },
            "health.availability.<svc>": {
                "artifact_location": "coverage.availability[svc] (probe_success_ratio/pct, probe_failed, downtime_estimate_minutes)",
                "evaluator_use": "absolute hard trigger only (availability_fail_consecutive); no baseline_for",
            },
            "sec.auth_failures": {
                "artifact_location": "unavailable (counted_as_pass:false)",
                "evaluator_use": "requires a source or CEO waiver before 5.2 (plan §10.5 #4)",
            },
        },
    }

    for item in STATIC_UNAVAILABLE:
        entry = dict(item)
        entry["counted_as_pass"] = False
        unavailable.append(entry)
    unavailable.sort(key=lambda e: (str(e.get("service", "")), e.get("metric", "")))

    # auto-observed notes (head_sha already matched pin.runtime_commit — C3)
    auto_notes: list[str] = []
    if observed_heads:
        auto_notes.append(
            "repo head_sha observed in samples: "
            + ", ".join(sorted(observed_heads))
            + f" (matches pin.runtime_commit={pin.get('runtime_commit')})"
        )

    # MCP coverage note (plan §10.6 "MCP coverage note") — observed probe_scope
    mcp_scopes: list[str] = []
    for s in by_svc.get("mcp", []):
        m = s.get("metrics") if isinstance(s.get("metrics"), dict) else {}
        sc = m.get("probe_scope")
        if isinstance(sc, str) and sc.strip() and sc.strip() not in mcp_scopes:
            mcp_scopes.append(sc.strip())
    mcp_coverage_note = {
        "observed_probe_scope": sorted(mcp_scopes),
        "note": (
            "MCP probe in 5.1 is process-count/group only — no axis_status(force=true) tool-call probe; "
            "coverage is partial and limited to the axis-status MCP server scope (mcp.* metrics reflect "
            "host process presence only). Do not treat absent MCP tool-call evidence as pass "
            "(plan §10.6 MCP coverage note / runbook §13)."
        ),
    }

    # 8) proposed thresholds v1 — derived ONLY from the B table; never active
    props: list[dict] = []
    for e in b_table:
        if e["category"] in (LEVEL, LATENCY, DAILY):
            p95 = e.get("p95")
            if _is_num(p95) and p95 > 0:
                cap = math.ceil(float(p95) * 1.5 * 1000.0) / 1000.0
                props.append(
                    {
                        "service": e["service"],
                        "metric": e["metric"],
                        "category": e["category"],
                        "baseline_B": e["B"],
                        "p95": e["p95"],
                        "cap_proposal": cap,
                        "warn_proposal": _r(cap / 2.0),
                        "formula": "cap = ceil(p95 × 1.5) (≥ baseline p95 × 1.5); warn = 50% of cap",
                    }
                )
            else:
                props.append(
                    {
                        "service": e["service"],
                        "metric": e["metric"],
                        "category": e["category"],
                        "baseline_B": e["B"],
                        "p95": e.get("p95"),
                        "cap_proposal": None,
                        "warn_proposal": None,
                        "formula": "zero baseline / p95 = 0 → formula gives 0; absolute trigger or CEO/CTO decision needed in 5.2",
                    }
                )
        elif e["category"] == ZERO:
            props.append(
                {
                    "service": e["service"],
                    "metric": e["metric"],
                    "category": ZERO,
                    "baseline_occurrences": e["B"],
                    "cap_proposal": None,
                    "warn_proposal": None,
                    "formula": "zero-baseline — use absolute D1 hard signals (§4.2); no relative band",
                }
            )
    proposed = {
        "status": "proposal_only_not_active",
        "derived_from": "B table only — cap ≥ baseline p95 × 1.5, warn = 50% cap (plan §10.6/§10.8, F-6)",
        "note": "thresholds v1 are NOT active; final values go through §10.9 change control (human PR + CTO + CEO approval) after E1 acceptance",
        "deviation_bands_pct": {
            "needs_fix": thresholds.get("deviation_needs_fix_pct", 30),
            "crisis": thresholds.get("deviation_crisis_pct", 50),
        },
        "entries": props,
    }

    # 9) assemble artifact
    pin_provenance = {
        "path": str(pin_path),
        "sha256": pin_sha,
        "schema": pin.get("schema"),
        "runtime_root": pin.get("runtime_root"),
        "runtime_commit": pin.get("runtime_commit"),
        "runner_commit": pin.get("runner_commit"),
        "main_head_sha": pin.get("main_head_sha"),
        "config_sdlc_loop_sha256": pin.get("config_sdlc_loop_sha256"),
        "config_ops_monitor_sha256": pin.get("config_ops_monitor_sha256"),
        "manifest_sha256": pin.get("manifest_sha256"),
        "window_start": pin.get("window_start"),
        "window_end_exclusive": pin.get("window_end_exclusive"),
        "pinned_at": pin.get("pinned_at"),
        "pinned_by": pin.get("pinned_by"),
        "supersedes": pin.get("supersedes"),
        "pin_copy": pin,
    }

    coverage_days = []
    for rec in day_records:
        coverage_days.append({"date": rec["date"], "services": rec["services"]})

    artifact = {
        "schema": SCHEMA,
        "generated_at": generated_at,
        "maker": args.maker,
        "window": {
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "start_utc": f"{start.isoformat()}T00:00:00Z",
            "end_utc_exclusive": f"{window_end_exclusive.isoformat()}T00:00:00Z",
            "days": 7,
            "dates": [d.isoformat() for d in dates],
        },
        "pin": pin_provenance,
        "config": {
            "path": str(cfg_path),
            "sha256": cfg_sha,
            "pin_sha256": pin.get("config_ops_monitor_sha256"),
            "matches_pin": cfg_sha == pin.get("config_ops_monitor_sha256"),
            "services": services,
            "posture": posture,
            "interval_minutes": interval_minutes,
            "expected_samples_per_service_per_day": collection.get(
                "service_expected_samples_per_day"
            ),
            "app_expected_samples_per_day": collection.get(
                "app_expected_samples_per_day"
            ),
            "coverage_min_pct": coverage_min,
        },
        "coverage": {
            "per_day": coverage_days,
            "availability": availability,
            "denominator_note": (
                f"posture {posture.get('app')!r} for app ({'service' if posture.get('app') == 'service' else 'on-demand'}), "
                f"mcp posture {posture.get('mcp')!r} — 1 service group; expected samples/day per service = "
                f"{collection.get('service_expected_samples_per_day')} "
                f"(interval {interval_minutes:g} min × {int(round(1440 / interval_minutes)) if interval_minutes else 'n/a'} slots); "
                f"7-day expected per service = 7 × daily denominator; coverage_min_pct = {coverage_min:g}"
            ),
        },
        "blind": {
            "events_total": sum(blind_per_day.values()),
            "per_day": blind_per_day,
            "waivers_applied": applied_waivers,
            "heartbeats": [
                {
                    "date": h["date"],
                    "daily_report": h["daily_report"],
                }
                for h in heartbeats
            ],
        },
        # C1 — top-level waivers[] is the plan §10.5 #2 contract read by
        # loop_runner/loops/ops_monitor.py::_load_ceo_waivers from
        # baseline-7d-*.json (same records as blind.waivers_applied).
        "waivers": applied_waivers,
        "b0_checklist": b0_block,
        "baseline_B_table": b_table,
        "baseline_keys": baseline_keys,
        "mcp_coverage_note": mcp_coverage_note,
        "flags": flags,
        "non_numeric_fields": {
            svc: dict(sorted(non_numeric_fields[svc].items()))
            for svc in services
            if non_numeric_fields.get(svc)
        },
        "anomalies_notes": notes + auto_notes,
        "unavailable": unavailable,
        "proposed_thresholds_v1": proposed,
        "conclusion": {
            "days_required": 7,
            "days_valid": len(day_records),
            "dates": [d.isoformat() for d in dates],
            "status": "valid_7_of_7",
            "summary": (
                f"7/7 valid UTC days ({start.isoformat()}..{end.isoformat()}), coverage ≥ {coverage_min:g}% for "
                f"all configured services, blind events "
                f"{'none' if sum(blind_per_day.values()) == 0 else str(sum(blind_per_day.values())) + ' (CEO waiver applied)'}; "
                f"unavailable metrics are listed and NOT counted as pass (plan §10.5 #4/#5)."
            ),
            "blocking_findings": [],
            "acceptance": {
                "status": "pending",
                "note": "acceptance is a separate CEO record (maker ≠ checker, plan §10.6/§10.5 #6) — this artifact is the SRE/monitor baseline report only",
            },
        },
    }

    # 10) write (only after full validation) — JSON, MD, SHA256SUMS.txt
    out_dir = (
        Path(args.out_dir).expanduser() if args.out_dir else root / DEFAULT_OUT_REL
    )
    base = f"baseline-7d-{start.isoformat()}--{end.isoformat()}"
    json_path = out_dir / f"{base}.json"
    md_path = out_dir / f"{base}.md"
    sums_path = out_dir / "SHA256SUMS.txt"
    json_bytes = (json.dumps(artifact, ensure_ascii=False, indent=2) + "\n").encode(
        "utf-8"
    )
    md_bytes = render_markdown(artifact).encode("utf-8")
    json_sha = _sha256_bytes(json_bytes)
    md_sha = _sha256_bytes(md_bytes)
    sums_bytes = f"{json_sha}  {json_path.name}\n{md_sha}  {md_path.name}\n".encode(
        "utf-8"
    )
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        _atomic_write(json_path, json_bytes)
        _atomic_write(md_path, md_bytes)
        _atomic_write(sums_path, sums_bytes)
    except OSError as exc:
        payload = {
            "ok": False,
            "exit_code": DAY_EXIT_WRITE,
            "error": f"write failed: {exc}",
            "artifact_written": False,
        }
        print(json.dumps(payload, ensure_ascii=False))
        return DAY_EXIT_WRITE, payload

    payload = {
        "ok": True,
        "exit_code": 0,
        "window": {"start": start.isoformat(), "end": end.isoformat(), "days": 7},
        "days_valid": len(day_records),
        "files": {
            "json": str(json_path),
            "md": str(md_path),
            "sha256sums": str(sums_path),
        },
        "sha256": {"json": json_sha, "md": md_sha},
        "b_entries": len(b_table),
        "unavailable": len(unavailable),
        "waivers_applied": len(applied_waivers),
        "maker": args.maker,
        "generated_at": generated_at,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0, payload


def _fail_payload(findings: list[str]) -> dict:
    payload = {
        "ok": False,
        "exit_code": DAY_EXIT_VALIDATION,
        "findings": findings,
        "artifact_written": False,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return payload


# ── markdown renderer ──────────────────────────────────────────────────────


def _fmt(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:g}" if value == int(value) else f"{value}"
    return str(value)


def render_markdown(a: dict) -> str:
    w = a["window"]
    pin = a["pin"]
    cfg = a["config"]
    lines: list[str] = []
    add = lines.append
    add(
        f"# 7-Day Baseline Report — {w['start_date']} → {w['end_date']} (Phase 5.2 prep / E1)"
    )
    add("")
    add(
        f"> **Schema:** {a['schema']} · **Generated (UTC):** {a['generated_at']} · **Maker:** {a['maker']} · "
        f"**Status:** proposal only — thresholds NOT active · acceptance pending (separate CEO record, maker ≠ checker)"
    )
    add("")
    add("## Window")
    add("")
    add("| Field | Value |")
    add("|:--|:--|")
    add(f"| Start (UTC) | `{w['start_utc']}` |")
    add(
        f"| End (UTC, inclusive date) | `{w['end_date']}` · exclusive end `{w['end_utc_exclusive']}` |"
    )
    add(f"| Days | {w['days']} — {', '.join(w['dates'])} |")
    add("")
    add("## B0 pin provenance")
    add("")
    add("| Field | Value |")
    add("|:--|:--|")
    add(f"| pin file | `{pin['path']}` |")
    add(f"| pin sha256 | `{pin['sha256']}` |")
    add(f"| runtime_commit | `{pin['runtime_commit']}` |")
    add(f"| runner_commit | `{pin['runner_commit']}` |")
    add(f"| main_head_sha | `{pin['main_head_sha']}` |")
    add(f"| config_sdlc_loop_sha256 | `{pin['config_sdlc_loop_sha256']}` |")
    add(
        f"| config_ops_monitor_sha256 (pin / actual) | `{pin['config_ops_monitor_sha256']}` / `{cfg['sha256']}` (match: {cfg['matches_pin']}) |"
    )
    add(f"| manifest_sha256 | `{pin['manifest_sha256']}` |")
    add(f"| pinned_at / by | `{pin['pinned_at']}` / `{pin['pinned_by']}` |")
    add("")
    add('## B0 checklist (B0-1..B0-12 — plan §10.6 "B0 checklist ครบ")')
    add("")
    b0 = a.get("b0_checklist") or {}
    add(
        f"- checklist `{b0.get('path')}` · sha256 `{b0.get('sha256')}` · "
        f"{b0.get('count')}/12 items · all_pass={b0.get('all_pass')}"
    )
    add("")
    add("| ID | Item | Status | Evidence |")
    add("|:--|:--|:--|:--|")
    for it in b0.get("items") or []:
        add(
            f"| {it.get('id')} | {it.get('item')} | {it.get('status')} | {it.get('evidence')} |"
        )
    add("")
    add("## Coverage — per service per day")
    add("")
    dates = w["dates"]
    add("| Service | " + " | ".join(dates) + " | total coverage | probe ok/failed |")
    add("|:--|" + "|".join([":--:"] * len(dates)) + "|:--:|:--:|")
    avail = a["coverage"]["availability"]
    for svc in cfg["services"]:
        cells = []
        for day in a["coverage"]["per_day"]:
            s = day["services"].get(svc, {})
            cov = s.get("coverage_pct")
            cells.append(f"{_fmt(cov)}% ({s.get('samples')}/{s.get('expected')})")
        av = avail.get(svc, {})
        add(
            f"| {svc} | " + " | ".join(cells) + f" | {_fmt(av.get('coverage_pct'))}% "
            f"| {av.get('probe_ok')}/{av.get('probe_failed')} |"
        )
    add("")
    add(f"_{a['coverage']['denominator_note']}_")
    add("")
    add("Availability (probe success):")
    add("")
    add(
        "| Service | samples | probe_ok | probe_failed | success % | downtime estimate (min) |"
    )
    add("|:--|--:|--:|--:|--:|--:|")
    for svc in cfg["services"]:
        av = avail.get(svc, {})
        add(
            f"| {svc} | {av.get('samples')} | {av.get('probe_ok')} | {av.get('probe_failed')} | "
            f"{_fmt(av.get('probe_success_pct'))} | {_fmt(av.get('downtime_estimate_minutes'))} |"
        )
    add("")
    add("## Blind events / heartbeats / waivers")
    add("")
    add(
        f"- blind events total: **{a['blind']['events_total']}** — per day: {a['blind']['per_day']}"
    )
    add(
        f"- waivers applied: {json.dumps(a['blind']['waivers_applied'], ensure_ascii=False) if a['blind']['waivers_applied'] else 'none'}"
    )
    add("- blind-check heartbeat per day:")
    for hb in a["blind"]["heartbeats"]:
        rep = hb.get("daily_report") or {}
        add(
            f"  - {hb['date']}: last_result={rep.get('last_result')} ts={rep.get('ts')} age_s={rep.get('age_seconds')}"
        )
    add("")
    add(
        "## Waivers (top-level `waivers[]` — plan §10.5 #2 / daily-aggregator contract)"
    )
    add("")
    waivers = a.get("waivers") or []
    if waivers:
        for wv in waivers:
            add(
                f"- `{wv.get('date')}` — approved_by={wv.get('approved_by')} · reason: {wv.get('reason')} · evidence: {wv.get('evidence')}"
            )
        add("")
        add("```json")
        add(json.dumps(waivers, ensure_ascii=False, indent=2))
        add("```")
    else:
        add("- (none — no day required a CEO waiver)")
    add("")
    add("## Baseline B table (per service, metric)")
    add("")
    add(
        "| Service | Metric | Category | B | median | p95 | min | max | n | unit | note |"
    )
    add("|:--|:--|:--|--:|--:|--:|--:|--:|--:|:--|:--|")
    for e in a["baseline_B_table"]:
        note = e.get("note") or ""
        add(
            f"| {e['service']} | `{e['metric']}` | {e['category']} | {_fmt(e['B'])} | {_fmt(e.get('median'))} | "
            f"{_fmt(e.get('p95'))} | {_fmt(e.get('min'))} | {_fmt(e.get('max'))} | {e['n']} | {e.get('unit', '')} | {note} |"
        )
    add("")
    daily = [
        e
        for e in a["baseline_B_table"]
        if e["category"] == "daily_total" and e.get("daily_values")
    ]
    if daily:
        add("Daily totals (cost daily running totals — last sample per UTC day):")
        add("")
        add(
            "| Metric | "
            + " | ".join(e["daily_values"].keys())
            + " | B (median) | max |"
        )
        add("|:--|" + "|".join([":--:"] * len(daily[0]["daily_values"])) + "|--:|--:|")
        for e in daily:
            add(
                f"| `{e['metric']}` | "
                + " | ".join(_fmt(v) for v in e["daily_values"].values())
                + f" | {_fmt(e['B'])} | {_fmt(e.get('max'))} |"
            )
        add("")
    add("## Baseline keys whitelist — 5.2 `config.baselines` (evaluator alignment)")
    add("")
    bk = a["baseline_keys"]
    add(f"- {bk['note']}")
    add(f"- {bk['evaluator_alignment']}")
    add("")
    add("| safe_to_copy metric | service | category | B |")
    add("|:--|:--|:--|--:|")
    for se in bk["safe_to_copy_entries"]:
        add(
            f"| `{se['metric']}` | {se['service']} | {se['category']} | {_fmt(se['B'])} |"
        )
    add("")
    add(
        "Excluded from `baselines` (absolute/hard-trigger context only): "
        + ", ".join(f"`{x['metric']}`" for x in bk["excluded_from_baselines"])
    )
    add("")
    add(
        "Composite mapping (evaluator uses absolute triggers, no `baseline_for`): `"
        + "` · `".join(bk["composite_mapping"].keys())
        + "`"
    )
    add("")
    add("## Anomalies / changes / notes")
    add("")
    if a["anomalies_notes"]:
        for n in a["anomalies_notes"]:
            add(f"- {n if isinstance(n, str) else json.dumps(n, ensure_ascii=False)}")
    else:
        add("- (none recorded — no `--notes` input; no repo head change observed)")
    add("")
    add("## Unavailable metrics (NOT counted as pass — plan §10.5 #4/#5)")
    add("")
    add("| Metric | Service | Reason | counted_as_pass |")
    add("|:--|:--|:--|:--:|")
    for u in a["unavailable"]:
        add(
            f"| `{u.get('metric')}` | {u.get('service', '—')} | {u.get('reason')} | {u.get('counted_as_pass')} |"
        )
    add("")
    mcn = a.get("mcp_coverage_note") or {}
    if mcn:
        add(
            f"- **MCP coverage note:** {mcn.get('note')} Observed `probe_scope`: {mcn.get('observed_probe_scope')}"
        )
        add("")
    nn = a.get("non_numeric_fields") or {}
    if nn:
        add(
            "- non-numeric context fields (string/null sample fields — NOT metric candidates, kept out of `unavailable`): "
            + "; ".join(
                f"{svc}: "
                + ", ".join(f"{k} ({v.get('kind')})" for k, v in fields.items())
                for svc, fields in nn.items()
            )
        )
        add("")
    add("## Proposed thresholds v1 — **proposal only, NOT active**")
    add("")
    p = a["proposed_thresholds_v1"]
    add(f"- status: **{p['status']}** — {p['note']}")
    add(f"- formula: {p['derived_from']}")
    add("")
    add(
        "| Service | Metric | Category | baseline B | p95 | cap proposal | warn proposal |"
    )
    add("|:--|:--|:--|--:|--:|--:|--:|")
    for e in p["entries"]:
        add(
            f"| {e['service']} | `{e['metric']}` | {e['category']} | {_fmt(e.get('baseline_B'))} | {_fmt(e.get('p95'))} | "
            f"{_fmt(e.get('cap_proposal'))} | {_fmt(e.get('warn_proposal'))} |"
        )
    add("")
    c = a["conclusion"]
    add("## Conclusion")
    add("")
    add(f"- **{c['status']}** — {c['summary']}")
    add(f"- acceptance: **{c['acceptance']['status']}** — {c['acceptance']['note']}")
    add("")
    add(
        f"*Generated by `scripts/baseline-report.py` at {a['generated_at']} · maker `{a['maker']}` · read-only inputs*"
    )
    add("")
    return "\n".join(lines)


# ── CLI ────────────────────────────────────────────────────────────────────


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Phase 5.2-prep — generate the 7-day baseline report (E1 artifact) from runtime-root monitoring data (read-only).",
        epilog="Exit codes: 0 ok · 1 validation failure (fail-closed, nothing written) · 2 usage · 3 write error.",
    )
    p.add_argument(
        "--start-date",
        required=True,
        help="window start date (UTC, inclusive) YYYY-MM-DD",
    )
    p.add_argument(
        "--end-date",
        required=True,
        help="window end date (UTC, inclusive) YYYY-MM-DD — window must be exactly 7 consecutive days",
    )
    p.add_argument(
        "--runtime-root",
        default=os.environ.get("SOLOCORP_RUNTIME_ROOT") or DEFAULT_RUNTIME_ROOT,
        help="runtime root (default: $SOLOCORP_RUNTIME_ROOT or %(default)s) — read-only",
    )
    p.add_argument(
        "--out-dir",
        default=None,
        help="artifact output directory (default: <runtime-root>/bus/evidence/sdlc-loop/phase5)",
    )
    p.add_argument(
        "--pin",
        default=None,
        help="B0-12 Day-1 pin JSON (default: <runtime-root>/bus/evidence/2026-12-20/phase5/b0-12-day1-pin.json)",
    )
    p.add_argument(
        "--waivers",
        default=None,
        help='optional CEO waiver JSON: {"waivers":[{date, reason, approved_by:"ceo", evidence}]}',
    )
    p.add_argument(
        "--b0-checklist",
        default=None,
        help=(
            "B0-1..B0-12 checklist JSON (required; default: "
            "<runtime-root>/bus/evidence/sdlc-loop/phase5/phase5-b0-checklist.json) — "
            "list of {id, item, status, evidence}"
        ),
    )
    p.add_argument(
        "--notes",
        default=None,
        help='optional anomalies/notes file (JSON list / {"notes":[...]} / plain text lines)',
    )
    p.add_argument(
        "--now",
        default=None,
        help="fixed UTC ISO timestamp for deterministic output (default: current time)",
    )
    p.add_argument(
        "--maker",
        default="sre",
        help="maker label recorded in the artifact (default: sre)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        rc, _ = generate(args)
    except Exception as exc:  # fail-closed safety net: never half-succeed
        print(
            json.dumps(
                {
                    "ok": False,
                    "exit_code": DAY_EXIT_VALIDATION,
                    "error": f"unexpected error: {type(exc).__name__}: {exc}",
                    "artifact_written": False,
                },
                ensure_ascii=False,
            )
        )
        return DAY_EXIT_VALIDATION
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
