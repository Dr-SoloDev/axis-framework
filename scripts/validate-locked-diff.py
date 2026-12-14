#!/usr/bin/env python3
"""Locked-tests diff gate (EX-7 / F-1) — CI pull_request only.

Policy (docs/plans/TEST-TRUST-POLICY-v1.0.md): changing a locked test requires
label ``test-change`` + reason + QA approval + spec version. Mechanically this
gate fails when a PR modifies a locked test file (any file referenced by
``tests/locked-tests.txt``) unless BOTH:
  - the PR carries the ``test-change`` label, and
  - ``tests/locked-tests.txt`` is also changed (recording reason/date/owner).

Exit codes: 0 = pass · 1 = policy violation · 2 = git/usage error (fail-closed).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_REL = "tests/locked-tests.txt"
MANIFEST = REPO_ROOT / MANIFEST_REL
REQUIRED_LABEL = "test-change"


def locked_test_files(manifest: Path = MANIFEST) -> set[str]:
    files: set[str] = set()
    if not manifest.is_file():
        return files
    for raw in manifest.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        nodeid = line.split("|", 1)[0].strip()
        if "::" in nodeid:
            files.add(nodeid.split("::", 1)[0])
    return files


def parse_labels(raw: str) -> set[str]:
    return {p.strip() for p in (raw or "").split(",") if p.strip()}


def evaluate_changes(
    changed_files: set[str], labels: set[str], locked_files: set[str] | None = None
) -> tuple[bool, str]:
    """Pure decision helper (testable). Returns (ok, message)."""
    locked = locked_files if locked_files is not None else locked_test_files()
    touched = sorted(changed_files & locked)
    if not touched:
        return True, "no locked test file changed"
    has_label = REQUIRED_LABEL in labels
    manifest_touched = MANIFEST_REL in changed_files
    if has_label and manifest_touched:
        return True, (
            f"locked test change allowed: {len(touched)} file(s), "
            f"label {REQUIRED_LABEL!r} + manifest updated"
        )
    missing = []
    if not has_label:
        missing.append(f"label {REQUIRED_LABEL!r}")
    if not manifest_touched:
        missing.append(f"{MANIFEST_REL} update (reason + date)")
    return False, (
        "locked test file(s) changed without "
        + " and ".join(missing)
        + ": "
        + ", ".join(touched)
    )


def changed_since(base: str) -> set[str]:
    proc = subprocess.run(
        ["git", "diff", "--name-only", base, "HEAD"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"git diff {base}..HEAD failed: {(proc.stderr or proc.stdout).strip()[:300]}"
        )
    return {line.strip() for line in proc.stdout.splitlines() if line.strip()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Locked-tests diff gate.")
    parser.add_argument(
        "--base", required=True, help="base git SHA/ref to diff HEAD against"
    )
    parser.add_argument("--labels", default="", help="comma-separated PR labels")
    args = parser.parse_args(argv)

    try:
        changed = changed_since(args.base)
    except Exception as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    ok, message = evaluate_changes(changed, parse_labels(args.labels))
    if not ok:
        print(f"❌ locked-tests diff gate: {message}")
        print(
            "   Policy: label 'test-change' + reason + QA approval + spec version; "
            "update tests/locked-tests.txt in the same PR."
        )
        return 1
    print(f"✅ locked-tests diff gate: {message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
