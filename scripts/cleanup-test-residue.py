#!/usr/bin/env python3
"""Move known test residue out of a SoloCorp data directory (never delete).

Background (F09, 2026-12-05): packaging/proof runs used the default data root,
so probe drafts landed in a real user directory::

    ~/.local/share/solocorp/central_bus/content/rung-1-clean-venv-proof_*.md
    ~/.local/share/solocorp/central_bus/content/pipx-proof_*.md
    ...

Cleaning rule is deliberately conservative: only files whose names match the
documented probe patterns move, and ``campaign-*`` evidence, Thai-titled user
drafts and hidden files are never touched. Files are **moved**, not deleted,
into ``<data>/central_bus/content/_test-residue/`` and every move is recorded
in ``_test-residue/MANIFEST.txt``.

Usage::

    python scripts/cleanup-test-residue.py                 # dry run (default)
    python scripts/cleanup-test-residue.py --apply         # move + manifest
    python scripts/cleanup-test-residue.py --data-dir ~/.local/share/solocorp --apply

Exit codes: 0 = inspected/clean · 1 = content dir missing/unreadable · 2 = move
failed. A failed check is never reported as success (rules/06 §7).
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

DEST_DIRNAME = "_test-residue"
MANIFEST_NAME = "MANIFEST.txt"

#: (glob, human reason) — specific patterns first so the manifest says why.
RESIDUE_RULES: tuple[tuple[str, str], ...] = (
    ("rung-1-*", "Rung 1 clean-venv proof draft"),
    ("cli-draft-proof*", "CLI draft proof after pip install"),
    ("from-repo-cwd*", "working-directory contamination probe"),
    ("first_*", "Rung 1 first-task probe"),
    ("*-proof*", "packaging/proof draft"),
)

#: Never move user-created content or previous quarantine output.
EXCLUDED_PREFIXES = ("campaign-", "campaign_", DEST_DIRNAME)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _default_data_dir() -> Path:
    """``SOLOCORP_DATA_DIR`` else the XDG install location (never the cwd)."""

    explicit = os.environ.get("SOLOCORP_DATA_DIR", "").strip()
    if explicit:
        return Path(explicit).expanduser().resolve()

    from axis_mcp import paths  # noqa: PLC0415 - keep --help import-light

    return paths.default_data_root()


def _match_reason(name: str) -> str | None:
    """Return the rule that marks ``name`` as test residue, else ``None``."""

    if not name or name.startswith("."):
        return None
    if name.startswith(EXCLUDED_PREFIXES):
        return None
    # Thai titles are user work; never move them even if a probe-like suffix
    # was appended by hand.
    if any("\u0e00" <= ch <= "\u0e7f" for ch in name):
        return None
    for pattern, reason in RESIDUE_RULES:
        if fnmatch(name, pattern):
            return reason
    return None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _unique_destination(destination_dir: Path, name: str) -> Path:
    """Never overwrite an earlier quarantine copy."""

    candidate = destination_dir / name
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    counter = 2
    while True:
        candidate = destination_dir / f"{stem}-{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def _inspect(content_dir: Path) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for path in sorted(content_dir.iterdir(), key=lambda item: item.name):
        if not path.is_file():
            continue
        reason = _match_reason(path.name)
        if reason is None:
            continue
        stat = path.stat()
        found.append(
            {
                "path": path,
                "name": path.name,
                "bytes": stat.st_size,
                "mtime": datetime.fromtimestamp(
                    stat.st_mtime, timezone.utc
                ).isoformat(),
                "sha256": _sha256(path),
                "reason": reason,
            }
        )
    return found


def _manifest_block(
    moved: list[dict[str, Any]], data_dir: Path, content_dir: Path, destination: Path
) -> str:
    rules = " | ".join(pattern for pattern, _ in RESIDUE_RULES)
    lines = [
        "=" * 78,
        f"Test residue move — {_now().isoformat()}",
        "=" * 78,
        f"Data dir      : {data_dir}",
        f"Content dir   : {content_dir}",
        f"Destination   : {destination}",
        "Why           : packaging/proof runs wrote probe drafts into a real",
        "                user data directory before tests isolated",
        "                SOLOCORP_DATA_DIR. Nothing was deleted.",
        f"Rules         : {rules}",
        "Excluded      : campaign-* / campaign_* / Thai-titled drafts / hidden files",
        "",
        f"Moved {len(moved)} file(s):",
    ]
    for entry in moved:
        lines.extend(
            [
                f"  {entry['name']}",
                f"    bytes={entry['bytes']} sha256={entry['sha256']}",
                f"    mtime={entry['mtime']} matched={entry['reason']}",
                f"    original={entry['path']}",
            ]
        )
    total_bytes = sum(entry["bytes"] for entry in moved)
    lines.extend(["", f"Total: {len(moved)} file(s), {total_bytes} bytes", ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Move known test residue to _test-residue/ (never deletes)."
    )
    parser.add_argument(
        "--data-dir",
        default="",
        help="SoloCorp data root (default: SOLOCORP_DATA_DIR or XDG location)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="perform the move; without it the script only lists matches",
    )
    args = parser.parse_args(argv)

    data_dir = (
        Path(args.data_dir).expanduser().resolve()
        if args.data_dir.strip()
        else _default_data_dir()
    )
    content_dir = data_dir / "central_bus" / "content"
    destination = content_dir / DEST_DIRNAME

    if not content_dir.is_dir():
        print(f"content directory not found: {content_dir}", file=sys.stderr)
        return 1

    try:
        found = _inspect(content_dir)
    except OSError as exc:
        print(f"could not inspect {content_dir}: {exc}", file=sys.stderr)
        return 1

    if not found:
        print(f"nothing to move under {content_dir}")
        return 0

    action = "MOVE" if args.apply else "DRY-RUN"
    for entry in found:
        print(
            f"[{action}] {entry['name']}  ({entry['bytes']} bytes, {entry['reason']})"
        )

    if not args.apply:
        print(f"dry run: {len(found)} file(s) would move to {destination}")
        print("re-run with --apply to move them")
        return 0

    destination.mkdir(parents=True, exist_ok=True)
    moved: list[dict[str, Any]] = []
    for entry in found:
        source = entry["path"]
        target = _unique_destination(destination, entry["name"])
        try:
            shutil.move(str(source), str(target))
        except OSError as exc:
            print(f"move failed for {source}: {exc}", file=sys.stderr)
            return 2
        if not target.is_file() or source.exists():
            print(f"move was not atomic/complete for {source}", file=sys.stderr)
            return 2
        moved.append({**entry, "destination": target})

    manifest = destination / MANIFEST_NAME
    with manifest.open("a", encoding="utf-8") as handle:
        handle.write(_manifest_block(moved, data_dir, content_dir, destination))

    print(f"moved {len(moved)} file(s) to {destination}")
    print(f"manifest: {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
