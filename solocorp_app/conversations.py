"""Conversation store for the merged Home/Chat page (P2).

One JSON file per conversation under ``central_bus/conversations/`` plus a small
``index.json`` so the sidebar can load history without reading every thread.

Layout::

    {
      "id": "c-<12hex>",
      "participant": "axis-ceo",
      "title": "<first user text, first 40 chars>",
      "created_at": "...",
      "updated_at": "...",
      "turns": [
        {"role": "user", "text": "...", "ts": "...", "task_id": "task-..."},
        {"role": "assistant", "text": "...", "ts": "...", "task_id": "task-..."}
      ]
    }

The store is deliberately local and fail-soft on reads: a corrupt index falls
back to scanning the conversation files, and a corrupt conversation is skipped
instead of breaking the page.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from axis_mcp import paths

from .ceo_loop import redact_brief_for_api

CONVERSATION_ID_RE = re.compile(r"^c-[a-f0-9]{12}$")
TITLE_LIMIT = 40
VALID_ROLES = frozenset({"user", "assistant"})

#: Every conversation in the app is with the AXIS Core. Departments only
#: receive delegated work (task cards) — they are never the counterpart.
#: Pre-existing records without ``participant`` fall back to this value on
#: read (in memory only; the stored file/history is never rewritten).
DEFAULT_PARTICIPANT = "axis-ceo"
PARTICIPANT_LABELS = {DEFAULT_PARTICIPANT: "AXIS Core"}


def participant_of(record: dict[str, Any] | None) -> str:
    value = str((record or {}).get("participant") or "").strip()
    return value or DEFAULT_PARTICIPANT


def participant_label(record: dict[str, Any] | None) -> str:
    participant = participant_of(record)
    return PARTICIPANT_LABELS.get(participant, participant)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    )
    temp = Path(handle.name)
    try:
        with handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    except BaseException:
        try:
            temp.unlink()
        except OSError:
            pass
        raise


class ConversationStore:
    """Small file-backed conversation store (single local user)."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = (
            Path(root)
            if root is not None
            else paths.central_bus_dir() / "conversations"
        )
        self.index_path = self.root / "index.json"
        self.root.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- reads

    def _path(self, conversation_id: str) -> Path:
        if not CONVERSATION_ID_RE.fullmatch(conversation_id or ""):
            raise ValueError(f"invalid conversation id: {conversation_id!r}")
        return self.root / f"{conversation_id}.json"

    def get(self, conversation_id: str) -> dict[str, Any] | None:
        try:
            path = self._path(conversation_id)
        except ValueError:
            return None
        try:
            with path.open("r", encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(record, dict) or record.get("id") != conversation_id:
            return None
        turns = record.get("turns")
        if not isinstance(turns, list):
            record["turns"] = []
        # Legacy rooms (created before participant existed) read as AXIS Core
        # conversations without rewriting the stored file or its turns.
        if (
            not isinstance(record.get("participant"), str)
            or not record["participant"].strip()
        ):
            record["participant"] = DEFAULT_PARTICIPANT
        return record

    def _read_index(self) -> list[dict[str, Any]] | None:
        try:
            with self.index_path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(data, list):
            return None
        entries: list[dict[str, Any]] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            conversation_id = item.get("id")
            if not isinstance(conversation_id, str):
                continue
            if not CONVERSATION_ID_RE.fullmatch(conversation_id):
                continue
            entries.append(
                {
                    "id": conversation_id,
                    "participant": participant_of(item),
                    "title": str(item.get("title") or ""),
                    "updated_at": str(item.get("updated_at") or ""),
                }
            )
        return entries

    def list_index(self) -> list[dict[str, Any]]:
        entries = self._read_index()
        if entries is None:
            entries = self._rebuild_index()
        entries.sort(key=lambda item: item.get("updated_at") or "", reverse=True)
        return entries

    def _rebuild_index(self) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for path in sorted(self.root.glob("c-*.json")):
            if not CONVERSATION_ID_RE.fullmatch(path.stem):
                continue
            record = self.get(path.stem)
            if record is None:
                continue
            entries.append(
                {
                    "id": path.stem,
                    "participant": participant_of(record),
                    "title": str(record.get("title") or ""),
                    "updated_at": str(record.get("updated_at") or ""),
                }
            )
        try:
            _atomic_write(self.index_path, entries)
        except OSError:
            pass
        return entries

    # --------------------------------------------------------------- writes

    def create(self, first_text: str) -> dict[str, Any]:
        text = redact_brief_for_api(" ".join(str(first_text or "").split()))
        now = _now()
        record = {
            "id": f"c-{uuid4().hex[:12]}",
            "participant": DEFAULT_PARTICIPANT,
            "title": text[:TITLE_LIMIT] or "New chat",
            "created_at": now,
            "updated_at": now,
            "turns": [],
        }
        _atomic_write(self._path(record["id"]), record)
        self._update_index(record)
        return record

    def append_turn(
        self,
        conversation_id: str,
        role: str,
        text: str,
        task_id: str | None = None,
        task: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if role not in VALID_ROLES:
            raise ValueError(f"invalid role: {role!r}")
        record = self.get(conversation_id)
        if record is None:
            raise KeyError(conversation_id)
        now = _now()
        turn = {
            "role": role,
            "text": str(text or ""),
            "ts": now,
            "task_id": task_id,
        }
        if task is not None:
            turn["task"] = task
        record.setdefault("turns", []).append(turn)
        record["updated_at"] = now
        _atomic_write(self._path(conversation_id), record)
        self._update_index(record)
        return record

    def _update_index(self, record: dict[str, Any]) -> None:
        entries = self._read_index()
        if entries is None:
            entries = self._rebuild_index()
        conversation_id = record.get("id")
        entries = [entry for entry in entries if entry.get("id") != conversation_id]
        entries.append(
            {
                "id": conversation_id,
                "participant": participant_of(record),
                "title": str(record.get("title") or ""),
                "updated_at": str(record.get("updated_at") or ""),
            }
        )
        entries.sort(key=lambda item: item.get("updated_at") or "", reverse=True)
        _atomic_write(self.index_path, entries)


__all__ = [
    "ConversationStore",
    "CONVERSATION_ID_RE",
    "DEFAULT_PARTICIPANT",
    "PARTICIPANT_LABELS",
    "TITLE_LIMIT",
    "participant_label",
    "participant_of",
]
