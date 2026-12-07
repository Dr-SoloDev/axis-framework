"""Portable organization memory (G2): export/import with a verified manifest.

ADR-043 D3: *portable by design, compounding by value*. The user's memory can
always leave the machine; switching cost comes from its value, not from
holding it hostage. This module is the one implementation of that promise.

A bundle is a directory::

    memory-bundle/
      manifest.json            # kind, schema_version, files[path, sha256, bytes]
      brain/...                # copied with their relative paths
      decisions/...
      central_bus/content/tasks/...

Rules enforced here (not documented and hoped for):

* **Secrets never leave.** Credential files, ``.env*``, keys and SQLite
  runtime files are excluded by name/suffix; excluded counts go in the
  manifest, never their content.
* **Privacy gate.** ``family-vault/``, ``private/`` and ``stories/`` are
  excluded (``rules/07-privacy.md``).
* **Import is fail-closed.** The whole manifest is validated (kind, schema,
  safe relative paths, sha256 of every file) before anything is written.
* **Nothing is deleted.** Changed files are backed up under
  ``<base>/.memory-import-backup/<stamp>/`` and only then replaced.
* **No guessing.** A missing root is reported and skipped; a tampered file
  aborts the import.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import paths

SCHEMA_VERSION = 1
BUNDLE_KIND = "solocorp-memory-bundle"
MANIFEST_NAME = "manifest.json"
BACKUP_DIRNAME = ".memory-import-backup"
MEMORY_ROOTS = ("brain", "decisions", "central_bus/content/tasks")

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_TOTAL_BYTES = 200 * 1024 * 1024

EXCLUDED_DIRS = frozenset(
    {
        "__pycache__",
        ".git",
        ".pytest_cache",
        BACKUP_DIRNAME,
        "family-vault",
        "private",
        "stories",
    }
)
EXCLUDED_NAMES = frozenset(
    {"provider.credentials.json", "id_rsa", "id_ed25519", "id_ecdsa"}
)
EXCLUDED_SUFFIXES = (
    ".key",
    ".pem",
    ".p12",
    ".db",
    ".db-wal",
    ".db-shm",
    ".pyc",
)


def memory_base() -> Path:
    """Where the org memory lives: the data root (checkout in dev)."""

    return paths.data_root()


def _now(now: datetime | None) -> datetime:
    return now if now is not None else datetime.now(timezone.utc)


def _stamp(now: datetime | None) -> str:
    return _now(now).strftime("%Y%m%dT%H%M%SZ")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _exclusion_reason(relative: Path) -> str | None:
    for part in relative.parts[:-1]:
        if part in EXCLUDED_DIRS:
            return f"excluded dir: {part}"
    name = relative.name
    if name in EXCLUDED_NAMES or name.startswith(".env"):
        return f"excluded name: {name}"
    for suffix in EXCLUDED_SUFFIXES:
        if name.endswith(suffix):
            return f"excluded suffix: {suffix}"
    return None


def collect_files(
    base: Path,
) -> tuple[list[dict[str, Any]], Counter, list[str]]:
    """Return (included, excluded_reasons, notes). Symlinks are never followed."""

    base = Path(base)
    included: list[dict[str, Any]] = []
    excluded: Counter = Counter()
    notes: list[str] = []
    total = 0
    for root_rel in MEMORY_ROOTS:
        root = base / root_rel
        if not root.exists():
            notes.append(f"missing root (skipped): {root_rel}")
            continue
        if not root.is_dir():
            notes.append(f"not a directory (skipped): {root_rel}")
            continue
        for path in sorted(root.rglob("*")):
            relative = path.relative_to(base)
            if path.is_symlink():
                excluded["symlink"] += 1
                continue
            if not path.is_file():
                continue
            reason = _exclusion_reason(relative)
            if reason:
                excluded[reason] += 1
                continue
            size = path.stat().st_size
            if size > MAX_FILE_BYTES:
                excluded[f"larger than {MAX_FILE_BYTES} bytes"] += 1
                continue
            if total + size > MAX_TOTAL_BYTES:
                excluded[f"bundle larger than {MAX_TOTAL_BYTES} bytes"] += 1
                continue
            total += size
            included.append(
                {"path": relative.as_posix(), "sha256": _sha256(path), "bytes": size}
            )
    return included, excluded, notes


def export_bundle(
    base: Path, out: Path, *, now: datetime | None = None
) -> dict[str, Any]:
    """Copy the memory roots under ``base`` into a new bundle at ``out``."""

    base = Path(base)
    out = Path(out)
    if not base.is_dir():
        raise ValueError(f"memory base is not a directory: {base}")
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"output directory is not empty: {out}")

    files, excluded, notes = collect_files(base)
    for entry in files:
        source = base / entry["path"]
        target = out / entry["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        if _sha256(target) != entry["sha256"]:
            raise RuntimeError(f"copy verification failed for {entry['path']}")

    manifest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": BUNDLE_KIND,
        "created_at": _now(now).isoformat(timespec="seconds"),
        "roots": [root for root in MEMORY_ROOTS if (base / root).is_dir()],
        "file_count": len(files),
        "total_bytes": sum(entry["bytes"] for entry in files),
        "files": files,
        "excluded": dict(sorted(excluded.items())),
        "notes": notes,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / MANIFEST_NAME).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def _safe_relative(raw: Any) -> Path:
    """A bundle path must stay relative and inside the bundle/base."""

    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("manifest file entry has no path")
    relative = Path(raw)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"unsafe path in manifest: {raw!r}")
    if relative.parts and ":" in relative.parts[0]:
        raise ValueError(f"drive-qualified path in manifest: {raw!r}")
    return relative


def read_manifest(bundle: Path) -> dict[str, Any]:
    """Parse and validate a bundle manifest (no file access beyond it)."""

    bundle = Path(bundle)
    path = bundle / MANIFEST_NAME
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"manifest.json is missing or invalid: {exc}") from exc
    if not isinstance(document, dict):
        raise ValueError("manifest.json must be a JSON object")
    if document.get("kind") != BUNDLE_KIND:
        raise ValueError(f"not a {BUNDLE_KIND}: kind={document.get('kind')!r}")
    if document.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"unsupported schema_version {document.get('schema_version')!r} "
            f"(this build reads {SCHEMA_VERSION})"
        )
    files = document.get("files")
    if not isinstance(files, list):
        raise ValueError("manifest.json has no files list")
    for entry in files:
        if not isinstance(entry, dict) or not isinstance(entry.get("sha256"), str):
            raise ValueError("manifest file entry must have path and sha256")
        _safe_relative(entry.get("path"))
    return document


def plan_import(bundle: Path, base: Path) -> dict[str, Any]:
    """Validate the whole bundle and describe what an import would do."""

    bundle = Path(bundle)
    base = Path(base)
    document = read_manifest(bundle)
    actions: list[dict[str, str]] = []
    for entry in document["files"]:
        relative = _safe_relative(entry["path"])
        source = bundle / relative
        if not source.is_file():
            raise ValueError(f"bundle file is missing: {relative.as_posix()}")
        digest = _sha256(source)
        if digest != entry["sha256"]:
            raise ValueError(
                f"sha256 mismatch for {relative.as_posix()} "
                "(the bundle was modified or corrupted)"
            )
        target = base / relative
        if not target.exists():
            action = "new"
        elif _sha256(target) == digest:
            action = "identical"
        else:
            action = "changed"
        actions.append({"path": relative.as_posix(), "action": action})
    counts = Counter(action["action"] for action in actions)
    return {
        "manifest": document,
        "actions": actions,
        "counts": {
            "new": counts.get("new", 0),
            "changed": counts.get("changed", 0),
            "identical": counts.get("identical", 0),
        },
    }


def apply_import(
    bundle: Path, base: Path, *, now: datetime | None = None
) -> dict[str, Any]:
    """Plan, back up every file to be replaced, then write. Never deletes."""

    base = Path(base)
    plan = plan_import(bundle, base)
    backup = base / BACKUP_DIRNAME / _stamp(now)
    written = 0
    backed_up = 0
    for action in plan["actions"]:
        if action["action"] == "identical":
            continue
        relative = _safe_relative(action["path"])
        source = Path(bundle) / relative
        target = base / relative
        if target.exists():
            destination = backup / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, destination)
            backed_up += 1
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + ".import.tmp")
        shutil.copyfile(source, temporary)
        os.replace(temporary, target)
        written += 1
    return {
        "written": written,
        "backed_up": backed_up,
        "backup_dir": str(backup) if backed_up else None,
        "counts": plan["counts"],
    }
