#!/usr/bin/env python3
"""Evidence retention report — 90-day policy with 7-day / 1-day warnings (Q12).

Owner decision (2026-12-08, recorded in
``docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md`` §11 Q12):

- keep evidence under ``bus/evidence/`` for **90 days**
- warn **7 days** and **1 day** before expiry with count and size so the owner
  can choose to keep or delete — **never delete silently**

This tool is **report-only by default**. It scans files under the evidence root
and classifies them into ``expired``, ``warn_7d``, ``warn_1d`` and ``active``.
Real deletion requires both ``--delete`` and ``--confirm-delete`` (explicit
double opt-in), and has not been approved/run yet — see
``docs/runbooks/EVIDENCE-RETENTION.md``.

Age source order for each file:
1. a ``YYYY-MM-DD`` directory segment in the path (repo convention
   ``bus/evidence/<date>/...``)
2. a JSON/JSONL top-level timestamp (``timestamp``, ``created_at``, ``date``,
   ``ts``, ``time``, ``created``, ``updated_at``)
3. the file modification time (fallback, flagged as ``mtime`` in the report)

Usage:
    python3 scripts/evidence-retention.py
    python3 scripts/evidence-retention.py --format json
    python3 scripts/evidence-retention.py --as-of 2026-12-15 --format json
    python3 scripts/evidence-retention.py --root /tmp/evidence-test
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EVIDENCE_ROOT = REPO_ROOT / "bus" / "evidence"
DEFAULT_RETENTION_DAYS = 90
WARN_7D_DAYS = 7
WARN_1D_DAYS = 1
DATE_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIMESTAMP_KEYS = (
    "timestamp",
    "created_at",
    "date",
    "ts",
    "time",
    "created",
    "updated_at",
)
MAX_JSON_READ_BYTES = 1024 * 1024  # read at most 1 MiB of metadata
BUCKETS = ("expired", "warn_7d", "warn_1d", "active")


def parse_as_of(value: str | None) -> datetime:
    """Parse ``--as-of`` (date or ISO-8601); default = now UTC."""
    if not value:
        return datetime.now(timezone.utc)
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"invalid --as-of value: {value!r}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def parse_timestamp_value(value: Any) -> datetime | None:
    """Parse a timestamp value from JSON metadata (ISO-8601 string / epoch)."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _date_dir_timestamp(path: Path, root: Path) -> datetime | None:
    """Return midnight UTC for the first ``YYYY-MM-DD`` directory segment."""
    try:
        rel_parts = path.relative_to(root).parts[:-1]
    except ValueError:
        rel_parts = ()
    for part in rel_parts:
        if DATE_DIR_RE.match(part):
            try:
                d = date.fromisoformat(part)
            except ValueError:
                continue
            return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    return None


def _json_metadata_timestamp(path: Path) -> datetime | None:
    """Read a top-level timestamp from a JSON object or first JSONL line."""
    suffix = path.suffix.lower()
    if suffix not in (".json", ".jsonl", ".ndjson"):
        return None
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_JSON_READ_BYTES)
    except OSError:
        return None
    try:
        text = raw.decode("utf-8", errors="replace")
    except Exception:  # pragma: no cover - decode with errors never raises
        return None
    obj: Any
    if suffix in (".jsonl", ".ndjson"):
        first_line = next((ln for ln in text.splitlines() if ln.strip()), "")
        if not first_line:
            return None
        try:
            obj = json.loads(first_line)
        except json.JSONDecodeError:
            return None
    else:
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            return None
    if not isinstance(obj, dict):
        return None
    for key in TIMESTAMP_KEYS:
        if key in obj:
            parsed = parse_timestamp_value(obj[key])
            if parsed is not None:
                return parsed
    return None


def file_timestamp(path: Path, root: Path) -> tuple[datetime, str]:
    """Resolve the age timestamp of ``path`` and its source label."""
    dated = _date_dir_timestamp(path, root)
    if dated is not None:
        return dated, "path-date"
    metadata = _json_metadata_timestamp(path)
    if metadata is not None:
        return metadata, "json-timestamp"
    try:
        mtime = path.stat().st_mtime
    except OSError:
        mtime = datetime.now(timezone.utc).timestamp()
    return datetime.fromtimestamp(mtime, tz=timezone.utc), "mtime"


def classify(days_left: float) -> str:
    """Classify a file by days until expiry."""
    if days_left <= 0:
        return "expired"
    if days_left <= WARN_1D_DAYS:
        return "warn_1d"
    if days_left <= WARN_7D_DAYS:
        return "warn_7d"
    return "active"


def iter_files(root: Path) -> Iterator[Path]:
    """Yield regular files under ``root`` without following symlinks."""
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if path.is_symlink() or not path.is_file():
                continue
            yield path


