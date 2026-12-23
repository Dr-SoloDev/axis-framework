"""Evidence + artifact registration (D1 R4).

Evidence files are content-addressed: ``<storage>/evidence/<sha256>.json``.
The sha in the ledger is the sha256 of the exact file bytes written here, so
``gate_check`` can re-hash the file and detect tampering.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ..config import ID_RE
from ..paths import PathError, relative_to_root, resolve_inside

EVIDENCE_STATUSES = ("passed", "failed", "skipped", "error")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_evidence(ctx, payload: dict) -> tuple[str, Path]:
    body = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
    path = ctx.storage / "evidence" / f"{sha}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(body, encoding="utf-8")
    return sha, path


def record(ctx, task_id, status, suite_id="", note="", artifact_paths=None) -> dict:
    if not isinstance(task_id, str) or not ID_RE.fullmatch(task_id):
        return {"ok": False, "error": "invalid_task_id"}
    if status not in EVIDENCE_STATUSES:
        return {
            "ok": False,
            "error": "invalid_status",
            "valid": list(EVIDENCE_STATUSES),
        }
    if artifact_paths is None:
        artifact_paths = []
    if not isinstance(artifact_paths, list):
        return {"ok": False, "error": "invalid_artifact_paths"}

    artifacts: list[dict] = []
    for rel in artifact_paths:
        try:
            p = resolve_inside(ctx.config.root, rel)
        except PathError as exc:
            return {"ok": False, "error": "path_escape", "message": str(exc)}
        if not p.is_file():
            return {"ok": False, "error": "artifact_missing", "path": rel}
        artifacts.append(
            {"path": relative_to_root(ctx.config.root, p), "sha256": _sha256_file(p)}
        )

    payload = {
        "task_id": task_id,
        "suite_id": str(suite_id or ""),
        "status": status,
        "note": str(note or ""),
        "artifacts": artifacts,
    }
    sha, path = _write_evidence(ctx, payload)
    row = ctx.ledger.append(
        "evidence",
        task_id=task_id,
        suite_id=payload["suite_id"],
        status=status,
        evidence_sha=sha,
        note=payload["note"][:200],
    )
    return {
        "ok": True,
        "evidence_id": sha,
        "evidence_path": relative_to_root(ctx.config.root, path),
        "task_id": task_id,
        "status": status,
        "artifacts": artifacts,
        "seq": row["seq"],
    }


def register_artifact(ctx, path, project_id="") -> dict:
    try:
        p = resolve_inside(ctx.config.root, path)
    except PathError as exc:
        return {"ok": False, "error": "path_escape", "message": str(exc)}
    if not p.is_file():
        return {"ok": False, "error": "artifact_missing", "path": path}
    sha = _sha256_file(p)
    rel = relative_to_root(ctx.config.root, p)
    row = ctx.ledger.append(
        "artifact", path=rel, sha256=sha, project_id=str(project_id or "")
    )
    return {
        "ok": True,
        "artifact_id": sha,
        "path": rel,
        "sha256": sha,
        "bytes": p.stat().st_size,
        "seq": row["seq"],
    }
