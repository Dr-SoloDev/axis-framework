#!/usr/bin/env python3
"""Validate locked-tests manifest ↔ markers ↔ pytest collection (EX-7 / F-1).

Checks:
1. ``tests/locked-tests.txt`` format: ``nodeid | owner= | date=YYYY-MM-DD | reason=``
2. every nodeid file exists; no duplicates; valid date; non-empty owner/reason
3. **bidirectional:** manifest nodeids == tests collected with ``pytest -m locked``
4. **existence:** every manifest nodeid exists in the real pytest collection

Exit codes: 0 = valid · 1 = findings · 2 = usage/collection error (fail-closed).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / "tests" / "locked-tests.txt"

ENTRY_RE = re.compile(
    r"^(?P<nodeid>[^\s|]+)\s*\|\s*owner=(?P<owner>[^|]+?)\s*\|\s*"
    r"date=(?P<date>\d{4}-\d{2}-\d{2})\s*\|\s*reason=(?P<reason>.+?)\s*$"
)


def parse_manifest(path: Path = MANIFEST) -> tuple[list[dict[str, str]], list[str]]:
    entries: list[dict[str, str]] = []
    findings: list[str] = []
    if not path.is_file():
        return entries, [f"manifest missing: {path}"]
    seen: set[str] = set()
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = ENTRY_RE.match(line)
        if not match:
            findings.append(f"line {lineno}: malformed line: {raw!r}")
            continue
        entry = match.groupdict()
        entry["owner"] = entry["owner"].strip()
        entry["reason"] = entry["reason"].strip()
        nodeid = entry["nodeid"]
        if nodeid in seen:
            findings.append(f"line {lineno}: duplicate nodeid: {nodeid}")
        seen.add(nodeid)
        file_part = nodeid.split("::", 1)[0]
        if not (REPO_ROOT / file_part).is_file():
            findings.append(f"line {lineno}: nodeid file missing: {file_part}")
        if not entry["owner"]:
            findings.append(f"line {lineno}: owner empty: {nodeid}")
        if not entry["reason"]:
            findings.append(f"line {lineno}: reason empty: {nodeid}")
        try:
            date.fromisoformat(entry["date"])
        except ValueError:
            findings.append(f"line {lineno}: bad date {entry['date']!r}: {nodeid}")
        entries.append(entry)
    return entries, findings


def collect_nodeids(marker_expr: str | None = None) -> set[str]:
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/",
        "--collect-only",
        "-q",
        "-o",
        "addopts=",
        "-p",
        "no:cacheprovider",
    ]
    if marker_expr:
        cmd += ["-m", marker_expr]
    proc = subprocess.run(
        cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=240
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"pytest collection failed (marker={marker_expr!r}): "
            f"{(proc.stdout or '')[-400:]} {(proc.stderr or '')[-400:]}"
        )
    return {
        line.strip()
        for line in proc.stdout.splitlines()
        if "::" in line and line.strip().startswith("tests/")
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate locked-tests manifest.")
    parser.add_argument("--manifest", default=str(MANIFEST))
    args = parser.parse_args(argv)

    entries, findings = parse_manifest(Path(args.manifest))
    try:
        all_ids = collect_nodeids(None)
        locked_ids = collect_nodeids("locked")
    except Exception as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2

    manifest_ids = {e["nodeid"] for e in entries}
    missing_marker = sorted(manifest_ids - locked_ids)
    not_in_manifest = sorted(locked_ids - manifest_ids)
    dangling = sorted(manifest_ids - all_ids)
    if missing_marker:
        findings.append(
            "manifest entries not collected with -m locked: "
            + ", ".join(missing_marker)
        )
    if not_in_manifest:
        findings.append(
            "tests marked @pytest.mark.locked but not in manifest: "
            + ", ".join(not_in_manifest)
        )
    if dangling:
        findings.append("dangling manifest nodeids: " + ", ".join(dangling))

    if findings:
        print(f"❌ locked-tests validation FAILED ({len(findings)} findings)")
        for f in findings:
            print(f"   - {f}")
        return 1
    print(
        f"✅ locked-tests OK: {len(manifest_ids)} manifest entries == "
        f"{len(locked_ids)} @pytest.mark.locked collected"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
