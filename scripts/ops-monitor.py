#!/usr/bin/env python3
"""ops-monitor — SDLC Phase 5 production monitoring (report-only, stdlib only).

Implements I-1 / I-13 / I-14 / I-15 / I-16 / I-4 / I-3 + D1 decision table
(PHASE5-PLAN-v0.2 §4–§6, §10.9).

Subcommands:
  collect    — probes busd/app/MCP/loop_runner/repo/cost and appends samples
  evaluate   — deterministic alert evaluator over committed samples + D1
  blind-check— independent monitor-blind detector (watch-the-watchman, M1)
  ack        — manual ack by role allowlist (event-sourced)
  resolve    — manual resolve by role allowlist (note required)
  record-threshold-change — §10.9 change-control log appender
  validate-config — schema/config validation (exit 0/2)

Guarantees / boundaries:
  * NO external network: loopback HTTP probes only (127.0.0.1/localhost/::1).
  * NO LLM calls. Deterministic stdlib.
  * Report-only: never remediates/restarts/rolls back/merges/deploys.
  * Event-sourced alerts.jsonl (append-only; no mutable status authority).
  * Runtime root pinned via --runtime-root or SOLOCORP_RUNTIME_ROOT
    (default /data/projects/Lab-solocorp-os2.4); paths absolute under root.
  * Delivery via scripts/inbox.py strict mode (assert queues/routes BEFORE
    send; no auto-create; failure -> delivery_failed + exit 3 fail-closed).
  * No secrets in samples/events (scrubbed error strings; derived fields only).

Exit codes:
  collect:     0 ok · 1 probe failure (error samples written) · 2 root/config · 3 write
  evaluate:    0 evaluated · 1 evaluation error (+ event) · 2 config/baseline · 3 delivery failed
  blind-check: 0 ok · 1 blind found (alert written) · 2 root/config · 3 write/deliver
  ack/resolve: 0 ok · 2 invalid usage/unknown alert/role
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

OPS_MONITOR_VERSION = "0.1.0"
DEFAULT_RUNTIME_ROOT = Path("/data/projects/Lab-solocorp-os2.4")
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
DEFAULT_SERVICES = ["busd", "app", "mcp", "loop_runner", "repo", "cost"]
LEVEL_RANK = {"minor": 0, "needs_fix": 1, "major": 2, "crisis": 3, "critical": 4}
SOP05 = {
    "minor": "LOW",
    "needs_fix": "MED",
    "major": "HIGH",
    "crisis": "CRIT",
    "critical": "CRIT",
}
ALLOWED_ACK_ROLES = {"architect", "ceo", "coo", "cybersec", "__human__"}
ALERT_EVENTS = {
    "opened",
    "renotified",
    "acked",
    "resolved",
    "escalated",
    "delivery_failed",
}
EVENT_REQUIRED = {
    "schema_version",
    "ts",
    "event",
    "alert_id",
    "service",
    "metric",
    "level",
    "sop05",
    "actor_role",
}
SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|token|secret|password|authorization)\s*[=:]\s*\S+"
)
SK_RE = re.compile(r"sk-[A-Za-z0-9_-]{8,}")
SECRET_ENV_HINTS = (
    "SOLOCORP_API_KEY",
    "MAXPLUS_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "ELEVENLABS_API_KEY",
)


class OpsConfigError(Exception):
    """Runtime root / config / usage error → exit 2 fail-closed."""


class OpsEvalError(Exception):
    """Evaluation error (corrupt samples etc.) → exit 1 + critical event."""


class OpsWriteError(Exception):
    """Write failure → exit 3."""


# ── time/io helpers ─────────────────────────────────────────────────────


def _parse_now(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(timezone.utc).replace(microsecond=0)
    text = str(raw).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise OpsConfigError(f"invalid --now value: {raw!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(raw) -> datetime | None:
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


def _parse_any_ts(raw) -> datetime | None:
    """Parse aware/naive timestamps (naive = host local time → UTC)."""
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
        dt = dt.astimezone()  # local timezone
    return dt.astimezone(timezone.utc)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _scrub(text: str, limit: int = 300) -> str:
    s = SECRET_RE.sub(r"\1=***", str(text))
    s = SK_RE.sub("***", s)
    for key in SECRET_ENV_HINTS:
        val = os.environ.get(key)
        if val and len(val) > 3:
            s = s.replace(val, "***")
    return s[:limit]


def _atomic_write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    tmp = path.with_name(path.name + f".tmp.{os.getpid()}")
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _append_line_fsync(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(fd, (line.rstrip("\n") + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


@contextmanager
def _file_lock(lock_path: Path, *, nonblocking: bool = True):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lock_path, "a+")
    got = False
    try:
        flags = fcntl.LOCK_EX | (fcntl.LOCK_NB if nonblocking else 0)
        try:
            fcntl.flock(fh.fileno(), flags)
            got = True
        except OSError:
            got = False
        yield got
    finally:
        if got:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        fh.close()


# ── shared alerts lock (C2: atomic alert_id allocation + append) ────────

_ALERTS_LOCK_THREAD = threading.local()
_ALERTS_PATH_LOCKS: dict[str, threading.RLock] = {}
_ALERTS_PATH_GUARD = threading.Lock()


@contextmanager
def _alerts_lock(root: Path):
    """One shared cross-process + cross-thread lock for the alert store.

    Reentrant per-thread (so nested `_append_alert_event` calls inside an
    already-locked alert-model operation do not deadlock); serialized across
    threads via in-process RLock; serialized across processes via flock on
    `<monitor>/.alerts.lock`.
    """
    lock_path = _monitor_dir(root) / ".alerts.lock"
    key = str(lock_path.resolve())
    held = getattr(_ALERTS_LOCK_THREAD, "held", None)
    if held is None:
        held = set()
        _ALERTS_LOCK_THREAD.held = held
    if key in held:
        yield
        return
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with _ALERTS_PATH_GUARD:
        path_lock = _ALERTS_PATH_LOCKS.setdefault(key, threading.RLock())
    with path_lock:
        with open(lock_path, "a+") as lockf:
            fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
            try:
                held.add(key)
                yield
            finally:
                held.discard(key)
                try:
                    fcntl.flock(lockf.fileno(), fcntl.LOCK_UN)
                except OSError:
                    pass


# ── runtime root + config ───────────────────────────────────────────────


def _runtime_root(args) -> Path:
    raw = (
        getattr(args, "runtime_root", None)
        or os.environ.get("SOLOCORP_RUNTIME_ROOT")
        or str(DEFAULT_RUNTIME_ROOT)
    )
    try:
        root = Path(raw).resolve()
    except OSError as exc:
        raise OpsConfigError(f"runtime root invalid: {exc}") from exc
    if not root.is_dir():
        raise OpsConfigError(f"runtime root not found: {root}")
    proc = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--git-dir"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if proc.returncode != 0:
        raise OpsConfigError(f"runtime root is not a git repository: {root}")
    if not (root / "bus").is_dir():
        raise OpsConfigError(f"runtime root missing expected dir: {root / 'bus'}")
    return root


def _config_path(args, root: Path) -> Path:
    raw = getattr(args, "config", None)
    if raw:
        p = Path(raw)
        if not p.is_absolute():
            cand = Path.cwd() / p
            p = cand if cand.exists() else root / p
        return p
    return root / "config" / "ops-monitor.json"


def _validate_local_url(url: str, label: str) -> None:
    if not isinstance(url, str) or not url:
        raise OpsConfigError(f"config: {label}.url invalid")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or (parsed.hostname or "") not in LOCAL_HOSTS:
        raise OpsConfigError(
            f"config: {label}.url must be local-only http://127.0.0.1|localhost|::1 "
            f"(no external network allowed): {url!r}"
        )


def _load_config(path: Path) -> dict:
    if not path.is_file():
        raise OpsConfigError(f"config missing: {path}")
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OpsConfigError(f"config invalid JSON: {exc}") from exc
    if not isinstance(cfg, dict):
        raise OpsConfigError("config must be a JSON object")
    if cfg.get("schema_version") != 1:
        raise OpsConfigError("config.schema_version must be 1")
    services = cfg.get("services")
    if (
        not isinstance(services, list)
        or not services
        or not all(isinstance(s, str) and s.strip() for s in services)
        or len(services) != len(set(services))
    ):
        raise OpsConfigError("config.services must be a non-empty unique string list")
    probes = cfg.get("probes")
    if not isinstance(probes, dict):
        raise OpsConfigError("config.probes must be an object")
    for name in ("busd", "app"):
        probe = probes.get(name, {})
        if not isinstance(probe, dict):
            raise OpsConfigError(f"config.probes.{name} must be an object")
        if probe.get("enabled", True):
            _validate_local_url(probe.get("url", ""), f"probes.{name}")
            timeout = probe.get("timeout_s", 2.0)
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or timeout <= 0
                or timeout > 10
            ):
                raise OpsConfigError(
                    f"config.probes.{name}.timeout_s must be 0<timeout<=10"
                )
    thresholds = cfg.get("thresholds")
    if not isinstance(thresholds, dict):
        raise OpsConfigError("config.thresholds must be an object")
    recipients = cfg.get("recipients")
    if not isinstance(recipients, dict):
        raise OpsConfigError("config.recipients must be an object")
    if "baselines" in cfg and not isinstance(cfg["baselines"], dict):
        raise OpsConfigError("config.baselines must be an object")
    collection = cfg.get("collection", {})
    if not isinstance(collection, dict):
        raise OpsConfigError("config.collection must be an object")
    return cfg


def _cfg_float(cfg: dict, section: str, key: str, default: float) -> float:
    sec = cfg.get(section) or {}
    val = sec.get(key, default) if isinstance(sec, dict) else default
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return float(default)
    return float(val)


def _cfg_section(cfg: dict, *keys, default=None):
    cur = cfg
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


# ── probes ──────────────────────────────────────────────────────────────


def _http_json(url: str, timeout: float) -> dict:
    started = time.perf_counter()
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(
            url, headers={"User-Agent": f"ops-monitor/{OPS_MONITOR_VERSION}"}
        )
        with opener.open(req, timeout=timeout) as resp:
            code = getattr(resp, "status", resp.getcode())
            raw = resp.read(65536)
        ms = round((time.perf_counter() - started) * 1000.0, 1)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            data = None
        ok = 200 <= int(code or 0) < 300 and isinstance(data, dict)
        return {
            "probe_ok": ok,
            "latency_ms": ms,
            "status_code": code,
            "data": data if isinstance(data, dict) else None,
            "error": None
            if ok
            else f"invalid response status={code} json_object={isinstance(data, dict)}",
        }
    except Exception as exc:  # connection refused / timeout / invalid URL
        ms = round((time.perf_counter() - started) * 1000.0, 1)
        return {
            "probe_ok": False,
            "latency_ms": ms,
            "status_code": None,
            "data": None,
            "error": _scrub(f"{type(exc).__name__}: {exc}"),
        }


def _scan_proc(match: str) -> list[dict]:
    proc_root = Path("/proc")
    if not proc_root.is_dir():
        return []
    self_pid = os.getpid()
    out = []
    for entry in proc_root.iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        if pid == self_pid:
            continue
        try:
            raw = (proc_root / str(pid) / "cmdline").read_bytes()
        except (OSError, PermissionError):
            continue
        args = [p.decode("utf-8", "replace") for p in raw.split(b"\0") if p]
        if not args:
            continue
        text = " ".join(args)
        if match not in text:
            continue
        ppid = -1
        try:
            stat = (proc_root / str(pid) / "stat").read_text()
            rp = stat.rfind(")")
            if rp >= 0:
                fields = stat[rp + 2 :].split()
                ppid = int(fields[1])
        except (OSError, ValueError, IndexError):
            pass
        try:
            cwd = os.readlink(f"/proc/{pid}/cwd")
        except OSError:
            cwd = "(unavailable)"
        out.append({"pid": pid, "ppid": ppid, "cwd": cwd, "cmd": text[:200]})
    out.sort(key=lambda p: (p["ppid"], p["cwd"], p["pid"]))
    return out


def _proc_rss_mb(pids: list[int]) -> float | None:
    total_kb = 0
    seen = 0
    for pid in pids:
        try:
            status = Path(f"/proc/{pid}/status").read_text()
        except OSError:
            continue
        for line in status.splitlines():
            if line.startswith("VmRSS:"):
                try:
                    total_kb += int(line.split()[1])
                    seen += 1
                except (IndexError, ValueError):
                    pass
                break
    if seen == 0:
        return None
    return round(total_kb / 1024.0, 1)


def _proc_cpu_ticks(pids: list[int]) -> int | None:
    total = 0
    seen = 0
    for pid in pids:
        try:
            stat = Path(f"/proc/{pid}/stat").read_text()
        except OSError:
            continue
        rp = stat.rfind(")")
        if rp < 0:
            continue
        fields = stat[rp + 2 :].split()
        try:
            total += int(fields[11]) + int(fields[12])  # utime + stime
            seen += 1
        except (IndexError, ValueError):
            continue
    return total if seen else None


def _sample(
    service: str, ts: str, probe_ok: bool, latency_ms, metrics: dict, error=None
) -> dict:
    obj = {
        "schema_version": 1,
        "ts": ts,
        "service": service,
        "probe_ok": bool(probe_ok),
        "latency_ms": latency_ms,
        "metrics": metrics,
        "collector": "ops-monitor",
        "collector_version": OPS_MONITOR_VERSION,
    }
    if error:
        obj["error"] = _scrub(str(error))
    return obj


def _probe_http_service(cfg: dict, name: str, ts: str) -> dict:
    probe = cfg.get("probes", {}).get(name, {})
    if not probe.get("enabled", True):
        return _sample(name, ts, True, None, {"skipped": True, "probe_disabled": True})
    res = _http_json(probe.get("url", ""), float(probe.get("timeout_s", 2.0)))
    data = res.get("data") if isinstance(res.get("data"), dict) else {}
    if name == "busd":
        db = data.get("db") if isinstance(data.get("db"), dict) else {}
        metrics = {
            "status": data.get("status"),
            "queue_pending": db.get("queue_pending"),
            "queue_failed": db.get("queue_failed"),
            "queue_dead": db.get("queue_dead"),
            "facts_count": data.get("facts_count"),
            "routing_rules": data.get("routing_rules"),
            "rules_in_sync": data.get("rules_in_sync"),
            "oldest_routed_age_seconds": data.get("oldest_routed_age_seconds"),
            "uptime_seconds": data.get("uptime_seconds"),
            "version": data.get("version"),
            "status_code": res.get("status_code"),
        }
        pids = [p["pid"] for p in _scan_proc("central_bus.main:app")]
        metrics["process_count"] = len(pids)
        metrics["rss_mb"] = _proc_rss_mb(pids)
        metrics["cpu_ticks_total"] = _proc_cpu_ticks(pids)
        # loops_active is a placeholder (always 0) — never emitted as a signal
        return _sample(
            "busd", ts, res["probe_ok"], res["latency_ms"], metrics, res.get("error")
        )
    if name == "app":
        modules = data.get("modules") if isinstance(data.get("modules"), dict) else {}
        pids = [p["pid"] for p in _scan_proc("solocorp_app")]
        metrics = {
            "status": data.get("status"),
            "app_version": data.get("app_version"),
            "provider_state": data.get("provider_state"),
            "registry_valid": data.get("registry_valid"),
            "modules_total": modules.get("total"),
            "modules_enabled": modules.get("enabled"),
            "modules_disabled": modules.get("disabled"),
            "modules_connected": modules.get("connected"),
            "modules_error": modules.get("error"),
            "process_count": len(pids),
            "rss_mb": _proc_rss_mb(pids),
            "cpu_ticks_total": _proc_cpu_ticks(pids),
            "status_code": res.get("status_code"),
        }
        return _sample(
            "app", ts, res["probe_ok"], res["latency_ms"], metrics, res.get("error")
        )
    return _sample(
        name,
        ts,
        res["probe_ok"],
        res["latency_ms"],
        {"status_code": res.get("status_code")},
        res.get("error"),
    )


def _probe_mcp(cfg: dict, ts: str) -> dict:
    probe = cfg.get("probes", {}).get("mcp", {})
    if not probe.get("enabled", True):
        return _sample("mcp", ts, True, None, {"skipped": True, "probe_disabled": True})
    match = str(probe.get("match", "axis_mcp"))
    procs = _scan_proc(match)
    groups = {(p["ppid"], p["cwd"]) for p in procs}
    by_module: dict[str, int] = {}
    duplicates = 0
    for g in groups:
        mods = {}
        for p in procs:
            if (p["ppid"], p["cwd"]) == g:
                mods[p["cmd"].split()[0] if p["cmd"] else "?"] = (
                    mods.get(p["cmd"].split()[0] if p["cmd"] else "?", 0) + 1
                )
        duplicates += sum(1 for v in mods.values() if v > 1)
    metrics = {
        "mcp_processes": len(procs),
        "mcp_groups": len(groups),
        "mcp_duplicates": duplicates,
        "probe_scope": "process-only (axis_status tool-call partial coverage; see runbook)",
    }
    return _sample("mcp", ts, True, None, metrics, None)


def _probe_loop_runner(root: Path, ts: str, now: datetime) -> dict:
    db = root / "loop_runner" / "state.db"
    metrics: dict = {
        "state_db_present": db.is_file(),
        "scheduler_present": False,
        "scheduler_age_seconds": None,
        "loops_count": 0,
        "loop_failures_total": 0,
        "loop_failures_new": None,
        "verdict_fail_count": 0,
        "verdict_not_due_count": 0,
        "watchdog_fail_lines_recent": None,
    }
    if not db.is_file():
        return _sample("loop_runner", ts, False, None, metrics, "state.db missing")
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
        try:
            rows = conn.execute(
                "SELECT id, last_run, last_result, failures FROM loops"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return _sample(
            "loop_runner", ts, False, None, metrics, f"state.db unreadable: {exc}"
        )
    metrics["loops_count"] = len(rows)
    failures_total = 0
    for loop_id, last_run, _last_result, failures in rows:
        try:
            failures_total += int(failures or 0)
        except (TypeError, ValueError):
            pass
        if loop_id == "__scheduler__":
            metrics["scheduler_present"] = True
            lr = _parse_any_ts(last_run)
            if lr is not None:
                metrics["scheduler_age_seconds"] = round((now - lr).total_seconds(), 1)
    metrics["loop_failures_total"] = failures_total
    verdict_dir = root / "bus" / "verdicts"
    day = now.astimezone(timezone.utc).date().isoformat()
    vfile = verdict_dir / f"{day}.jsonl"
    if vfile.is_file():
        try:
            for line in vfile.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                v = json.loads(line).get("verdict")
                if v == "FAIL":
                    metrics["verdict_fail_count"] += 1
                elif v == "NOT_DUE":
                    metrics["verdict_not_due_count"] += 1
        except (OSError, json.JSONDecodeError):
            pass
    wlog = root / "logs" / "watchdog_cron.log"
    if wlog.is_file():
        try:
            tail = wlog.read_text(encoding="utf-8", errors="replace").splitlines()[
                -200:
            ]
            metrics["watchdog_fail_lines_recent"] = sum(
                1 for ln in tail if "[FAIL]" in ln
            )
        except OSError:
            pass
    return _sample("loop_runner", ts, True, None, metrics, None)


def _probe_repo(root: Path, ts: str) -> dict:
    metrics: dict = {
        "head_sha": None,
        "dirty_count": None,
        "disk_free_pct": None,
        "freshness_exit": None,
        "freshness_script_present": False,
        "ci_evidence_mode": "recorded-local-only",
    }
    errors = []
    head_proc = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    git_ok = head_proc.returncode == 0
    if git_ok:
        metrics["head_sha"] = head_proc.stdout.strip()
    else:
        errors.append("git rev-parse HEAD failed")
    status_proc = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if status_proc.returncode == 0:
        metrics["dirty_count"] = len(
            [ln for ln in status_proc.stdout.splitlines() if ln.strip()]
        )
    else:
        errors.append("git status failed")
    try:
        usage = shutil.disk_usage(root)
        if usage.total > 0:
            metrics["disk_free_pct"] = round(usage.free / usage.total * 100.0, 2)
    except OSError as exc:
        errors.append(f"disk_usage failed: {exc}")
    script = root / "scripts" / "validate-rehearsal-freshness.py"
    if script.is_file():
        metrics["freshness_script_present"] = True
        try:
            proc = subprocess.run(
                [sys.executable, str(script), "--root", str(root)],
                capture_output=True,
                text=True,
                timeout=20,
            )
            metrics["freshness_exit"] = proc.returncode
        except (OSError, subprocess.SubprocessError) as exc:
            errors.append(f"freshness failed: {exc}")
    else:
        errors.append("freshness script missing")
    return _sample("repo", ts, git_ok, None, metrics, "; ".join(errors) or None)


def _probe_cost(root: Path, ts: str, now: datetime) -> dict:
    ledger = root / "bus" / "system" / "token-ledger.jsonl"
    quota = root / "bus" / "system" / "llm_quota.json"
    metrics: dict = {
        "ledger_present": ledger.is_file(),
        "requests_daily": 0,
        "output_tokens_daily": 0,
        "cost_usd_daily": 0.0,
        "failed_calls_daily": 0,
        "quota_locked": False,
        "quota_stale_file": False,
        "quota_reason": None,
        "quota_model": None,
    }
    errors = []
    if ledger.is_file():
        today = now.astimezone(timezone.utc).date()
        try:
            for line in ledger.read_text(
                encoding="utf-8", errors="replace"
            ).splitlines():
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(entry, dict):
                    continue
                ets = _parse_any_ts(entry.get("ts") or entry.get("timestamp"))
                if ets is None or ets.date() != today:
                    continue
                ok = entry.get("ok", True)
                req = entry.get("requests")
                if isinstance(req, bool) or not isinstance(req, int):
                    req = 1 if ok else 0
                metrics["requests_daily"] += req
                try:
                    metrics["output_tokens_daily"] += int(entry.get("output") or 0)
                except (TypeError, ValueError):
                    pass
                try:
                    metrics["cost_usd_daily"] += float(entry.get("cost") or 0)
                except (TypeError, ValueError):
                    pass
                if ok is False:
                    metrics["failed_calls_daily"] += 1
            metrics["cost_usd_daily"] = round(metrics["cost_usd_daily"], 6)
        except OSError as exc:
            errors.append(f"ledger unreadable: {exc}")
    else:
        errors.append("ledger missing")
    if quota.is_file():
        try:
            q = json.loads(quota.read_text(encoding="utf-8"))
            if isinstance(q, dict):
                until = q.get("locked_until_ms")
                now_ms = int(now.timestamp() * 1000)
                if isinstance(until, (int, float)) and not isinstance(until, bool):
                    locked = int(until) > now_ms
                    metrics["quota_locked"] = bool(locked)
                    metrics["quota_stale_file"] = not bool(locked)
                metrics["quota_reason"] = q.get("reason")
                metrics["quota_model"] = q.get("model")
        except (OSError, json.JSONDecodeError):
            errors.append("quota unreadable")
    else:
        metrics["quota_stale_file"] = False
    return _sample(
        "cost",
        ts,
        ledger.is_file() and not errors,
        None,
        metrics,
        "; ".join(errors) or None,
    )


# ── samples / events store ──────────────────────────────────────────────


def _monitor_dir(root: Path) -> Path:
    return root / "bus" / "monitor"


def _samples_dir(root: Path) -> Path:
    return _monitor_dir(root) / "samples"


def _alerts_path(root: Path) -> Path:
    return _monitor_dir(root) / "alerts.jsonl"


def _heartbeat_paths(root: Path):
    mon = _monitor_dir(root)
    return mon / "collector-heartbeat.json", mon / "blindcheck-heartbeat.json"


def _read_json_optional(path: Path):
    if not path.is_file():
        return None, "missing"
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, json.JSONDecodeError) as exc:
        return None, str(exc)


def _iter_sample_lines(root: Path):
    paths = []
    sdir = _samples_dir(root)
    if sdir.is_dir():
        paths.extend(sorted(sdir.glob("*.jsonl")))
    legacy = _monitor_dir(root) / "samples.jsonl"
    if legacy.is_file():
        paths.append(legacy)
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if line.strip():
                yield path, lineno, line


def _load_samples(root: Path) -> list[dict]:
    samples = []
    for path, lineno, line in _iter_sample_lines(root):
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise OpsEvalError(f"corrupt sample {path.name}:{lineno}: {exc}") from exc
        if not isinstance(obj, dict) or "ts" not in obj or "service" not in obj:
            raise OpsEvalError(f"invalid sample {path.name}:{lineno}")
        dt = _parse_ts(obj.get("ts"))
        if dt is None:
            raise OpsEvalError(f"invalid sample ts {path.name}:{lineno}")
        obj["_dt"] = dt
        samples.append(obj)
    samples.sort(key=lambda s: (s["_dt"], str(s.get("service"))))
    return samples


def _read_events(root: Path) -> list[dict]:
    path = _alerts_path(root)
    if not path.is_file():
        return []
    events = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise OpsEvalError(f"alerts.jsonl unreadable: {exc}") from exc
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise OpsEvalError(f"alerts.jsonl corrupt line {lineno}: {exc}") from exc
        if isinstance(obj, dict):
            events.append(obj)
    return events


def _append_alert_event(root: Path, event: dict) -> None:
    if event.get("event") not in ALERT_EVENTS:
        raise OpsEvalError(f"invalid alert event: {event.get('event')!r}")
    required = {
        "schema_version",
        "ts",
        "event",
        "alert_id",
        "service",
        "metric",
        "level",
        "sop05",
        "actor_role",
    }
    missing = required - set(event)
    if missing:
        raise OpsEvalError(f"alert event missing fields: {sorted(missing)}")
    path = _alerts_path(root)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with _alerts_lock(root):
            _append_line_fsync(path, json.dumps(event, ensure_ascii=False))
    except OSError as exc:
        raise OpsWriteError(f"cannot append alert event: {exc}") from exc


def _next_alert_id(root: Path, ts: str) -> str:
    dt = _parse_ts(ts)
    day = (dt or datetime.now(timezone.utc)).strftime("%Y%m%d")
    prefix = f"ALERT-{day}-"
    max_n = 0
    for ev in _read_events(root):
        aid = ev.get("alert_id")
        if isinstance(aid, str) and aid.startswith(prefix):
            try:
                max_n = max(max_n, int(aid[len(prefix) :]))
            except ValueError:
                pass
    return f"{prefix}{max_n + 1:02d}"


def _fold_alerts(events: list[dict]) -> dict[str, dict]:
    alerts: dict[str, dict] = {}
    for ev in events:
        aid = ev.get("alert_id")
        if not isinstance(aid, str):
            continue
        event = ev.get("event")
        ts = ev.get("ts")
        if event == "opened":
            alerts[aid] = {
                "alert_id": aid,
                "service": ev.get("service"),
                "metric": ev.get("metric"),
                "level": ev.get("level"),
                "sop05": ev.get("sop05"),
                "opened_ts": ts,
                "last_event_ts": ts,
                "last_notified_ts": ts,
                "last_renotify_ts": ts,
                "sla_start_ts": ts,
                "acked": False,
                "acked_ts": None,
                "resolved": False,
                "resolved_ts": None,
                "delivery_failed_streak": 0,
                "pending_delivery": False,
                "last_delivery_error": None,
                "no_ack_escalated": False,
                "events": [ev],
            }
            continue
        if aid not in alerts:
            # event for unknown alert (should not happen) — create minimal placeholder
            if event in ("escalated", "renotified", "delivery_failed"):
                alerts[aid] = {
                    "alert_id": aid,
                    "service": ev.get("service"),
                    "metric": ev.get("metric"),
                    "level": ev.get("level"),
                    "sop05": ev.get("sop05"),
                    "opened_ts": ts,
                    "last_event_ts": ts,
                    "last_notified_ts": ts,
                    "last_renotify_ts": ts,
                    "sla_start_ts": ts,
                    "acked": False,
                    "acked_ts": None,
                    "resolved": False,
                    "resolved_ts": None,
                    "delivery_failed_streak": 0,
                    "pending_delivery": False,
                    "last_delivery_error": None,
                    "no_ack_escalated": False,
                    "events": [],
                }
            else:
                continue
        a = alerts[aid]
        a["events"].append(ev)
        a["last_event_ts"] = ts
        if event == "acked":
            a["acked"] = True
            a["acked_ts"] = ts
        elif event == "resolved":
            a["resolved"] = True
            a["resolved_ts"] = ts
        elif event == "renotified":
            a["last_notified_ts"] = ts
            a["last_renotify_ts"] = ts
            if ev.get("delivered_to") or ev.get("message_id"):
                a["pending_delivery"] = False
                a["delivery_failed_streak"] = 0
        elif event == "delivery_failed":
            a["delivery_failed_streak"] = int(a.get("delivery_failed_streak", 0)) + 1
            a["pending_delivery"] = True
            a["last_delivery_error"] = ev.get("error")
        elif event == "escalated":
            old_level = a.get("level")
            new_level = ev.get("to_level") or ev.get("level") or old_level
            a["level"] = new_level
            a["sop05"] = SOP05.get(new_level, a.get("sop05"))
            if ev.get("delivered_to") or ev.get("message_id"):
                a["pending_delivery"] = False
                a["delivery_failed_streak"] = 0
            a["last_notified_ts"] = ts
            if ev.get("reason") == "no-ack-sla":
                a["no_ack_escalated"] = True
            if new_level != old_level:
                a["sla_start_ts"] = ts
                a["acked"] = False
                a["acked_ts"] = None
                a["no_ack_escalated"] = False
            if a.get("resolved"):
                # flapping re-attach: same alert reactivated via escalated (no new opened)
                a["resolved"] = False
                a["resolved_ts"] = None
    return alerts


def _active_alerts(alerts: dict[str, dict]) -> dict[tuple[str, str], dict]:
    active = {}
    for aid, a in alerts.items():
        if a.get("resolved"):
            continue
        key = (str(a.get("service")), str(a.get("metric")))
        cur = active.get(key)
        if cur is None or str(a.get("opened_ts") or "") >= str(
            cur.get("opened_ts") or ""
        ):
            active[key] = a
    return active


def _recipients_for(cfg: dict, level: str, service: str, metric: str) -> list[str]:
    rec = cfg.get("recipients") if isinstance(cfg.get("recipients"), dict) else {}
    targets = list(rec.get(level) or [])
    if str(metric).startswith("sec.") or service == "security":
        for t in rec.get("security_extra") or []:
            if t not in targets:
                targets.append(t)
    return targets


def _deliver(
    root: Path, cfg: dict, *, recipients: list[str], subject: str, body: str
) -> dict:
    """Deliver to inbox via scripts/inbox.py strict mode (assert queues/routes first)."""
    if not recipients:
        return {"ok": True, "delivered_to": [], "message_ids": [], "error": None}
    rec_cfg = cfg.get("recipients") if isinstance(cfg.get("recipients"), dict) else {}
    allowed_targets = set(
        rec_cfg.get("allowed_targets")
        or ["architect", "ceo", "coo", "cybersec", "__human__"]
    )
    sender = str(rec_cfg.get("sender") or "ceo")
    inbox_root = root / "bus" / "inbox"
    queues_dir = inbox_root / "queues"
    routes_path = inbox_root / "config" / "routes.json"
    if not queues_dir.is_dir():
        return {
            "ok": False,
            "delivered_to": [],
            "message_ids": [],
            "error": f"queues_missing:{queues_dir}",
        }
    if not routes_path.is_file():
        return {
            "ok": False,
            "delivered_to": [],
            "message_ids": [],
            "error": f"routes_missing:{routes_path}",
        }
    try:
        raw = json.loads(routes_path.read_text(encoding="utf-8"))
        routes = raw.get("routes") if isinstance(raw, dict) else None
        if not isinstance(routes, dict):
            raise ValueError("routes object missing")
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return {
            "ok": False,
            "delivered_to": [],
            "message_ids": [],
            "error": f"routes_invalid:{exc}",
        }
    for target in recipients:
        if target not in allowed_targets:
            return {
                "ok": False,
                "delivered_to": [],
                "message_ids": [],
                "error": f"invalid_target:{target}",
            }
        allowed_routes = routes.get(sender)
        if not isinstance(allowed_routes, list) or not (
            "__all__" in allowed_routes
            or target in allowed_routes
            or target == "__all__"
        ):
            return {
                "ok": False,
                "delivered_to": [],
                "message_ids": [],
                "error": f"route_not_allowed:{sender}->{target}",
            }
    inbox_script = Path(__file__).resolve().parent / "inbox.py"
    env = os.environ.copy()
    env["SOLOCORP_RUNTIME_ROOT"] = str(root)
    env["SOLOCORP_INBOX_STRICT"] = "1"
    delivered: list[str] = []
    mids: list[str] = []
    errors: list[str] = []
    clean_body = _scrub(body, limit=1800)
    for target in recipients:
        try:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(inbox_script),
                    "send",
                    sender,
                    target,
                    subject[:180],
                    clean_body,
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(root),
            )
        except (OSError, subprocess.SubprocessError) as exc:
            errors.append(f"{target}:{_scrub(str(exc), 120)}")
            continue
        if proc.returncode != 0:
            detail = _scrub(
                (proc.stderr or proc.stdout or "send failed").strip().splitlines()[-1],
                120,
            )
            errors.append(f"{target}:{detail}")
            continue
        m = re.search(r"msg-\d+-\d+", proc.stdout or "")
        if not m:
            errors.append(f"{target}:no_message_id")
            continue
        delivered.append(target)
        mids.append(m.group(0))
    if errors:
        return {
            "ok": False,
            "delivered_to": delivered,
            "message_ids": mids,
            "error": "; ".join(errors),
        }
    return {"ok": True, "delivered_to": delivered, "message_ids": mids, "error": None}


def _delivery_fields(result: dict) -> dict:
    mids = result.get("message_ids") or []
    out = {
        "delivered_to": list(result.get("delivered_to") or []),
        "message_id": ",".join(mids) if mids else None,
        "message_ids": mids,
    }
    if not result.get("ok"):
        out["delivery_error"] = result.get("error")
    return out


# ── condition builder (D1 single source §4.3) ───────────────────────────


def _p95(values: list[float]) -> float | None:
    if not values:
        return None
    vals = sorted(float(v) for v in values)
    idx = max(0, min(len(vals) - 1, int(0.95 * len(vals) + 0.999999) - 1))
    return vals[idx]


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    return float(statistics.median([float(v) for v in values]))


def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


def _make_cond(
    service: str,
    metric: str,
    level: str,
    band: str,
    value,
    baseline,
    deviation_pct,
    sustain_count: int,
    window_start: str,
    reason: str,
    hard: bool = False,
) -> dict:
    return {
        "service": service,
        "metric": metric,
        "level": level,
        "sop05": SOP05[level],
        "snapshot": {
            "value": value,
            "baseline": baseline,
            "deviation_pct": None
            if deviation_pct is None
            else round(float(deviation_pct), 2),
            "band": band,
            "sustain_count": int(sustain_count),
            "window_start": window_start,
        },
        "reason": reason,
        "hard": hard,
    }


def _pick_stronger(conditions: dict, key: tuple[str, str], cond: dict | None) -> None:
    if cond is None:
        return
    cur = conditions.get(key)
    if cur is None or LEVEL_RANK[cond["level"]] >= LEVEL_RANK[cur["level"]]:
        conditions[key] = cond


def _build_conditions(
    samples: list[dict], cfg: dict, now: datetime
) -> dict[tuple[str, str], dict]:
    collection = (
        cfg.get("collection") if isinstance(cfg.get("collection"), dict) else {}
    )
    window_min = float(collection.get("window_minutes", 30))
    W = window_min * 60.0
    renotify_min = float(collection.get("renotify_minutes", 30))
    th = cfg.get("thresholds") if isinstance(cfg.get("thresholds"), dict) else {}
    dev_nf = float(th.get("deviation_needs_fix_pct", 30))
    dev_cr = float(th.get("deviation_crisis_pct", 50))
    sustain_cfg = th.get("sustain") if isinstance(th.get("sustain"), dict) else {}
    default_sustain = int(th.get("sustain_windows_default", 2))
    hard_cfg = (
        th.get("hard_signals") if isinstance(th.get("hard_signals"), dict) else {}
    )
    baselines = cfg.get("baselines") if isinstance(cfg.get("baselines"), dict) else {}
    services = cfg.get("services") or DEFAULT_SERVICES
    now_epoch = now.timestamp()
    win_start_dt = now - timedelta(seconds=W)
    window_start_iso = _iso(win_start_dt)

    by_svc: dict[str, list[dict]] = {}
    for s in samples:
        dt = s.get("_dt")
        if dt is None or dt > now:
            continue
        by_svc.setdefault(str(s.get("service")), []).append(s)

    def recent(svc: str):
        return [
            s
            for s in by_svc.get(svc, [])
            if (now_epoch - s["_dt"].timestamp()) < W
            and (s["_dt"].timestamp() <= now_epoch)
        ]

    def prev_window(svc: str):
        return [
            s
            for s in by_svc.get(svc, [])
            if W <= (now_epoch - s["_dt"].timestamp()) < 2 * W
        ]

    def baseline_for(metric: str, svc: str | None = None):
        for key in (metric, metric.replace("<svc>", svc or ""), metric.split(".")[-1]):
            v = baselines.get(key)
            n = _num(v)
            if n is not None:
                return n
        if svc:
            for key, v in baselines.items():
                if key.startswith(metric.split(".")[0] + ".") and key.endswith(
                    "." + svc
                ):
                    n = _num(v)
                    if n is not None:
                        return n
        return None

    def sustain_needed(metric: str, svc: str | None = None) -> int:
        for key in (metric, metric.replace("<svc>", svc or ""), metric.split(".")[0]):
            if key in sustain_cfg:
                try:
                    return max(1, int(sustain_cfg[key]))
                except (TypeError, ValueError):
                    pass
        return max(1, default_sustain)

    def relative_cond(
        svc: str, metric: str, value: float | None, prev_value: float | None
    ) -> dict | None:
        if value is None:
            return None
        b = baseline_for(metric, svc)
        if b is None or b <= 0:
            return None
        d = (value - b) / b * 100.0
        if d >= dev_cr:
            return _make_cond(
                svc,
                metric,
                "crisis",
                "D1-3",
                value,
                b,
                d,
                1,
                window_start_iso,
                f"deviation {d:.1f}% >= {dev_cr:g}%",
            )
        if d >= dev_nf:
            prev_d = None
            if prev_value is not None:
                prev_d = (prev_value - b) / b * 100.0
            need = sustain_needed(metric, svc)
            sustained = prev_d is not None and prev_d >= dev_nf
            if sustained and need <= 2:
                return _make_cond(
                    svc,
                    metric,
                    "major",
                    "D1-2",
                    value,
                    b,
                    d,
                    2,
                    window_start_iso,
                    f"deviation {d:.1f}% sustained 2 windows",
                )
            return _make_cond(
                svc,
                metric,
                "needs_fix",
                "D1-1",
                value,
                b,
                d,
                1,
                window_start_iso,
                f"deviation {d:.1f}% (window 1 / not sustained)",
            )
        return None

    conditions: dict[tuple[str, str], dict] = {}

    # 1) health availability + latency per service
    fail_consec = int(hard_cfg.get("availability_fail_consecutive", 2))
    for svc in services:
        rec = recent(svc)
        if not rec:
            continue
        # trailing consecutive probe failures
        streak = 0
        for s in reversed(rec):
            if s.get("probe_ok") is False:
                streak += 1
            else:
                break
        if streak >= fail_consec:
            _pick_stronger(
                conditions,
                (svc, f"health.availability.{svc}"),
                _make_cond(
                    svc,
                    f"health.availability.{svc}",
                    "critical",
                    "hard",
                    streak,
                    None,
                    None,
                    streak,
                    window_start_iso,
                    f"service down: {streak} consecutive probe failures",
                    hard=True,
                ),
            )
        elif streak >= 1:
            _pick_stronger(
                conditions,
                (svc, f"health.availability.{svc}"),
                _make_cond(
                    svc,
                    f"health.availability.{svc}",
                    "minor",
                    "D1-0",
                    streak,
                    None,
                    None,
                    1,
                    window_start_iso,
                    "single probe failure (minor)",
                ),
            )
        lat = [
            _num(s.get("latency_ms"))
            for s in rec
            if _num(s.get("latency_ms")) is not None
        ]
        prev_lat = [
            _num(s.get("latency_ms"))
            for s in prev_window(svc)
            if _num(s.get("latency_ms")) is not None
        ]
        if lat:
            cur_lat = _p95(lat)
            prev_p95 = _p95(prev_lat)
            metric = f"perf.latency_p95.{svc}"
            _pick_stronger(
                conditions, (svc, metric), relative_cond(svc, metric, cur_lat, prev_p95)
            )

    # 2) busd queue metrics
    rec_busd = recent("busd")
    prev_busd = prev_window("busd")
    if rec_busd:
        pend_vals = [
            _num((s.get("metrics") or {}).get("queue_pending")) for s in rec_busd
        ]
        pend_vals = [v for v in pend_vals if v is not None]
        prev_pend = [
            _num((s.get("metrics") or {}).get("queue_pending")) for s in prev_busd
        ]
        prev_pend = [v for v in prev_pend if v is not None]
        if pend_vals:
            _pick_stronger(
                conditions,
                ("busd", "queue.pending"),
                relative_cond(
                    "busd", "queue.pending", _median(pend_vals), _median(prev_pend)
                ),
            )
        dead_vals = [_num((s.get("metrics") or {}).get("queue_dead")) for s in rec_busd]
        dead_vals = [v for v in dead_vals if v is not None]
        dead_min = float(hard_cfg.get("queue_dead_min", 1))
        dead_latest = dead_vals[-1] if dead_vals else None
        if dead_latest is not None and dead_latest >= dead_min:
            _pick_stronger(
                conditions,
                ("busd", "queue.failed_dead"),
                _make_cond(
                    "busd",
                    "queue.failed_dead",
                    "critical",
                    "hard",
                    dead_latest,
                    0,
                    None,
                    1,
                    window_start_iso,
                    f"dead letter >= {dead_min:g}",
                    hard=True,
                ),
            )
        else:
            failed_vals = [
                _num((s.get("metrics") or {}).get("queue_failed")) for s in rec_busd
            ]
            failed_vals = [v for v in failed_vals if v is not None]
            inc_samples = int(hard_cfg.get("queue_failed_increase_samples", 2))
            increased = False
            if len(failed_vals) >= inc_samples:
                inc = (
                    all(
                        failed_vals[i] > failed_vals[i - 1]
                        for i in range(
                            len(failed_vals) - inc_samples + 1, len(failed_vals)
                        )
                    )
                    and failed_vals[-1] > 0
                )
                increased = inc
            if increased:
                _pick_stronger(
                    conditions,
                    ("busd", "queue.failed_dead"),
                    _make_cond(
                        "busd",
                        "queue.failed_dead",
                        "needs_fix",
                        "D1-1",
                        failed_vals[-1],
                        0,
                        None,
                        inc_samples,
                        window_start_iso,
                        "queue_failed increased on consecutive samples",
                    ),
                )
        oldest = [
            _num((s.get("metrics") or {}).get("oldest_routed_age_seconds"))
            for s in rec_busd
        ]
        oldest = [v for v in oldest if v is not None]
        if oldest:
            age = max(oldest)
            major_age = float(hard_cfg.get("oldest_routed_age_major_seconds", 86400))
            crit_age = float(hard_cfg.get("oldest_routed_age_critical_seconds", 604800))
            if age > crit_age:
                _pick_stronger(
                    conditions,
                    ("busd", "queue.oldest_routed_age"),
                    _make_cond(
                        "busd",
                        "queue.oldest_routed_age",
                        "critical",
                        "hard",
                        age,
                        None,
                        None,
                        1,
                        window_start_iso,
                        f"oldest routed age {age:.0f}s > {crit_age:g}s",
                        hard=True,
                    ),
                )
            elif age > major_age:
                _pick_stronger(
                    conditions,
                    ("busd", "queue.oldest_routed_age"),
                    _make_cond(
                        "busd",
                        "queue.oldest_routed_age",
                        "major",
                        "D1-2",
                        age,
                        None,
                        None,
                        1,
                        window_start_iso,
                        f"oldest routed age {age:.0f}s > {major_age:g}s",
                    ),
                )

    # 3) repo / resources / pins
    rec_repo = recent("repo")
    if rec_repo:
        latest = rec_repo[-1]
        lm = latest.get("metrics") or {}
        disk_vals = [
            _num(m.get("disk_free_pct"))
            for m in (s.get("metrics") or {}).get("disk_free_pct") and [] or []
        ]
        disk_vals = [
            _num((s.get("metrics") or {}).get("disk_free_pct")) for s in rec_repo
        ]
        disk_vals = [v for v in disk_vals if v is not None]
        if disk_vals:
            disk = min(disk_vals)
            crit_disk = float(hard_cfg.get("disk_free_critical_pct", 10))
            nf_disk = float(hard_cfg.get("disk_free_needs_fix_pct", 20))
            if disk < crit_disk:
                _pick_stronger(
                    conditions,
                    ("repo", "res.disk_free_pct"),
                    _make_cond(
                        "repo",
                        "res.disk_free_pct",
                        "critical",
                        "hard",
                        disk,
                        None,
                        None,
                        1,
                        window_start_iso,
                        f"disk free {disk}% < {crit_disk:g}%",
                        hard=True,
                    ),
                )
            elif disk < nf_disk:
                _pick_stronger(
                    conditions,
                    ("repo", "res.disk_free_pct"),
                    _make_cond(
                        "repo",
                        "res.disk_free_pct",
                        "needs_fix",
                        "D1-1",
                        disk,
                        None,
                        None,
                        1,
                        window_start_iso,
                        f"disk free {disk}% < {nf_disk:g}%",
                    ),
                )
        repo_cfg = th.get("repo") if isinstance(th.get("repo"), dict) else {}
        expected_head = repo_cfg.get("expected_head")
        require_clean = repo_cfg.get("require_clean", True)
        dirty = _num(lm.get("dirty_count"))
        head_sha = lm.get("head_sha")
        if (expected_head and head_sha != expected_head) or (
            require_clean and dirty and dirty > 0
        ):
            _pick_stronger(
                conditions,
                ("repo", "repo.state"),
                _make_cond(
                    "repo",
                    "repo.state",
                    "needs_fix",
                    "D1-1",
                    dirty,
                    0,
                    None,
                    1,
                    window_start_iso,
                    f"repo drift (expected_head={expected_head!r}, head={head_sha!r}, dirty={dirty!r})",
                ),
            )
        # security pins
        freshness_values = [
            _num((s.get("metrics") or {}).get("freshness_exit")) for s in rec_repo
        ]
        freshness_values = [v for v in freshness_values if v is not None]
        rollback_unready = any(
            (s.get("metrics") or {}).get("rollback_unready") is True for s in rec_repo
        )
        if rollback_unready:
            _pick_stronger(
                conditions,
                ("repo", "sec.integrity_pins"),
                _make_cond(
                    "repo",
                    "sec.integrity_pins",
                    "critical",
                    "hard",
                    1,
                    0,
                    None,
                    1,
                    window_start_iso,
                    "rollback readiness pin mismatch",
                    hard=True,
                ),
            )
        elif freshness_values and freshness_values[-1] != 0:
            _pick_stronger(
                conditions,
                ("repo", "sec.integrity_pins"),
                _make_cond(
                    "repo",
                    "sec.integrity_pins",
                    "needs_fix",
                    "D1-1",
                    freshness_values[-1],
                    0,
                    None,
                    1,
                    window_start_iso,
                    "rehearsal manifest freshness exit != 0",
                ),
            )
        # security hard signals when present in samples
        secret_hits = [
            _num((s.get("metrics") or {}).get("secret_scan_hits"))
            for s in samples
            if s.get("_dt", now) <= now
        ]
        secret_hits = [v for v in secret_hits if v is not None]
        if secret_hits and max(secret_hits) >= float(
            hard_cfg.get("secret_scan_hits_min", 1)
        ):
            _pick_stronger(
                conditions,
                ("repo", "sec.secret_scan"),
                _make_cond(
                    "repo",
                    "sec.secret_scan",
                    "critical",
                    "hard",
                    max(secret_hits),
                    0,
                    None,
                    1,
                    window_start_iso,
                    "secret scan hit",
                    hard=True,
                ),
            )
        inc_vals = [
            _num((s.get("metrics") or {}).get("security_incident_count"))
            for s in samples
            if s.get("_dt", now) <= now
        ]
        inc_vals = [v for v in inc_vals if v is not None]
        if inc_vals and max(inc_vals) >= float(
            hard_cfg.get("security_incident_min", 1)
        ):
            _pick_stronger(
                conditions,
                ("security", "sec.security_incident"),
                _make_cond(
                    "security",
                    "sec.security_incident",
                    "critical",
                    "hard",
                    max(inc_vals),
                    0,
                    None,
                    1,
                    window_start_iso,
                    "security incident declared",
                    hard=True,
                ),
            )
        auth_breach = any(
            (s.get("metrics") or {}).get("auth_breach_suspected") is True
            for s in samples
            if s.get("_dt", now) <= now
        )
        if auth_breach:
            _pick_stronger(
                conditions,
                ("security", "sec.auth_failures"),
                _make_cond(
                    "security",
                    "sec.auth_failures",
                    "critical",
                    "hard",
                    None,
                    None,
                    None,
                    1,
                    window_start_iso,
                    "suspected auth breach",
                    hard=True,
                ),
            )
        auth_vals = [
            _num((s.get("metrics") or {}).get("auth_failures"))
            for s in recent("security")
        ]
        auth_vals = [v for v in auth_vals if v is not None]
        if auth_vals:
            b = baseline_for("sec.auth_failures", "security")
            if b is not None and b > 0:
                v = _median(auth_vals)
                d = (v - b) / b * 100.0
                if d >= dev_nf:
                    _pick_stronger(
                        conditions,
                        ("security", "sec.auth_failures"),
                        _make_cond(
                            "security",
                            "sec.auth_failures",
                            "needs_fix",
                            "D1-1",
                            v,
                            b,
                            d,
                            1,
                            window_start_iso,
                            f"auth failures deviation {d:.1f}% >= {dev_nf:g}%",
                        ),
                    )

    # 4) loop_runner work health
    rec_loop = recent("loop_runner")
    if rec_loop:
        latest = rec_loop[-1]
        lm = latest.get("metrics") or {}
        stale_s = float(hard_cfg.get("scheduler_stale_seconds", 3600))
        sched_present = lm.get("scheduler_present")
        sched_age = _num(lm.get("scheduler_age_seconds"))
        if sched_present is False or (sched_age is not None and sched_age > stale_s):
            _pick_stronger(
                conditions,
                ("loop_runner", "work.loop_health"),
                _make_cond(
                    "loop_runner",
                    "work.loop_health",
                    "critical",
                    "hard",
                    sched_age,
                    None,
                    None,
                    1,
                    window_start_iso,
                    f"scheduler heartbeat stale/missing (age={sched_age}, limit={stale_s:g}s)",
                    hard=True,
                ),
            )
        else:
            failures_new = _num(lm.get("loop_failures_new"))
            if failures_new is None:
                totals = [
                    _num((s.get("metrics") or {}).get("loop_failures_total"))
                    for s in rec_loop
                ]
                totals = [v for v in totals if v is not None]
                if len(totals) >= 2:
                    failures_new = max(0.0, totals[-1] - totals[-2])
                elif totals:
                    failures_new = totals[-1]
            vfail = _num(lm.get("verdict_fail_count")) or 0
            delta = max(failures_new or 0, vfail)
            if delta >= 2:
                _pick_stronger(
                    conditions,
                    ("loop_runner", "work.loop_health"),
                    _make_cond(
                        "loop_runner",
                        "work.loop_health",
                        "major",
                        "D1-2",
                        delta,
                        0,
                        None,
                        2,
                        window_start_iso,
                        "loop failures >=2 (sustained)",
                    ),
                )
            elif delta >= 1:
                _pick_stronger(
                    conditions,
                    ("loop_runner", "work.loop_health"),
                    _make_cond(
                        "loop_runner",
                        "work.loop_health",
                        "needs_fix",
                        "D1-1",
                        delta,
                        0,
                        None,
                        1,
                        window_start_iso,
                        "loop failure increment",
                    ),
                )

    # 5) cost / quota
    rec_cost = recent("cost")
    if rec_cost:
        latest = rec_cost[-1]
        lm = latest.get("metrics") or {}
        prev_cost = prev_window("cost")
        pm = (
            prev_cost[-1].get("metrics")
            if prev_cost and isinstance(prev_cost[-1].get("metrics"), dict)
            else {}
        )
        caps = th.get("cost_caps") if isinstance(th.get("cost_caps"), dict) else {}
        cap_defs = [
            ("cost.requests_daily", "requests_daily", float(caps.get("requests", 400))),
            (
                "cost.output_tokens_daily",
                "output_tokens_daily",
                float(caps.get("output_tokens", 2000000)),
            ),
            ("cost.usd_daily", "cost_usd_daily", float(caps.get("cost_usd", 1.0))),
        ]
        for metric, key, cap in cap_defs:
            v = _num(lm.get(key))
            if v is None or cap <= 0:
                continue
            ratio = v / cap * 100.0
            if ratio >= float(caps.get("critical_cap_pct", 100)):
                _pick_stronger(
                    conditions,
                    ("cost", metric),
                    _make_cond(
                        "cost",
                        metric,
                        "critical",
                        "hard",
                        v,
                        cap,
                        ratio,
                        1,
                        window_start_iso,
                        f"cap {ratio:.1f}% >= {caps.get('critical_cap_pct', 100)}%",
                        hard=True,
                    ),
                )
            elif ratio >= float(caps.get("needs_fix_cap_pct", 80)):
                _pick_stronger(
                    conditions,
                    ("cost", metric),
                    _make_cond(
                        "cost",
                        metric,
                        "needs_fix",
                        "D1-1",
                        v,
                        cap,
                        ratio,
                        1,
                        window_start_iso,
                        f"cap {ratio:.1f}% >= {caps.get('needs_fix_cap_pct', 80)}%",
                    ),
                )
            elif ratio >= float(caps.get("warn_cap_pct", 50)):
                _pick_stronger(
                    conditions,
                    ("cost", metric),
                    _make_cond(
                        "cost",
                        metric,
                        "minor",
                        "D1-0",
                        v,
                        cap,
                        ratio,
                        1,
                        window_start_iso,
                        f"warn cap {ratio:.1f}% >= {caps.get('warn_cap_pct', 50)}%",
                    ),
                )
            else:
                prev_v = _num(pm.get(key)) if isinstance(pm, dict) else None
                _pick_stronger(
                    conditions,
                    ("cost", metric),
                    relative_cond("cost", metric, v, prev_v),
                )
        failed_today = _num(lm.get("failed_calls_daily"))
        if failed_today is not None and failed_today > 0:
            b = baseline_for("cost.failed_calls", "cost")
            if b is not None and b > 0:
                d = (failed_today - b) / b * 100.0
                if d >= dev_cr:
                    lvl, band = "crisis", "D1-3"
                elif d >= dev_nf:
                    lvl, band = "needs_fix", "D1-1"
                else:
                    lvl = None
                if lvl:
                    _pick_stronger(
                        conditions,
                        ("cost", "cost.failed_calls"),
                        _make_cond(
                            "cost",
                            "cost.failed_calls",
                            lvl,
                            band,
                            failed_today,
                            b,
                            d,
                            1,
                            window_start_iso,
                            f"failed calls deviation {d:.1f}%",
                        ),
                    )
            else:
                _pick_stronger(
                    conditions,
                    ("cost", "cost.failed_calls"),
                    _make_cond(
                        "cost",
                        "cost.failed_calls",
                        "needs_fix",
                        "D1-1",
                        failed_today,
                        b,
                        None,
                        1,
                        window_start_iso,
                        "failed calls > 0",
                    ),
                )

    # 6) health.error_rate if samples carry error_lines (proxy; otherwise not evaluated)
    for svc in services:
        rec = recent(svc)
        if not rec:
            continue
        vals = [_num((s.get("metrics") or {}).get("error_lines_window")) for s in rec]
        vals = [v for v in vals if v is not None]
        if vals:
            metric = f"health.error_rate.{svc}"
            b = baseline_for(metric, svc)
            v = _median(vals)
            if b is None or b == 0:
                if v >= 5:
                    _pick_stronger(
                        conditions,
                        (svc, metric),
                        _make_cond(
                            svc,
                            metric,
                            "needs_fix",
                            "D1-1",
                            v,
                            b,
                            None,
                            1,
                            window_start_iso,
                            "zero-baseline error signature >=5 lines/W",
                        ),
                    )
            else:
                prev_vals = [
                    _num((s.get("metrics") or {}).get("error_lines_window"))
                    for s in prev_window(svc)
                ]
                prev_vals = [x for x in prev_vals if x is not None]
                if v > 2 * b:
                    _pick_stronger(
                        conditions,
                        (svc, metric),
                        relative_cond(svc, metric, v, _median(prev_vals))
                        or _make_cond(
                            svc,
                            metric,
                            "needs_fix",
                            "D1-1",
                            v,
                            b,
                            (v - b) / b * 100.0,
                            1,
                            window_start_iso,
                            f"error lines >2x baseline",
                        ),
                    )

    # 7) generic fallback from baselines for any remaining sample metric aliases
    for bkey in baselines:
        if not isinstance(bkey, str):
            continue
        if any(c["metric"] == bkey for c in conditions.values()):
            continue
        # try to find numeric metric with same key or snake_case last segment in matching service samples
        svc_guess = None
        for svc in services:
            if bkey.endswith("." + svc):
                svc_guess = svc
                break
        rec = (
            recent(svc_guess or "busd")
            if svc_guess
            else [s for s in samples if (now_epoch - s["_dt"].timestamp()) < W]
        )
        alias = bkey.split(".")[-1].replace("-", "_")
        vals = []
        for s in rec:
            m = s.get("metrics") or {}
            v = (
                _num(m.get(bkey))
                if bkey in m
                else (_num(m.get(alias)) if alias in m else None)
            )
            if v is not None:
                vals.append(v)
        if not vals:
            continue
        svc = svc_guess or str(rec[0].get("service"))
        if any(
            c["metric"].endswith("." + svc)
            and c["metric"].split(".")[0] == bkey.split(".")[0]
            for c in conditions.values()
        ):
            continue
        _pick_stronger(
            conditions, (svc, bkey), relative_cond(svc, bkey, _median(vals), None)
        )

    return conditions


# ── commands: collect ───────────────────────────────────────────────────


def _collect_samples(root: Path, cfg: dict, now: datetime) -> list[dict]:
    ts = _iso(now)
    samples = [
        _probe_http_service(cfg, "busd", ts),
        _probe_http_service(cfg, "app", ts),
        _probe_mcp(cfg, ts),
        _probe_loop_runner(root, ts, now),
        _probe_repo(root, ts),
        _probe_cost(root, ts, now),
    ]
    # Only emit configured services (default all six); probe app posture still recorded
    wanted = set(cfg.get("services") or DEFAULT_SERVICES)
    return [s for s in samples if s["service"] in wanted]


def cmd_collect(args) -> int:
    now = _parse_now(getattr(args, "now", None))
    root = _runtime_root(args)
    cfg = _load_config(_config_path(args, root))
    mon = _monitor_dir(root)
    sdir = _samples_dir(root)
    try:
        mon.mkdir(parents=True, exist_ok=True)
        sdir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(
            json.dumps(
                {"ok": False, "error": f"cannot create monitor dir: {exc}"},
                ensure_ascii=False,
            )
        )
        return 3
    lock = mon / ".collect.lock"
    with _file_lock(lock, nonblocking=True) as got:
        if not got:
            print(
                json.dumps(
                    {
                        "ok": True,
                        "skipped": "another collect in progress",
                        "exit_code": 0,
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        samples = _collect_samples(root, cfg, now)
        date_str = now.astimezone(timezone.utc).date().isoformat()
        sample_path = sdir / f"{date_str}.jsonl"
        try:
            for s in samples:
                _append_line_fsync(sample_path, json.dumps(s, ensure_ascii=False))
        except OSError as exc:
            hb_path, _ = _heartbeat_paths(root)
            try:
                old, _err = _read_json_optional(hb_path)
                old = old if isinstance(old, dict) else {}
                _atomic_write_json(
                    hb_path,
                    {
                        "ts": _iso(now),
                        "last_ok_ts": old.get("last_ok_ts"),
                        "consecutive_errors": int(old.get("consecutive_errors") or 0)
                        + 1,
                        "last_exit": 3,
                        "error": _scrub(str(exc)),
                    },
                )
            except OSError:
                pass
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": f"sample write failed: {_scrub(str(exc))}",
                        "exit_code": 3,
                    },
                    ensure_ascii=False,
                )
            )
            return 3
        all_ok = all(s.get("probe_ok") is True for s in samples)
        exit_code = 0 if all_ok else 1
        hb_path, _ = _heartbeat_paths(root)
        old, _err = _read_json_optional(hb_path)
        old = old if isinstance(old, dict) else {}
        if all_ok:
            hb = {
                "ts": _iso(now),
                "last_ok_ts": _iso(now),
                "consecutive_errors": 0,
                "last_exit": 0,
                "sample_file": f"samples/{date_str}.jsonl",
            }
        else:
            hb = {
                "ts": _iso(now),
                "last_ok_ts": old.get("last_ok_ts"),
                "consecutive_errors": int(old.get("consecutive_errors") or 0) + 1,
                "last_exit": 1,
                "sample_file": f"samples/{date_str}.jsonl",
            }
        try:
            _atomic_write_json(hb_path, hb)
        except OSError as exc:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": f"heartbeat write failed: {_scrub(str(exc))}",
                        "exit_code": 3,
                    },
                    ensure_ascii=False,
                )
            )
            return 3
    failed = [s["service"] for s in samples if not s.get("probe_ok")]
    print(
        json.dumps(
            {
                "ok": all_ok,
                "exit_code": exit_code,
                "ts": _iso(now),
                "samples": len(samples),
                "sample_file": f"bus/monitor/samples/{date_str}.jsonl",
                "failed_probes": failed,
            },
            ensure_ascii=False,
        )
    )
    return exit_code


# ── commands: evaluate ──────────────────────────────────────────────────


def _default_cfg() -> dict:
    return {
        "schema_version": 1,
        "services": DEFAULT_SERVICES,
        "probes": {},
        "thresholds": {},
        "recipients": {
            "minor": [],
            "needs_fix": ["architect", "ceo"],
            "major": ["architect", "ceo", "coo"],
            "crisis": ["__human__", "ceo", "architect"],
            "critical": ["__human__", "ceo", "architect"],
            "security_extra": ["cybersec"],
            "allowed_targets": ["architect", "ceo", "coo", "cybersec", "__human__"],
            "sender": "ceo",
        },
        "collection": {"renotify_minutes": 30, "blindcheck_stale_minutes": 15},
        "ack_sla_seconds": {
            "needs_fix": 7200,
            "major": 1800,
            "crisis": 300,
            "critical": 300,
            "minor": 86400,
        },
        "escalation": {"no_ack_targets": {}},
    }


def _open_alert_atomic(
    root: Path,
    cfg: dict,
    *,
    ts: str,
    service: str,
    metric: str,
    level: str,
    sop05: str,
    snapshot: dict | None,
    note: str,
    recipients: list[str],
    subject: str,
    body_builder,
    extra_event: dict | None = None,
):
    """Allocate alert_id + deliver + append opened event atomically (C2).

    Holds the shared `.alerts.lock` across id allocation (max+1) and append so
    overlapping crons/processes can never allocate the same ALERT-ID or
    overwrite an opened event.
    """
    with _alerts_lock(root):
        alert_id = _next_alert_id(root, ts)
        body = body_builder(alert_id)
        res = _deliver(root, cfg, recipients=recipients, subject=subject, body=body)
        ev = {
            "schema_version": 1,
            "ts": ts,
            "event": "opened",
            "alert_id": alert_id,
            "service": service,
            "metric": metric,
            "level": level,
            "sop05": sop05,
            "actor_role": "evaluator",
            "snapshot": snapshot,
            "incident_ref": None,
            "note": note,
        }
        if extra_event:
            ev.update(extra_event)
        ev.update(_delivery_fields(res))
        _append_alert_event(root, ev)
        if not res["ok"]:
            _append_alert_event(
                root,
                {
                    "schema_version": 1,
                    "ts": ts,
                    "event": "delivery_failed",
                    "alert_id": alert_id,
                    "service": service,
                    "metric": metric,
                    "level": level,
                    "sop05": sop05,
                    "actor_role": "evaluator",
                    "error": _scrub(str(res.get("error"))[:240]),
                },
            )
        return alert_id, res, ev


def _emit_system_alert(
    root: Path, cfg: dict | None, metric: str, detail: str, now: datetime
) -> None:
    """Best-effort critical alert for config/baseline/eval failures (C1 dedupe).

    Uses the same event model: one active alert per (monitor, metric); renotify
    at most once per `renotify_minutes`; resolved when condition clears.
    """
    try:
        cfg = cfg if isinstance(cfg, dict) else _default_cfg()
        ts = _iso(now)
        with _alerts_lock(root):
            events = _read_events(root)
            active = _active_alerts(_fold_alerts(events))
            key = ("monitor", metric)
            act = active.get(key)
            recips = _recipients_for(cfg, "critical", "monitor", metric)
            renotify_s = (
                float(_cfg_section(cfg, "collection", "renotify_minutes", default=30))
                * 60
            )
            snapshot = {
                "value": None,
                "baseline": None,
                "deviation_pct": None,
                "band": "hard",
                "sustain_count": 1,
                "window_start": ts,
                "detail": _scrub(detail),
            }
            if act is not None:
                if act.get("acked"):
                    return
                last_n = _parse_ts(act.get("last_renotify_ts") or act.get("opened_ts"))
                if last_n is not None and (now - last_n).total_seconds() < renotify_s:
                    return
                body = _alert_body(
                    act["alert_id"],
                    "monitor",
                    metric,
                    "critical",
                    "CRIT",
                    snapshot,
                    _scrub(detail),
                )
                res = _deliver(
                    root,
                    cfg,
                    recipients=recips,
                    subject=f"[ops-monitor][CRITICAL][REMINDER] {metric}",
                    body=body,
                )
                ev = {
                    "schema_version": 1,
                    "ts": ts,
                    "event": "renotified",
                    "alert_id": act["alert_id"],
                    "service": "monitor",
                    "metric": metric,
                    "level": "critical",
                    "sop05": "CRIT",
                    "actor_role": "evaluator",
                    "snapshot": snapshot,
                    "note": _scrub(detail)[:300],
                }
                ev.update(_delivery_fields(res))
                _append_alert_event(root, ev)
                if not res["ok"]:
                    _append_alert_event(
                        root,
                        {
                            "schema_version": 1,
                            "ts": ts,
                            "event": "delivery_failed",
                            "alert_id": act["alert_id"],
                            "service": "monitor",
                            "metric": metric,
                            "level": "critical",
                            "sop05": "CRIT",
                            "actor_role": "evaluator",
                            "error": _scrub(str(res.get("error"))[:200]),
                        },
                    )
                return
            subject = f"[ops-monitor][CRITICAL] {metric}"

            def _builder(alert_id: str) -> str:
                return (
                    f"alert_id={alert_id} level=critical sop05=CRIT\n"
                    f"metric={metric}\nservice=monitor\ndetail={_scrub(detail)}\nts={ts}"
                )

            _open_alert_atomic(
                root,
                cfg,
                ts=ts,
                service="monitor",
                metric=metric,
                level="critical",
                sop05="CRIT",
                snapshot=snapshot,
                note=_scrub(detail)[:300],
                recipients=recips,
                subject=subject,
                body_builder=_builder,
            )
    except Exception:
        pass


def _resolve_system_alert(root: Path, metric: str, now: datetime, reason: str) -> None:
    """Auto-resolve an active system alert when its condition clears (C1)."""
    try:
        with _alerts_lock(root):
            events = _read_events(root)
            active = _active_alerts(_fold_alerts(events))
            act = active.get(("monitor", metric))
            if act is None:
                return
            _append_alert_event(
                root,
                {
                    "schema_version": 1,
                    "ts": _iso(now),
                    "event": "resolved",
                    "alert_id": act["alert_id"],
                    "service": "monitor",
                    "metric": metric,
                    "level": "critical",
                    "sop05": "CRIT",
                    "actor_role": "evaluator",
                    "snapshot": {
                        "value": None,
                        "baseline": None,
                        "deviation_pct": None,
                        "band": "in-band",
                        "sustain_count": 0,
                        "window_start": _iso(now),
                    },
                    "note": reason,
                },
            )
    except Exception:
        pass


def _alert_body(
    alert_id: str,
    service: str,
    metric: str,
    level: str,
    sop05: str,
    snapshot: dict | None,
    reason: str,
    retry: bool = False,
) -> str:
    snap = snapshot or {}
    lines = [
        f"alert_id={alert_id}",
        f"service={service}",
        f"metric={metric}",
        f"level={level} ({sop05})",
        f"value={snap.get('value')} baseline={snap.get('baseline')} deviation_pct={snap.get('deviation_pct')}",
        f"band={snap.get('band')} sustain={snap.get('sustain_count')} window_start={snap.get('window_start')}",
        f"reason={reason}",
    ]
    if retry:
        lines.append("delivery_retry=true")
    lines.append(
        "report-only: no auto-remediation. ดู docs/runbooks/PRODUCTION-MONITORING.md"
    )
    return "\n".join(lines)


def _record_delivery_outcome(
    root: Path,
    cfg: dict,
    *,
    alert: dict,
    event: str,
    extra: dict,
    recipients: list[str],
    subject: str,
    body: str,
    now: datetime,
) -> bool:
    """Deliver + append event (+ delivery_failed on failure). Returns delivered_ok."""
    res = _deliver(root, cfg, recipients=recipients, subject=subject, body=body)
    ev = {
        "schema_version": 1,
        "ts": _iso(now),
        "event": event,
        "alert_id": alert["alert_id"],
        "service": alert["service"],
        "metric": alert["metric"],
        "level": alert.get("level") or "minor",
        "sop05": alert.get("sop05") or "LOW",
        "actor_role": "evaluator",
    }
    ev.update(extra)
    ev.update(_delivery_fields(res))
    _append_alert_event(root, ev)
    if not res["ok"]:
        _append_alert_event(
            root,
            {
                "schema_version": 1,
                "ts": _iso(now),
                "event": "delivery_failed",
                "alert_id": alert["alert_id"],
                "service": alert["service"],
                "metric": alert["metric"],
                "level": ev["level"],
                "sop05": ev["sop05"],
                "actor_role": "evaluator",
                "error": _scrub(str(res.get("error"))[:240]),
            },
        )
    return bool(res["ok"])


def cmd_evaluate(args) -> int:
    now = _parse_now(getattr(args, "now", None))
    root = _runtime_root(args)
    cfg_path = _config_path(args, root)
    try:
        cfg = _load_config(cfg_path)
    except OpsConfigError as exc:
        _emit_system_alert(root, None, "monitor.config_invalid", str(exc), now)
        print(
            json.dumps(
                {"ok": False, "error": str(exc), "exit_code": 2}, ensure_ascii=False
            )
        )
        return 2
    _resolve_system_alert(root, "monitor.config_invalid", now, "config valid")
    baselines = cfg.get("baselines") if isinstance(cfg.get("baselines"), dict) else {}
    waiver = cfg.get("baseline_waiver") if isinstance(cfg.get("baseline_waiver"), dict) else {}
    waived = waiver.get("status") == "active" and waiver.get("approved_by") == "ceo"
    if not baselines and not waived:
        _emit_system_alert(
            root,
            cfg,
            "monitor.no_baseline",
            "config.baselines is missing/empty",
            now,
        )
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "config.baselines missing/empty (no baseline, no CEO waiver)",
                    "exit_code": 2,
                },
                ensure_ascii=False,
            )
        )
        return 2
    if waived and not baselines:
        # CEO waiver §10.5 Option B: report-only, do not block 5.2
        _emit_system_alert(
            root,
            cfg,
            "monitor.no_baseline",
            "baselines empty but CEO waiver active (§10.5 Option B) — report-only",
            now,
        )
    else:
        _resolve_system_alert(root, "monitor.no_baseline", now, "baselines present")

    mon = _monitor_dir(root)
    mon.mkdir(parents=True, exist_ok=True)
    with _file_lock(mon / ".eval.lock", nonblocking=True) as got:
        if not got:
            print(
                json.dumps(
                    {
                        "ok": True,
                        "skipped": "another evaluate in progress",
                        "exit_code": 0,
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        try:
            samples = _load_samples(root)
            conditions = _build_conditions(samples, cfg, now)
            events = _read_events(root)
            alerts = _fold_alerts(events)
            active = _active_alerts(alerts)
            # evaluator liveness check of blind-check (M1)
            hb_path = _heartbeat_paths(root)[1]
            hb_obj, hb_err = _read_json_optional(hb_path)
            hb_ts = _parse_ts(hb_obj.get("ts")) if isinstance(hb_obj, dict) else None
            stale_min = float(
                _cfg_section(cfg, "collection", "blindcheck_stale_minutes", default=15)
            )
            if hb_ts is None or (now - hb_ts).total_seconds() > stale_min * 60:
                _pick_stronger(
                    conditions,
                    ("monitor", "monitor.blindcheck_dead"),
                    _make_cond(
                        "monitor",
                        "monitor.blindcheck_dead",
                        "critical",
                        "hard",
                        None
                        if hb_ts is None
                        else round((now - hb_ts).total_seconds(), 1),
                        None,
                        None,
                        1,
                        _iso(now),
                        f"blindcheck heartbeat missing/stale (err={hb_err}, limit={stale_min:g}m)",
                        hard=True,
                    ),
                )
        except OpsEvalError as exc:
            _emit_system_alert(root, cfg, "monitor.eval_error", str(exc), now)
            print(
                json.dumps(
                    {"ok": False, "error": _scrub(str(exc)), "exit_code": 1},
                    ensure_ascii=False,
                )
            )
            return 1

        renotify_s = (
            float(_cfg_section(cfg, "collection", "renotify_minutes", default=30)) * 60
        )
        sla_cfg = (
            cfg.get("ack_sla_seconds")
            if isinstance(cfg.get("ack_sla_seconds"), dict)
            else {}
        )
        esc_cfg = (
            cfg.get("escalation") if isinstance(cfg.get("escalation"), dict) else {}
        )
        no_ack_targets = (
            esc_cfg.get("no_ack_targets")
            if isinstance(esc_cfg.get("no_ack_targets"), dict)
            else {}
        )
        delivery_failed_any = False
        actions: list[str] = []
        ts_now = _iso(now)

        # 1) retry pending deliveries for active alerts
        for key, act in list(active.items()):
            if not act.get("pending_delivery"):
                continue
            recips = _recipients_for(
                cfg,
                act.get("level") or "needs_fix",
                act.get("service") or "",
                act.get("metric") or "",
            )
            body = _alert_body(
                act["alert_id"],
                act["service"],
                act["metric"],
                act["level"],
                act["sop05"],
                None,
                "delivery-retry",
                retry=True,
            )
            ok = _record_delivery_outcome(
                root,
                cfg,
                alert=act,
                event="renotified",
                extra={"retry": True, "note": "delivery retry"},
                recipients=recips,
                subject=f"[ops-monitor][RETRY][{str(act.get('level')).upper()}] {act.get('metric')}",
                body=body,
                now=now,
            )
            actions.append(f"retry:{act['alert_id']}:{'ok' if ok else 'failed'}")
            if not ok:
                delivery_failed_any = True
                act["pending_delivery"] = True
                act["delivery_failed_streak"] = (
                    int(act.get("delivery_failed_streak") or 0) + 1
                )
            else:
                act["pending_delivery"] = False
                act["delivery_failed_streak"] = 0
                act["last_notified_ts"] = ts_now
                act["last_renotify_ts"] = ts_now

        # 2) evaluate new/changed conditions against active alerts
        for key, cond in sorted(conditions.items()):
            svc, metric = key
            act = active.get(key)
            if act is None:
                # flapping guard: re-attach unresolved-within-renotify resolved alert? reuse same alert via escalated
                last_resolved = None
                for a in alerts.values():
                    if (
                        a.get("resolved")
                        and a.get("service") == svc
                        and a.get("metric") == metric
                    ):
                        rts = _parse_ts(a.get("resolved_ts"))
                        if (
                            rts is not None
                            and (now - rts).total_seconds() <= renotify_s
                        ):
                            if last_resolved is None or str(a.get("resolved_ts")) > str(
                                last_resolved.get("resolved_ts")
                            ):
                                last_resolved = a
                if last_resolved is not None:
                    recips = _recipients_for(cfg, cond["level"], svc, metric)
                    body = _alert_body(
                        last_resolved["alert_id"],
                        svc,
                        metric,
                        cond["level"],
                        cond["sop05"],
                        cond["snapshot"],
                        "flapping-reattach",
                    )
                    ok = _record_delivery_outcome(
                        root,
                        cfg,
                        alert={
                            "alert_id": last_resolved["alert_id"],
                            "service": svc,
                            "metric": metric,
                            "level": cond["level"],
                            "sop05": cond["sop05"],
                        },
                        event="escalated",
                        extra={
                            "from_level": last_resolved.get("level"),
                            "to_level": cond["level"],
                            "level": cond["level"],
                            "sop05": cond["sop05"],
                            "reason": "flapping-reattach",
                            "snapshot": cond["snapshot"],
                        },
                        recipients=recips,
                        subject=f"[ops-monitor][REATTACH][{cond['level'].upper()}] {metric}",
                        body=body,
                        now=now,
                    )
                    actions.append(f"reattach:{last_resolved['alert_id']}")
                    if not ok:
                        delivery_failed_any = True
                    continue
                recips = _recipients_for(cfg, cond["level"], svc, metric)

                def _eval_body(
                    aid,
                    _svc=svc,
                    _metric=metric,
                    _lvl=cond["level"],
                    _sop=cond["sop05"],
                    _snap=cond["snapshot"],
                    _reason=cond["reason"],
                ):
                    return _alert_body(aid, _svc, _metric, _lvl, _sop, _snap, _reason)

                alert_id, res, _ev = _open_alert_atomic(
                    root,
                    cfg,
                    ts=ts_now,
                    service=svc,
                    metric=metric,
                    level=cond["level"],
                    sop05=cond["sop05"],
                    snapshot=cond["snapshot"],
                    note=cond["reason"],
                    recipients=recips,
                    subject=f"[ops-monitor][{cond['sop05']}][{cond['level'].upper()}] {metric}",
                    body_builder=_eval_body,
                )
                if not res["ok"]:
                    delivery_failed_any = True
                actions.append(f"opened:{alert_id}:{cond['level']}")
                active[key] = {
                    "alert_id": alert_id,
                    "service": svc,
                    "metric": metric,
                    "level": cond["level"],
                    "sop05": cond["sop05"],
                    "opened_ts": ts_now,
                    "last_notified_ts": ts_now,
                    "sla_start_ts": ts_now,
                    "acked": False,
                    "resolved": False,
                    "delivery_failed_streak": 0 if res["ok"] else 1,
                    "pending_delivery": not res["ok"],
                    "no_ack_escalated": False,
                }
            else:
                if LEVEL_RANK[cond["level"]] > LEVEL_RANK.get(act.get("level"), 0):
                    recips = _recipients_for(cfg, cond["level"], svc, metric)
                    body = _alert_body(
                        act["alert_id"],
                        svc,
                        metric,
                        cond["level"],
                        cond["sop05"],
                        cond["snapshot"],
                        f"level-up {act.get('level')} -> {cond['level']}",
                    )
                    ok = _record_delivery_outcome(
                        root,
                        cfg,
                        alert={
                            "alert_id": act["alert_id"],
                            "service": svc,
                            "metric": metric,
                            "level": cond["level"],
                            "sop05": cond["sop05"],
                        },
                        event="escalated",
                        extra={
                            "from_level": act.get("level"),
                            "to_level": cond["level"],
                            "level": cond["level"],
                            "sop05": cond["sop05"],
                            "reason": "level-up",
                            "snapshot": cond["snapshot"],
                        },
                        recipients=recips,
                        subject=f"[ops-monitor][ESCALATED][{cond['sop05']}] {metric}",
                        body=body,
                        now=now,
                    )
                    actions.append(
                        f"escalated:{act['alert_id']}:{act.get('level')}->{cond['level']}"
                    )
                    act["level"] = cond["level"]
                    act["sop05"] = cond["sop05"]
                    act["sla_start_ts"] = ts_now
                    act["last_notified_ts"] = ts_now
                    act["acked"] = False
                    act["no_ack_escalated"] = False
                    if not ok:
                        delivery_failed_any = True
                        act["pending_delivery"] = True
                elif LEVEL_RANK[cond["level"]] == LEVEL_RANK.get(act.get("level")):
                    if not act.get("acked"):
                        last_n = _parse_ts(
                            act.get("last_renotify_ts") or act.get("opened_ts")
                        )
                        if (
                            last_n is None
                            or (now - last_n).total_seconds() >= renotify_s
                        ):
                            recips = _recipients_for(cfg, cond["level"], svc, metric)
                            body = _alert_body(
                                act["alert_id"],
                                svc,
                                metric,
                                cond["level"],
                                cond["sop05"],
                                cond["snapshot"],
                                "renotify",
                            )
                            ok = _record_delivery_outcome(
                                root,
                                cfg,
                                alert={
                                    "alert_id": act["alert_id"],
                                    "service": svc,
                                    "metric": metric,
                                    "level": cond["level"],
                                    "sop05": cond["sop05"],
                                },
                                event="renotified",
                                extra={
                                    "snapshot": cond["snapshot"],
                                    "note": "renotify",
                                },
                                recipients=recips,
                                subject=f"[ops-monitor][REMINDER][{cond['sop05']}] {metric}",
                                body=body,
                                now=now,
                            )
                            actions.append(f"renotified:{act['alert_id']}")
                            act["last_notified_ts"] = ts_now
                            act["last_renotify_ts"] = ts_now
                            if not ok:
                                delivery_failed_any = True
                                act["pending_delivery"] = True

        # 3) auto-resolve active alerts whose condition disappeared (not monitor.blind — owned by blind-check)
        for key, act in list(active.items()):
            metric = str(act.get("metric") or "")
            if metric == "monitor.blind":
                continue
            if key in conditions:
                continue
            ev = {
                "schema_version": 1,
                "ts": ts_now,
                "event": "resolved",
                "alert_id": act["alert_id"],
                "service": act["service"],
                "metric": act["metric"],
                "level": act.get("level"),
                "sop05": act.get("sop05"),
                "actor_role": "evaluator",
                "snapshot": {
                    "value": None,
                    "baseline": None,
                    "deviation_pct": None,
                    "band": "in-band",
                    "sustain_count": 0,
                    "window_start": _iso(now),
                },
                "note": "auto-resolved: condition in-band",
            }
            _append_alert_event(root, ev)
            actions.append(f"resolved:{act['alert_id']}")
            active.pop(key, None)

        # 4) no-ack SLA escalations
        for key, act in list(active.items()):
            if act.get("acked") or act.get("no_ack_escalated"):
                continue
            level = str(act.get("level") or "needs_fix")
            sla = float(sla_cfg.get(level, 300))
            start = _parse_ts(act.get("sla_start_ts") or act.get("opened_ts"))
            if start is None or (now - start).total_seconds() < sla:
                continue
            targets = no_ack_targets.get(level)
            if not isinstance(targets, list) or not targets:
                targets = (
                    cfg.get("recipients", {}).get(level)
                    if isinstance(cfg.get("recipients"), dict)
                    else ["architect", "ceo"]
                )
            targets = [str(t) for t in targets]
            body = _alert_body(
                act["alert_id"],
                act["service"],
                act["metric"],
                level,
                act.get("sop05") or SOP05.get(level, "MED"),
                None,
                f"no-ack SLA {sla:g}s exceeded",
            )
            ok = _record_delivery_outcome(
                root,
                cfg,
                alert={
                    "alert_id": act["alert_id"],
                    "service": act["service"],
                    "metric": act["metric"],
                    "level": level,
                    "sop05": act.get("sop05") or SOP05.get(level, "MED"),
                },
                event="escalated",
                extra={
                    "from_level": level,
                    "to_level": level,
                    "level": level,
                    "sop05": act.get("sop05") or SOP05.get(level, "MED"),
                    "reason": "no-ack-sla",
                    "sla_seconds": sla,
                    "snapshot": None,
                },
                recipients=targets,
                subject=f"[ops-monitor][ESCALATED:no-ack] {act['metric']}",
                body=body,
                now=now,
            )
            actions.append(f"no-ack-escalated:{act['alert_id']}")
            act["no_ack_escalated"] = True
            if not ok:
                delivery_failed_any = True

        # 5) write derived alert-state.json cache (rebuildable from alerts.jsonl)
        try:
            fresh_events = _read_events(root)
            fresh_active = _active_alerts(_fold_alerts(fresh_events))
            cache = {
                "schema_version": 1,
                "generated_at": ts_now,
                "source": "derived-cache (rebuild from bus/monitor/alerts.jsonl — not authority)",
                "active_count": len(fresh_active),
                "active": [
                    {
                        "alert_id": a["alert_id"],
                        "service": a["service"],
                        "metric": a["metric"],
                        "level": a.get("level"),
                        "sop05": a.get("sop05"),
                        "opened_ts": a.get("opened_ts"),
                        "acked": bool(a.get("acked")),
                        "pending_delivery": bool(a.get("pending_delivery")),
                    }
                    for a in sorted(
                        fresh_active.values(),
                        key=lambda x: (str(x.get("metric")), str(x.get("alert_id"))),
                    )
                ],
            }
            _atomic_write_json(_monitor_dir(root) / "alert-state.json", cache)
        except OSError:
            pass

        # snapshot alert evidence per alert (best-effort; immutable append-only source stays alerts.jsonl)
        for a in active.values():
            try:
                _write_alert_evidence_snapshot(root, a)
            except OSError:
                pass

        _resolve_system_alert(root, "monitor.eval_error", now, "evaluation succeeded")
        exit_code = 3 if delivery_failed_any else 0
        print(
            json.dumps(
                {
                    "ok": exit_code == 0,
                    "exit_code": exit_code,
                    "ts": ts_now,
                    "conditions": len(conditions),
                    "actions": actions,
                    "delivery_failed": delivery_failed_any,
                },
                ensure_ascii=False,
            )
        )
        return exit_code


def _write_alert_evidence_snapshot(root: Path, alert: dict) -> None:
    evidence_dir = root / "bus" / "evidence" / "sdlc-loop" / "phase5" / "alerts"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    events = [
        e for e in _read_events(root) if e.get("alert_id") == alert.get("alert_id")
    ]
    if not events:
        return
    snap = {
        "schema_version": 1,
        "alert_id": alert.get("alert_id"),
        "service": alert.get("service"),
        "metric": alert.get("metric"),
        "level": alert.get("level"),
        "sop05": alert.get("sop05"),
        "status": "resolved" if alert.get("resolved") else "active",
        "events": events,
    }
    path = evidence_dir / f"{alert.get('alert_id')}.json"
    _atomic_write_json(path, snap)
    # sidecar sha256 (hash of snapshot)
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        (evidence_dir / f"{alert.get('alert_id')}.sha256").write_text(
            digest + "\n", encoding="utf-8"
        )
    except OSError:
        pass


# ── commands: blind-check ───────────────────────────────────────────────


def _latest_sample_ts(root: Path, services: list[str]) -> dict[str, datetime | None]:
    latest: dict[str, datetime | None] = {s: None for s in services}
    sdir = _samples_dir(root)
    paths = []
    if sdir.is_dir():
        paths.extend(sorted(sdir.glob("*.jsonl"), reverse=True))
    legacy = _monitor_dir(root) / "samples.jsonl"
    if legacy.is_file():
        paths.append(legacy)
    remaining = set(services)
    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in reversed(lines):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            svc = obj.get("service")
            if svc in remaining:
                dt = _parse_ts(obj.get("ts"))
                if dt is not None:
                    latest[svc] = dt
                    remaining.discard(svc)
        if not remaining:
            break
    return latest


def cmd_blind_check(args) -> int:
    now = _parse_now(getattr(args, "now", None))
    root = _runtime_root(args)
    try:
        cfg = _load_config(_config_path(args, root))
    except OpsConfigError as exc:
        print(
            json.dumps(
                {"ok": False, "error": str(exc), "exit_code": 2}, ensure_ascii=False
            )
        )
        return 2
    mon = _monitor_dir(root)
    mon.mkdir(parents=True, exist_ok=True)
    hb_collector_path, hb_blind_path = _heartbeat_paths(root)
    collection = (
        cfg.get("collection") if isinstance(cfg.get("collection"), dict) else {}
    )
    interval_min = float(collection.get("interval_minutes", 5))
    stale_min = float(
        collection.get(
            "blind_stale_minutes",
            interval_min * float(collection.get("blind_stale_intervals", 2)),
        )
    )
    error_runs = int(collection.get("blind_error_runs", 3))
    renotify_s = float(collection.get("renotify_minutes", 30)) * 60
    # จำนวนรอบที่ต้อง fresh ต่อเนื่องก่อน auto-resolve monitor.blind
    # (กัน alert เปิดแล้วปิดในรอบเดียวจนอ่านเป็น "ปกติ" — rules/06 §7 fail-closed)
    resolve_intervals = max(1, int(collection.get("blind_resolve_intervals", 2)))
    services = list(cfg.get("services") or DEFAULT_SERVICES)
    posture = cfg.get("posture") if isinstance(cfg.get("posture"), dict) else {}
    if posture.get("app") == "on_demand" and "app" in services:
        # on-demand app is N/A for sample freshness (plan B0-10)
        services = [s for s in services if s != "app"]

    with _file_lock(mon / ".blind.lock", nonblocking=True) as got:
        if not got:
            print(
                json.dumps(
                    {
                        "ok": True,
                        "skipped": "another blind-check in progress",
                        "exit_code": 0,
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        reasons: list[str] = []
        latest = _latest_sample_ts(root, services)
        for svc in services:
            ts = latest.get(svc)
            if ts is None:
                reasons.append(f"no_samples:{svc}")
            else:
                age = (now - ts).total_seconds()
                if age > stale_min * 60:
                    reasons.append(f"sample_stale:{svc}:{round(age)}s")
        hb_collector, hb_err = _read_json_optional(hb_collector_path)
        if not isinstance(hb_collector, dict):
            reasons.append(f"collector_heartbeat_missing:{hb_err}")
        else:
            hb_ts = _parse_ts(hb_collector.get("ts"))
            if hb_ts is None:
                reasons.append("collector_heartbeat_invalid_ts")
            elif (now - hb_ts).total_seconds() > stale_min * 60:
                reasons.append(
                    f"collector_heartbeat_stale:{round((now - hb_ts).total_seconds())}s"
                )
            try:
                errs = int(hb_collector.get("consecutive_errors") or 0)
            except (TypeError, ValueError):
                errs = 0
            if errs >= error_runs:
                reasons.append(f"collector_errors:{errs}")
        blind = bool(reasons)
        ts_now = _iso(now)
        # จำนวนรอบ fresh ต่อเนื่อง (อ่าน heartbeat รอบก่อนก่อนจะเขียนทับ)
        prev_hb, _ = _read_json_optional(hb_blind_path)
        prev_consecutive_ok = 0
        if isinstance(prev_hb, dict):
            try:
                prev_consecutive_ok = int(prev_hb.get("consecutive_ok") or 0)
            except (TypeError, ValueError):
                prev_consecutive_ok = 0
        consecutive_ok = 0 if blind else prev_consecutive_ok + 1
        events = _read_events(root)
        alerts = _fold_alerts(events)
        active = _active_alerts(alerts)
        key = ("monitor", "monitor.blind")
        act = active.get(key)
        delivery_failed = False
        exit_code = 0
        action = "none"
        if blind:
            exit_code = 1
            if act is None:
                recips = _recipients_for(cfg, "critical", "monitor", "monitor.blind")
                snapshot = {
                    "value": len(reasons),
                    "baseline": None,
                    "deviation_pct": None,
                    "band": "hard",
                    "sustain_count": 1,
                    "window_start": ts_now,
                }
                reason_text = "; ".join(reasons)

                def _blind_body(aid, _snap=snapshot, _reason=reason_text):
                    return _alert_body(
                        aid,
                        "monitor",
                        "monitor.blind",
                        "critical",
                        "CRIT",
                        _snap,
                        _reason,
                    )

                alert_id, res, _ev = _open_alert_atomic(
                    root,
                    cfg,
                    ts=ts_now,
                    service="monitor",
                    metric="monitor.blind",
                    level="critical",
                    sop05="CRIT",
                    snapshot=snapshot,
                    note=reason_text[:300],
                    recipients=recips,
                    subject="[ops-monitor][CRIT][monitor.blind] monitor blind detected",
                    body_builder=_blind_body,
                )
                if not res["ok"]:
                    delivery_failed = True
                action = f"opened:{alert_id}"
            else:
                last_n = _parse_ts(act.get("last_renotify_ts") or act.get("opened_ts"))
                if last_n is None or (now - last_n).total_seconds() >= renotify_s:
                    recips = _recipients_for(
                        cfg, "critical", "monitor", "monitor.blind"
                    )
                    body = _alert_body(
                        act["alert_id"],
                        "monitor",
                        "monitor.blind",
                        "critical",
                        "CRIT",
                        None,
                        "; ".join(reasons),
                    )
                    ok = _record_delivery_outcome(
                        root,
                        cfg,
                        alert={
                            "alert_id": act["alert_id"],
                            "service": "monitor",
                            "metric": "monitor.blind",
                            "level": "critical",
                            "sop05": "CRIT",
                        },
                        event="renotified",
                        extra={"note": "blind renotify"},
                        recipients=recips,
                        subject="[ops-monitor][REMINDER][CRIT][monitor.blind] blind still active",
                        body=body,
                        now=now,
                    )
                    action = f"renotified:{act['alert_id']}"
                    if not ok:
                        delivery_failed = True
        else:
            if act is not None:
                if consecutive_ok < resolve_intervals:
                    action = (
                        f"pending-resolve:{act['alert_id']} "
                        f"({consecutive_ok}/{resolve_intervals} fresh checks)"
                    )
                else:
                    opened_ts = act.get("opened_ts")
                    opened_dt = _parse_ts(opened_ts)
                    open_s = (
                        max(0, int((now - opened_dt).total_seconds()))
                        if opened_dt is not None
                        else 0
                    )
                    _append_alert_event(
                        root,
                        {
                            "schema_version": 1,
                            "ts": ts_now,
                            "event": "resolved",
                            "alert_id": act["alert_id"],
                            "service": "monitor",
                            "metric": "monitor.blind",
                            "level": "critical",
                            "sop05": "CRIT",
                            "actor_role": "evaluator",
                            "snapshot": {
                                "value": 0,
                                "baseline": None,
                                "deviation_pct": None,
                                "band": "in-band",
                                "sustain_count": 0,
                                "window_start": ts_now,
                            },
                            "note": (
                                f"auto-resolved: samples fresh again after "
                                f"{consecutive_ok} consecutive fresh checks "
                                f"(alert open {open_s}s since {opened_ts})"
                            ),
                        },
                    )
                    action = f"resolved:{act['alert_id']}"
            exit_code = 0
        hb_obj = {
            "ts": ts_now,
            "last_check_ts": ts_now,
            "last_result": "blind" if blind else "ok",
            "reasons": reasons,
            "stale_minutes": stale_min,
            "consecutive_ok": consecutive_ok,
        }
        try:
            _atomic_write_json(hb_blind_path, hb_obj)
        except OSError as exc:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": f"blindcheck heartbeat write failed: {_scrub(str(exc))}",
                        "exit_code": 3,
                    },
                    ensure_ascii=False,
                )
            )
            return 3
        if delivery_failed:
            exit_code = 3
        print(
            json.dumps(
                {
                    "ok": not blind and not delivery_failed,
                    "exit_code": exit_code,
                    "blind": blind,
                    "reasons": reasons,
                    "action": action,
                    "ts": ts_now,
                },
                ensure_ascii=False,
            )
        )
        return exit_code


# ── commands: ack / resolve ─────────────────────────────────────────────


def _manual_event(args, event_name: str) -> int:
    now = _parse_now(getattr(args, "now", None))
    role = getattr(args, "role", None)
    if role not in ALLOWED_ACK_ROLES:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"role not allowed: {role!r} (allowed={sorted(ALLOWED_ACK_ROLES)})",
                    "exit_code": 2,
                },
                ensure_ascii=False,
            )
        )
        return 2
    note = getattr(args, "note", None)
    if event_name == "resolved" and (not isinstance(note, str) or not note.strip()):
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "resolve requires --note (non-empty)",
                    "exit_code": 2,
                },
                ensure_ascii=False,
            )
        )
        return 2
    try:
        root = _runtime_root(args)
    except OpsConfigError as exc:
        print(
            json.dumps(
                {"ok": False, "error": str(exc), "exit_code": 2}, ensure_ascii=False
            )
        )
        return 2
    alert_id = getattr(args, "alert_id", None)
    if not isinstance(alert_id, str) or not alert_id.strip():
        print(
            json.dumps(
                {"ok": False, "error": "alert_id required", "exit_code": 2},
                ensure_ascii=False,
            )
        )
        return 2
    try:
        with _alerts_lock(root):
            events = _read_events(root)
            alerts = _fold_alerts(events)
            alert = alerts.get(alert_id)
            if alert is None or alert.get("resolved"):
                print(
                    json.dumps(
                        {
                            "ok": False,
                            "error": f"alert not active/found: {alert_id}",
                            "exit_code": 2,
                        },
                        ensure_ascii=False,
                    )
                )
                return 2
            actor = getattr(args, "actor", None) or role
            ev = {
                "schema_version": 1,
                "ts": _iso(now),
                "event": event_name,
                "alert_id": alert_id,
                "service": alert.get("service"),
                "metric": alert.get("metric"),
                "level": alert.get("level"),
                "sop05": alert.get("sop05"),
                "actor_role": role,
                "actor": actor,
                "note": (note or "").strip()[:300],
            }
            if event_name == "resolved":
                ev["reason"] = "manual"
            _append_alert_event(root, ev)
    except OpsEvalError as exc:
        print(
            json.dumps(
                {"ok": False, "error": str(exc), "exit_code": 2},
                ensure_ascii=False,
            )
        )
        return 2
    except OpsWriteError as exc:
        print(
            json.dumps(
                {"ok": False, "error": _scrub(str(exc)), "exit_code": 3},
                ensure_ascii=False,
            )
        )
        return 3
    print(
        json.dumps(
            {
                "ok": True,
                "event": event_name,
                "alert_id": alert_id,
                "role": role,
                "ts": _iso(now),
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_ack(args) -> int:
    return _manual_event(args, "acked")


def cmd_resolve(args) -> int:
    return _manual_event(args, "resolved")


# ── commands: threshold change control + validate-config ───────────────


def cmd_validate_config(args) -> int:
    root = _runtime_root(args)
    cfg = _load_config(_config_path(args, root))
    print(
        json.dumps(
            {
                "ok": True,
                "schema_version": cfg.get("schema_version"),
                "services": cfg.get("services"),
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_record_threshold_change(args) -> int:
    now = _parse_now(getattr(args, "now", None))
    root = _runtime_root(args)
    approvers = [a.strip() for a in (args.approvers or "").split(",") if a.strip()]
    if "architect" not in approvers or "ceo" not in approvers:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "approvers must include architect (CTO) and ceo (change control §10.9)",
                    "exit_code": 2,
                },
                ensure_ascii=False,
            )
        )
        return 2
    old_sha = str(args.old_sha256 or "")
    new_sha = str(args.new_sha256 or "")
    if not re.match(r"^[0-9a-f]{64}$", old_sha) or not re.match(
        r"^[0-9a-f]{64}$", new_sha
    ):
        print(
            json.dumps(
                {"ok": False, "error": "old/new sha256 must be 64-hex", "exit_code": 2},
                ensure_ascii=False,
            )
        )
        return 2
    if not str(args.reason or "").strip():
        print(
            json.dumps(
                {"ok": False, "error": "reason required", "exit_code": 2},
                ensure_ascii=False,
            )
        )
        return 2
    log_path = (
        root / "bus" / "evidence" / "sdlc-loop" / "phase5" / "threshold-changes.jsonl"
    )
    entry = {
        "schema_version": 1,
        "ts": _iso(now),
        "old_sha256": old_sha,
        "new_sha256": new_sha,
        "changed_keys": [
            k.strip() for k in str(args.changed_keys or "").split(",") if k.strip()
        ],
        "reason": str(args.reason).strip()[:300],
        "approvers": approvers,
        "pr": int(args.pr) if str(args.pr).isdigit() else args.pr,
        "baseline_impact": str(args.baseline_impact or "none").strip()[:200],
        "recorded_by": "human-approved-pr",
    }
    try:
        _append_line_fsync(log_path, json.dumps(entry, ensure_ascii=False))
    except OSError as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"cannot append threshold log: {exc}",
                    "exit_code": 3,
                },
                ensure_ascii=False,
            )
        )
        return 3
    print(
        json.dumps(
            {"ok": True, "path": str(log_path), "ts": _iso(now)}, ensure_ascii=False
        )
    )
    return 0


# ── CLI ─────────────────────────────────────────────────────────────────


def _add_common(p):
    p.add_argument(
        "--runtime-root",
        default=None,
        help="runtime root (default: SOLOCORP_RUNTIME_ROOT or /data/projects/Lab-solocorp-os2.4)",
    )
    p.add_argument(
        "--now", default=None, help="test/harness clock: ISO-8601 UTC or YYYY-MM-DD"
    )


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="ops-monitor.py", description="Phase 5 production monitoring (report-only)"
    )
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("collect", help="probe services and append samples")
    _add_common(p)
    p.add_argument("--config", default=None)
    p.set_defaults(func=cmd_collect)

    p = sub.add_parser("evaluate", help="evaluate samples against D1 decision table")
    _add_common(p)
    p.add_argument("--config", default=None)
    p.set_defaults(func=cmd_evaluate)

    p = sub.add_parser("blind-check", help="independent monitor-blind detector")
    _add_common(p)
    p.add_argument("--config", default=None)
    p.set_defaults(func=cmd_blind_check)

    p = sub.add_parser("ack", help="acknowledge an active alert (role allowlist)")
    _add_common(p)
    p.add_argument("alert_id")
    p.add_argument("--role", required=True)
    p.add_argument("--actor", default=None)
    p.add_argument("--note", default=None)
    p.set_defaults(func=cmd_ack)

    p = sub.add_parser(
        "resolve", help="resolve an active alert (role allowlist, note required)"
    )
    _add_common(p)
    p.add_argument("alert_id")
    p.add_argument("--role", required=True)
    p.add_argument("--actor", default=None)
    p.add_argument("--note", required=True)
    p.set_defaults(func=cmd_resolve)

    p = sub.add_parser(
        "validate-config", help="validate config/ops-monitor.json schema"
    )
    _add_common(p)
    p.add_argument("--config", default=None)
    p.set_defaults(func=cmd_validate_config)

    p = sub.add_parser(
        "record-threshold-change", help="append §10.9 threshold change-control record"
    )
    _add_common(p)
    p.add_argument("--old-sha256", required=True)
    p.add_argument("--new-sha256", required=True)
    p.add_argument("--changed-keys", default="")
    p.add_argument("--reason", required=True)
    p.add_argument(
        "--approvers", required=True, help="comma list — must include architect,ceo"
    )
    p.add_argument("--pr", required=True)
    p.add_argument("--baseline-impact", default="none")
    p.set_defaults(func=cmd_record_threshold_change)
    return ap


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except OpsConfigError as exc:
        print(
            json.dumps(
                {"ok": False, "error": str(exc), "exit_code": 2}, ensure_ascii=False
            )
        )
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    except OpsWriteError as exc:
        print(
            json.dumps(
                {"ok": False, "error": _scrub(str(exc)), "exit_code": 3},
                ensure_ascii=False,
            )
        )
        print(f"❌ {exc}", file=sys.stderr)
        return 3
    except OpsEvalError as exc:
        print(
            json.dumps(
                {"ok": False, "error": _scrub(str(exc)), "exit_code": 1},
                ensure_ascii=False,
            )
        )
        print(f"❌ {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
