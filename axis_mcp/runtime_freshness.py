"""Is this running MCP server built from the code currently on disk?

An MCP server loads its modules once at startup. Every edit after that is
invisible to it until the process restarts, so a tool can answer confidently
from code that no longer exists. On 2026-11-02 the qa MCP answered with a
"pending" seed that had already been deleted from `qa_mcp.py` two hours
earlier — nothing in the response said so.

This module answers it in two facts, both of which the process already knows:

* when this process started (``/proc/<pid>/stat`` field 22 + boot time,
  falling back to ``ps -o etimes`` — never the ``/proc/<pid>`` directory
  mtime, which the kernel bumps while the process runs), and
* when any source file under ``axis_mcp/`` was last modified.

If a source file is newer than the process, the process is stale and must be
restarted. No git, no build stamp, no hash to compare — one boolean.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parent

# Filesystem timestamps are coarse; ignore edits within this window of startup
# so a touch during interpreter import does not raise a false alarm.
STARTUP_TOLERANCE_SECONDS = 1.0

# Keep responses small: the newest few offenders are enough to act on.
MAX_REPORTED_SOURCES = 5


def _windows_process_start_epoch() -> float | None:
    """Return this process's creation time on Windows, or None if unavailable."""

    try:
        import ctypes
        from ctypes import wintypes
    except ImportError:  # pragma: no cover - ctypes is part of CPython
        return None

    process_query_limited_information = 0x1000
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(process_query_limited_information, False, os.getpid())
    if not handle:
        return None

    created = wintypes.FILETIME()
    exited = wintypes.FILETIME()
    kernel = wintypes.FILETIME()
    user = wintypes.FILETIME()
    try:
        ok = kernel32.GetProcessTimes(
            handle,
            ctypes.byref(created),
            ctypes.byref(exited),
            ctypes.byref(kernel),
            ctypes.byref(user),
        )
    finally:
        kernel32.CloseHandle(handle)
    if not ok:
        return None

    # FILETIME: 100-nanosecond ticks since 1601-01-01 UTC.
    ticks = (created.dwHighDateTime << 32) | created.dwLowDateTime
    return ticks / 10_000_000 - 11_644_473_600


def _boot_time() -> float:
    with open("/proc/stat", encoding="ascii") as handle:
        for line in handle:
            if line.startswith("btime"):
                return float(line.split()[1])
    raise OSError("btime missing from /proc/stat")


def _proc_stat_start_epoch(pid: int) -> float | None:
    """Start epoch from ``/proc/<pid>/stat`` field 22 (ticks since boot) + btime."""

    try:
        raw = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
        fields = raw.rsplit(")", 1)[1].split()
        ticks = os.sysconf("SC_CLK_TCK")
        return _boot_time() + int(fields[19]) / ticks
    except (OSError, ValueError, IndexError):
        return None


def _ps_elapsed_start_epoch(pid: int) -> float | None:
    """Fallback: ``ps -o etimes`` (seconds since start) → now - elapsed."""

    try:
        proc = subprocess.run(
            ["ps", "-o", "etimes=", "-p", str(pid)],
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    text = proc.stdout.strip()
    if not text.isdigit():
        return None
    return time.time() - int(text)


def process_start_epoch(pid: int) -> float | None:
    """Real start epoch of a POSIX process, or None when neither source works.

    Primary: ``/proc/<pid>/stat`` field 22 (+ ``btime`` from ``/proc/stat``).
    Fallback: ``ps -o etimes``. Deliberately NOT the mtime of ``/proc/<pid>``:
    the kernel bumps that directory's mtime while the process runs (seen 8 s
    after spawn, 2026-12-15), so it under-reports the process age and can mask
    a process that IS stale.
    """

    start = _proc_stat_start_epoch(pid)
    if start is not None:
        return start
    return _ps_elapsed_start_epoch(pid)


def _process_start_epoch() -> float | None:
    """Return the epoch second this process started, or None if unavailable.

    POSIX reads the real start time via ``process_start_epoch`` (stat field 22
    with a ``ps`` fallback); Windows asks the kernel for the process creation
    time. Either way callers get ``unknown`` rather than a wrong answer when
    the platform cannot supply it.
    """

    if sys.platform == "win32":
        return _windows_process_start_epoch()
    return process_start_epoch(os.getpid())


def _iso(epoch: float | None) -> str | None:
    if epoch is None:
        return None
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


def _sources_by_mtime() -> list[tuple[float, Path]]:
    found: list[tuple[float, Path]] = []
    for path in PACKAGE_ROOT.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        try:
            found.append((path.stat().st_mtime, path))
        except OSError:
            continue
    found.sort(key=lambda item: item[0], reverse=True)
    return found


def freshness() -> dict[str, Any]:
    """Report whether this process is running the code that is on disk now."""

    started = _process_start_epoch()
    sources = _sources_by_mtime()
    newest = sources[0][0] if sources else None

    if started is None:
        return {
            "status": "unknown",
            "restart_required": False,
            "reason": "process start time unavailable on this platform",
            "process_started_at": None,
            "newest_source_at": _iso(newest),
            "newer_source_count": 0,
            "newer_sources": [],
        }

    newer = [
        (mtime, path)
        for mtime, path in sources
        if mtime > started + STARTUP_TOLERANCE_SECONDS
    ]

    if newer:
        names = [
            path.relative_to(PACKAGE_ROOT.parent).as_posix()
            for _, path in newer[:MAX_REPORTED_SOURCES]
        ]
        return {
            "status": "stale",
            "restart_required": True,
            "reason": "source files changed after this process started",
            "process_started_at": _iso(started),
            "newest_source_at": _iso(newest),
            "newer_source_count": len(newer),
            "newer_sources": names,
        }

    return {
        "status": "current",
        "restart_required": False,
        "reason": "no source file is newer than this process",
        "process_started_at": _iso(started),
        "newest_source_at": _iso(newest),
        "newer_source_count": 0,
        "newer_sources": [],
    }


def with_freshness(payload: dict[str, Any]) -> dict[str, Any]:
    """Return ``payload`` plus a ``runtime`` block describing staleness."""

    return {**payload, "runtime": freshness()}
