"""Append-only, hash-chained ledger (JSONL).

row = {seq, ts, prev, kind, ...fields, sha}

- ``sha`` = sha256 over the canonical JSON of the row without ``sha``
- ``prev`` = the previous row's ``sha`` ("" for seq 0)

Any edit, deletion, reorder, or malformed line is detected by ``verify()``.
Single-writer by design (one MCP server process). No row is ever rewritten.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _canonical(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def row_sha(row: dict) -> str:
    body = {k: v for k, v in row.items() if k != "sha"}
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class Ledger:
    def __init__(self, storage_dir: Path) -> None:
        self.dir = Path(storage_dir)
        self.path = self.dir / "ledger.jsonl"

    def _tail(self) -> tuple[int, str]:
        if not self.path.exists():
            return -1, ""
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            return -1, ""
        for line in reversed(lines):
            if line.strip():
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    return -1, ""
                if isinstance(row, dict):
                    try:
                        return int(row.get("seq", -1)), str(row.get("sha", ""))
                    except (TypeError, ValueError):
                        return -1, ""
                return -1, ""
        return -1, ""

    def append(self, kind: str, **fields: Any) -> dict:
        """Append one row and return it (with ``sha``)."""

        last_seq, prev = self._tail()
        row: dict[str, Any] = {
            "seq": last_seq + 1,
            "ts": _now(),
            "prev": prev,
            "kind": str(kind),
            **fields,
        }
        row["sha"] = row_sha(row)
        self.dir.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(_canonical(row) + "\n")
        return row

    def rows(self) -> list[dict]:
        """Return parsed rows; malformed lines appear as {"__malformed__": index}."""

        if not self.path.exists():
            return []
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            return [{"__malformed__": 0}]
        out: list[dict] = []
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                out.append({"__malformed__": i})
                continue
            out.append(row if isinstance(row, dict) else {"__malformed__": i})
        return out

    def verify(self) -> dict:
        """Recompute the whole chain. Returns {ok, rows, first_bad, error}."""

        rows = self.rows()
        prev = ""
        for i, row in enumerate(rows):
            if "__malformed__" in row:
                return {
                    "ok": False,
                    "rows": len(rows),
                    "first_bad": i,
                    "error": "malformed_json",
                }
            if row.get("seq") != i:
                return {
                    "ok": False,
                    "rows": len(rows),
                    "first_bad": i,
                    "error": "seq_mismatch",
                }
            if row.get("prev") != prev:
                return {
                    "ok": False,
                    "rows": len(rows),
                    "first_bad": i,
                    "error": "prev_mismatch",
                }
            if row.get("sha") != row_sha(row):
                return {
                    "ok": False,
                    "rows": len(rows),
                    "first_bad": i,
                    "error": "hash_mismatch",
                }
            prev = str(row.get("sha"))
        return {"ok": True, "rows": len(rows), "first_bad": None, "error": None}
