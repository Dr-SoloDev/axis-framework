"""Hermeticity guard for central_bus/tests/test_queue.py::TestJsonlBackwardCompat.

INT-20261215-01 · spec v0.1 (approved 2026-12-15).

TestJsonlBackwardCompat used to write into the repository's real ``bus/queue/``
directory (``normal.jsonl`` + ``*.offset``). This guard snapshots metadata of
``bus/queue/`` before and after running that class in a subprocess and fails if
anything changed. It never opens files for display and never follows symlinks.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
REPO_QUEUE_DIR = REPO_ROOT / "bus" / "queue"
GUARDED_TEST = "central_bus/tests/test_queue.py"
GUARDED_SELECTOR = "TestJsonlBackwardCompat"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _snapshot(root: Path) -> dict[str, tuple[str, int, str | None]]:
    """Read-only snapshot: ``{relpath: (kind, size, sha256_or_none)}``.

    - Directories are recorded as entries so a newly created empty directory
      (e.g. ``dead_letter/``) is detected.
    - Symlinks are never followed and never opened: only their metadata is
      recorded, never their target content.
    - File contents are never included; sha256 is a fingerprint only.
    """
    if not root.exists() and not root.is_symlink():
        return {}
    if root.is_symlink():
        return {".": ("symlink", 0, None)}

    snapshot: dict[str, tuple[str, int, str | None]] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(dirpath)
        for name in dirnames:
            path = base / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                snapshot[rel] = ("symlink", 0, None)
            else:
                snapshot[rel] = ("dir", 0, None)
        for name in filenames:
            path = base / name
            rel = path.relative_to(root).as_posix()
            try:
                if path.is_symlink():
                    snapshot[rel] = ("symlink", 0, None)
                else:
                    snapshot[rel] = ("file", path.stat().st_size, _sha256(path))
            except OSError as exc:
                snapshot[rel] = ("unreadable", 0, type(exc).__name__)
    return snapshot


def _diff(
    before: dict[str, tuple[str, int, str | None]],
    after: dict[str, tuple[str, int, str | None]],
) -> dict[str, list[str]]:
    return {
        "added": sorted(set(after) - set(before)),
        "removed": sorted(set(before) - set(after)),
        "changed": sorted(
            k for k in (set(before) & set(after)) if before[k] != after[k]
        ),
    }


def test_jsonl_backward_compat_leaves_repo_queue_unchanged() -> None:
    before = _snapshot(REPO_QUEUE_DIR)

    env = {k: v for k, v in os.environ.items() if k != "PYTEST_ADDOPTS"}
    args = [
        sys.executable,
        "-m",
        "pytest",
        GUARDED_TEST,
        "-k",
        GUARDED_SELECTOR,
        "-q",
        "-p",
        "no:cacheprovider",
        "--no-cov",
    ]
    proc = subprocess.run(
        args,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
        shell=False,
    )

    after = _snapshot(REPO_QUEUE_DIR)
    diff = _diff(before, after)

    assert proc.returncode == 0, (
        f"guarded subprocess failed with exit code {proc.returncode}\n"
        f"command: {' '.join(args)}\n"
        f"--- stdout ---\n{proc.stdout}\n"
        f"--- stderr ---\n{proc.stderr}"
    )
    assert after == before, (
        "TestJsonlBackwardCompat modified the repository bus/queue/ directory "
        f"(metadata only: added={diff['added']} removed={diff['removed']} "
        f"changed={diff['changed']})\n"
        f"before={before}\n"
        f"after={after}\n"
        f"--- subprocess stdout ---\n{proc.stdout}\n"
        f"--- subprocess stderr ---\n{proc.stderr}"
    )
