"""restart-mcp.sh — per-location staleness, duplicate generation sets, targeted kill.

Regression context (2026-12-15):
- The old script compared every process against the caller tree's newest
  `axis_mcp/*.py`. A worktree checked out at 03:18 has every file mtime =
  03:18, so all 18 processes from other locations (main repo, witty-otter)
  were reported STALE — a false positive.
- OpenCode keys MCP processes by the literal directory string, so the main
  repo opened through `~/projects/...` (symlink) alongside `/data/projects/...`
  produced two generation sets for one realpath; the script now groups by
  realpath, flags duplicates, and can kill only the targeted set.

Isolation: a fake `ps` earlier on PATH reports only the dummy sleep processes
spawned by the test (`python -c ... -m axis_mcp.fake`), so the tests never
see — or touch — the real MCP processes or real locations.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
RESTART_SH = REPO_ROOT / "scripts" / "restart-mcp.sh"

pytestmark = pytest.mark.skipif(
    not Path("/proc/self/cwd").exists() or sys.platform == "win32",
    reason="restart-mcp.sh is Linux-only (reads /proc, ps etimes)",
)


def _spawn(location: Path) -> subprocess.Popen:
    """Dummy process whose cmdline matches `-m axis_mcp.`."""
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(120)", "-m", "axis_mcp.fake"],
        cwd=str(location),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(0.2)
    assert proc.poll() is None
    return proc


def _make_location(root: Path, name: str, *, source_offset_s: int = -3600) -> Path:
    loc = root / name
    (loc / "axis_mcp").mkdir(parents=True)
    src = loc / "axis_mcp" / "fake.py"
    src.write_text("# fake\n", encoding="utf-8")
    stamp = time.time() + source_offset_s
    os.utime(src, (stamp, stamp))
    return loc


def _fake_ps(tmp_path: Path, rows: list[tuple[int, int]]) -> Path:
    """Fake `ps` printing `<pid> <etimes> /usr/bin/python3 ... -m axis_mcp.fake`."""
    bin_dir = tmp_path / "fakebin"
    bin_dir.mkdir(exist_ok=True)
    script = bin_dir / "ps"
    lines = ["#!/bin/sh"]
    for pid, etimes in rows:
        lines.append(f'echo "{pid} {etimes} /usr/bin/python3 x -m axis_mcp.fake"')
    script.write_text("\n".join(lines) + "\n", encoding="utf-8")
    script.chmod(0o755)
    return bin_dir


def _run(
    tmp_path: Path, rows: list[tuple[int, int]], *args: str
) -> subprocess.CompletedProcess:
    bin_dir = _fake_ps(tmp_path, rows)
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
    return subprocess.run(
        ["bash", str(RESTART_SH), *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    # zombie?
    stat = Path(f"/proc/{pid}/stat")
    if stat.exists():
        try:
            return stat.read_text().split(") ")[1].split()[0] != "Z"
        except (OSError, IndexError):
            return True
    return True


@pytest.fixture
def procs():
    started: list[subprocess.Popen] = []

    def spawn(loc: Path) -> int:
        p = _spawn(loc)
        started.append(p)
        return p.pid

    yield spawn
    for p in started:
        if p.poll() is None:
            p.kill()
            p.wait(timeout=5)


def test_stale_uses_each_process_own_location_tree(tmp_path, procs):
    """A process is stale vs ITS cwd tree — never vs the caller's worktree."""
    old_loc = _make_location(tmp_path, "loc-old", source_offset_s=-3600)
    new_loc = _make_location(tmp_path, "loc-new", source_offset_s=7200)
    p_old = procs(old_loc)
    p_new = procs(new_loc)

    result = _run(tmp_path, [(p_old, 30), (p_new, 30)])
    out = result.stdout
    assert result.returncode == 0, result.stderr
    lines = {ln.split()[0]: ln for ln in out.splitlines() if ln[:1].isdigit()}
    assert "current" in lines[str(p_old)]
    assert "STALE" in lines[str(p_new)]
    assert "stale: 1" in out
    assert "generations: 2" in out


def test_duplicate_sets_detected_across_symlink_alias(tmp_path, procs):
    """Same realpath reached via real dir + symlink alias = 2 sets, flagged."""
    real = _make_location(tmp_path, "repo-real")
    alias = tmp_path / "repo-alias"
    alias.symlink_to(real, target_is_directory=True)
    p_real = procs(real)
    p_alias = procs(alias)

    result = _run(tmp_path, [(p_real, 300), (p_alias, 20)])
    out = result.stdout
    assert f"{real} — generations: 2  stale: 0" in out
    assert "duplicate modules: 1" in out
    assert "⚠️  DUPLICATE:" in out
    assert f"{real} :: " in out and "×2 (pids" in out


def test_dry_run_default_never_kills(tmp_path, procs):
    loc = _make_location(tmp_path, "loc")
    p = procs(loc)
    result = _run(tmp_path, [(p, 10)])
    assert result.returncode == 0
    assert "DRY RUN" in result.stdout
    assert _alive(p)


def test_kill_pids_kills_only_named_process(tmp_path, procs):
    loc = _make_location(tmp_path, "loc")
    p1 = procs(loc)
    p2 = procs(loc)
    result = _run(tmp_path, [(p1, 10), (p2, 10)], "--kill-pids", str(p1))
    assert result.returncode == 0, result.stderr
    assert f"Sending TERM to: {p1}" in result.stdout
    assert not _alive(p1)
    assert _alive(p2)


def test_kill_pids_refuses_unknown_pid_and_kills_nothing(tmp_path, procs):
    loc = _make_location(tmp_path, "loc")
    p = procs(loc)
    result = _run(tmp_path, [(p, 10)], "--kill-pids", f"{p},999999")
    assert result.returncode == 2
    assert "refusing --kill-pids" in result.stderr
    assert _alive(p)


def test_kill_dupe_sets_kills_older_set_keeps_newest(tmp_path, procs):
    dup = _make_location(tmp_path, "dup")
    solo = _make_location(tmp_path, "solo")
    p_old = procs(dup)  # older set (etimes 300 → started earlier)
    p_new = procs(dup)  # newest set (etimes 20)
    p_solo = procs(solo)
    rows = [(p_old, 300), (p_new, 20), (p_solo, 10)]

    result = _run(tmp_path, rows, "--kill-dupe-sets")
    assert result.returncode == 0, result.stderr
    assert "duplicate-set targets (older instances only" in result.stdout
    assert p_old not in [p_new, p_solo]
    assert not _alive(p_old)
    assert _alive(p_new)
    assert _alive(p_solo)


def test_kill_dupe_sets_nothing_when_all_single_sets(tmp_path, procs):
    loc = _make_location(tmp_path, "loc")
    p = procs(loc)
    result = _run(tmp_path, [(p, 10)], "--kill-dupe-sets")
    assert result.returncode == 0
    assert "no duplicate module instance" in result.stdout
    assert _alive(p)


def test_help_lists_targeted_modes():
    result = subprocess.run(
        ["bash", str(RESTART_SH), "--help"], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0
    assert "--kill-pids" in result.stdout
    assert "--kill-dupe-sets" in result.stdout
    assert "--stale-only" in result.stdout
