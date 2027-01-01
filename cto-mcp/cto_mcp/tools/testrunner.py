"""Allowlisted pytest runner (D1 R4 / tool #6).

The suite allowlist in ``cto.config.json`` is the security boundary: a caller
passes only a suite id — never a path — and every suite path was validated
to stay inside the project root at config load time. No shell, argv only.
"""

from __future__ import annotations

import subprocess
import sys
import time

from ..config import ID_RE
from ..paths import PathError, resolve_inside
from . import evidence as evidence_tools


def run(ctx, suite_id, project_id="", task_id="") -> dict:
    if not isinstance(suite_id, str) or not ID_RE.fullmatch(suite_id):
        return {"ok": False, "error": "invalid_suite_id"}
    suite = ctx.config.suites.get(suite_id)
    if suite is None:
        return {
            "ok": False,
            "error": "unknown_suite",
            "valid_suites": sorted(ctx.config.suites),
        }

    resolved = []
    for rel in suite["paths"]:
        try:
            p = resolve_inside(ctx.config.root, rel)
        except PathError as exc:
            return {"ok": False, "error": "path_escape", "message": str(exc)}
        if not p.exists():
            return {"ok": False, "error": "suite_path_missing", "path": rel}
        resolved.append(p)

    timeout = float(
        suite.get("timeout_seconds") or ctx.config.safety.get("timeout_seconds") or 300
    )
    runner = list(
        suite.get("runner") or ctx.config.runner or ["python", "-m", "pytest"]
    )
    argv = [sys.executable if token == "python" else token for token in runner]
    argv += [str(p) for p in resolved] + ["-q"]

    started = time.perf_counter()
    try:
        proc = subprocess.run(
            argv,
            cwd=str(ctx.config.root),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        ev = evidence_tools.record(
            ctx,
            task_id or f"suite-{suite_id}",
            "error",
            suite_id=suite_id,
            note=f"timeout after {timeout}s",
        )
        ctx.ledger.append(
            "test_run",
            suite_id=suite_id,
            exit_code=None,
            result="error",
            duration_ms=round((time.perf_counter() - started) * 1000),
        )
        return {
            "ok": True,
            "suite_id": suite_id,
            "exit_code": None,
            "result": "error",
            "timeout": True,
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "evidence": ev,
        }
    except OSError as exc:
        return {"ok": False, "error": "runner_failed", "message": str(exc)}

    duration = round((time.perf_counter() - started) * 1000)
    limit = int(ctx.config.safety.get("max_output_chars") or 4000)
    tail_out = (proc.stdout or "")[-limit:]
    tail_err = (proc.stderr or "")[-limit:]
    result = "passed" if proc.returncode == 0 else "failed"

    ev = evidence_tools.record(
        ctx,
        task_id or f"suite-{suite_id}",
        result,
        suite_id=suite_id,
        note=f"exit={proc.returncode}",
    )
    ctx.ledger.append(
        "test_run",
        suite_id=suite_id,
        exit_code=proc.returncode,
        result=result,
        duration_ms=duration,
        project_id=str(project_id or ""),
    )
    return {
        "ok": True,
        "suite_id": suite_id,
        "exit_code": proc.returncode,
        "result": result,
        "duration_ms": duration,
        "output_tail": tail_out,
        "stderr_tail": tail_err,
        "evidence": ev,
    }
