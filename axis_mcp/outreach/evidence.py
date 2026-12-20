"""Local evidence bundles for Phase 2 send and suppression actions.

Bundles contain ids/hashes only (never full email, subject, body or secrets):
``MANIFEST.json``, ``result.json``, ``SHA256SUMS`` and executable ``verify.sh``
(`sha256sum -c SHA256SUMS`).  Stored under ``bus/evidence/outreach/<date>/<id>/``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from .. import paths
from . import store


def evidence_root() -> Path:
    return paths.bus_dir() / "evidence" / "outreach"


def _unique_dir(root: Path, bundle_id: str) -> Path:
    safe = re.sub(r"[^a-zA-Z0-9._-]", "_", bundle_id) or "bundle"
    candidate = root / safe
    if not candidate.exists():
        return candidate
    n = 2
    while (root / f"{safe}-{n}").exists():
        n += 1
    return root / f"{safe}-{n}"


def write_bundle(
    bundle_id: str,
    manifest: dict[str, Any],
    result: dict[str, Any],
    *,
    now_dt: Any = None,
) -> Path:
    date_part = store.iso_ts(now_dt or store.now())[:10]
    root = evidence_root() / date_part
    target = _unique_dir(root, bundle_id)
    target.mkdir(parents=True, exist_ok=False)
    files = {
        "MANIFEST.json": json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        "result.json": json.dumps(result, ensure_ascii=False, indent=2) + "\n",
    }
    for name, text in files.items():
        (target / name).write_text(text, encoding="utf-8")
    sum_lines = [
        f"{hashlib.sha256(files[name].encode('utf-8')).hexdigest()}  {name}"
        for name in sorted(files)
    ]
    (target / "SHA256SUMS").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")
    verify = '#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\nsha256sum -c SHA256SUMS\n'
    vpath = target / "verify.sh"
    vpath.write_text(verify, encoding="utf-8")
    vpath.chmod(0o755)
    return target


def verify_bundle(directory: str | Path) -> tuple[bool, list[str], list[str]]:
    root = Path(directory)
    sums = root / "SHA256SUMS"
    if not root.is_dir() or not sums.is_file():
        return False, ["SHA256SUMS"], []
    verified: list[str] = []
    mismatches: list[str] = []
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or not re.match(r"^[0-9a-f]{64}$", parts[0]):
            mismatches.append(line)
            continue
        expected, name = parts[0], parts[1].strip()
        if not name or "/" in name or "\\" in name or ".." in name:
            mismatches.append(name)
            continue
        target = root / name
        if not target.is_file():
            mismatches.append(name)
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != expected:
            mismatches.append(name)
        else:
            verified.append(name)
    return not mismatches, verified, mismatches


def write_send_evidence(row: dict[str, Any], *, now_dt: Any = None) -> Path:
    """Per-send evidence bundle (ids/hashes only; no email/subject/body)."""

    def _hash_optional(value: Any) -> str | None:
        return (
            store.sha256_text(str(value)) if isinstance(value, str) and value else None
        )

    manifest = {
        "what": "AXIS Outreach send attempt",
        "created_at": store.iso_ts(now_dt or store.now()),
        "send_id": row.get("send_id"),
        "approval_id": row.get("approval_id"),
        "draft_id": row.get("draft_id"),
        "campaign_id": row.get("campaign_id"),
        "draft_sha256": row.get("draft_sha256"),
        "idempotency_key": row.get("idempotency_key"),
        "event": row.get("event"),
        "state": row.get("state"),
        "gate_version": row.get("gate_version"),
        "operator": row.get("operator"),
        "recipient_hash": row.get("recipient_hash"),
        "domain_sha256": row.get("domain_sha256"),
        "self_test": bool(row.get("self_test")),
        "provider_message_id_sha256": _hash_optional(row.get("provider_message_id")),
        "rfc_message_id_sha256": _hash_optional(row.get("rfc_message_id")),
        "error_code": row.get("error_code"),
        "retryable": row.get("retryable"),
        "hashes_only": True,
        "sends": True,
    }
    result = {
        key: manifest[key]
        for key in (
            "send_id",
            "approval_id",
            "draft_id",
            "draft_sha256",
            "idempotency_key",
            "event",
            "state",
            "gate_version",
            "operator",
            "recipient_hash",
            "domain_sha256",
            "self_test",
            "provider_message_id_sha256",
            "rfc_message_id_sha256",
            "error_code",
            "retryable",
        )
    }
    return write_bundle(
        f"send-{row.get('send_id')}",
        manifest,
        result,
        now_dt=now_dt,
    )


def write_suppression_evidence(
    entry: dict[str, Any],
    *,
    suppression_id: str | None = None,
    now_dt: Any = None,
) -> Path:
    """Per-suppression evidence bundle (value hashed; never plaintext email)."""

    value_hash = store.sha256_text(str(entry.get("value", "")).strip().lower())
    sid = suppression_id or f"supp-{entry.get('kind', 'entry')}-{value_hash[:12]}"
    manifest = {
        "what": "AXIS Outreach suppression append",
        "created_at": store.iso_ts(now_dt or store.now()),
        "suppression_id": sid,
        "kind": entry.get("kind"),
        "value_sha256": value_hash,
        "reason": entry.get("reason", ""),
        "source": entry.get("source"),
        "source_ref": entry.get("source_ref"),
        "added_at": entry.get("added_at"),
        "added_by": entry.get("added_by"),
        "hashes_only": True,
        "sends": False,
    }
    result = {
        "suppression_id": sid,
        "kind": entry.get("kind"),
        "value_sha256": value_hash,
        "reason": entry.get("reason", ""),
        "source": entry.get("source"),
        "source_ref": entry.get("source_ref"),
        "added_at": entry.get("added_at"),
        "added_by": entry.get("added_by"),
    }
    return write_bundle(sid, manifest, result, now_dt=now_dt)