def scan(root: Path, retention_days: int, as_of: datetime) -> dict[str, Any]:
    """Build the evidence retention report (read-only)."""
    items: list[dict[str, Any]] = []
    for path in iter_files(root):
        try:
            size = path.stat().st_size
        except OSError:
            continue
        ts, source = file_timestamp(path, root)
        expires_at = ts + timedelta(days=retention_days)
        seconds_left = (expires_at - as_of).total_seconds()
        days_left = seconds_left / 86400.0
        age_days = (as_of - ts).total_seconds() / 86400.0
        bucket = classify(days_left)
        try:
            rel_path = str(path.relative_to(root))
        except ValueError:  # pragma: no cover - iter_files stays under root
            rel_path = str(path)
        items.append(
            {
                "path": rel_path,
                "size_bytes": size,
                "bucket": bucket,
                "age_days": round(age_days, 2),
                "expires_at": expires_at.isoformat(),
                "days_left": round(days_left, 2),
                "timestamp_source": source,
            }
        )

    summary: dict[str, dict[str, int]] = {
        "total": {"count": len(items), "bytes": sum(i["size_bytes"] for i in items)}
    }
    for bucket in BUCKETS:
        bucket_items = [i for i in items if i["bucket"] == bucket]
        summary[bucket] = {
            "count": len(bucket_items),
            "bytes": sum(i["size_bytes"] for i in bucket_items),
        }

    return {
        "schema": "evidence-retention-report/1",
        "root": str(root),
        "retention_days": retention_days,
        "as_of": as_of.isoformat(),
        "mode": "report-only",
        "policy": {
            "source": "docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md §11 Q12 (Owner 2026-12-08)",
            "warn_days": [WARN_7D_DAYS, WARN_1D_DAYS],
            "delete_default": "report-only (never deletes without --delete + --confirm-delete)",
        },
        "summary": summary,
        "files": items,
    }


def delete_expired(root: Path, paths: list[str]) -> tuple[list[str], list[str]]:
    """Delete given relative paths under ``root`` (explicit opt-in only)."""
    deleted: list[str] = []
    failed: list[str] = []
    root_resolved = root.resolve()
    for rel in paths:
        path = root / rel
        try:
            if path.is_symlink() or not path.is_file():
                failed.append(rel)
                continue
            resolved = path.resolve()
            resolved.relative_to(root_resolved)  # refuse anything outside root
            path.unlink()
            deleted.append(rel)
        except (OSError, ValueError):
            failed.append(rel)
    return deleted, failed


def render_text(report: dict[str, Any], deleted: list[str] | None = None) -> str:
    """Human-readable summary (count + size per bucket)."""
    summary = report["summary"]
    lines = [
        f"Evidence retention report — root: {report['root']}",
        f"retention: {report['retention_days']} days · as-of: {report['as_of']}",
        f"mode: {'delete' if deleted is not None else 'report-only (no files changed)'}",
        f"total: {summary['total']['count']} files / {summary['total']['bytes']} bytes",
    ]
    for bucket in BUCKETS:
        info = summary[bucket]
        lines.append(f"  {bucket}: {info['count']} files / {info['bytes']} bytes")
        if bucket == "active":
            continue
        for item in report["files"]:
            if item["bucket"] != bucket:
                continue
            lines.append(
                f"    - {item['path']} ({item['size_bytes']} B, "
                f"age {item['age_days']}d, expires {item['expires_at']}, "
                f"source={item['timestamp_source']})"
            )
    if deleted is not None:
        lines.append(f"deleted: {len(deleted)} files")
        for rel in deleted:
            lines.append(f"  - {rel}")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Report evidence retention status (90-day policy, Q12). "
            "Report-only by default — never deletes silently."
        )
    )
    parser.add_argument(
        "--root",
        default=str(DEFAULT_EVIDENCE_ROOT),
        help=f"evidence root directory (default: {DEFAULT_EVIDENCE_ROOT})",
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=DEFAULT_RETENTION_DAYS,
        help=f"retention window in days (default: {DEFAULT_RETENTION_DAYS})",
    )
    parser.add_argument(
        "--as-of",
        default=None,
        help="reference date/time (ISO-8601 or YYYY-MM-DD; default: now UTC)",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="delete expired files (requires --confirm-delete too)",
    )
    parser.add_argument(
        "--confirm-delete",
        action="store_true",
        help="second explicit confirmation for --delete",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.retention_days <= 0:
        print("❌ --retention-days ต้องเป็นจำนวนเต็มบวก", file=sys.stderr)
        return 2
    root = Path(args.root)
    if not root.is_dir():
        print(f"❌ ไม่พบ evidence root: {root}", file=sys.stderr)
        return 2
    try:
        as_of = parse_as_of(args.as_of)
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2

    if args.delete and not args.confirm_delete:
        print(
            "❌ --delete ต้องใช้คู่กับ --confirm-delete เสมอ "
            "(Q12: ห้ามลบเงียบ ๆ — ต้องมีการตัดสินใจชัดเจนก่อนลบ)",
            file=sys.stderr,
        )
        return 2

    report = scan(root, args.retention_days, as_of)
    deleted: list[str] | None = None
    if args.delete and args.confirm_delete:
        expired_paths = [
            item["path"] for item in report["files"] if item["bucket"] == "expired"
        ]
        deleted, failed = delete_expired(root, expired_paths)
        report["mode"] = "delete"
        report["deleted"] = {"count": len(deleted), "paths": deleted}
        report["delete_failed"] = failed
        if failed:
            print(
                f"⚠️ ลบไม่สำเร็จ {len(failed)} ไฟล์: {failed}",
                file=sys.stderr,
            )
            return 1

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_text(report, deleted))
    return 0


if __name__ == "__main__":
    sys.exit(main())
