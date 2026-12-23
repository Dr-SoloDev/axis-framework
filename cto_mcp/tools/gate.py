"""Gate check (D1 R5/R6) — config-driven, fail-closed, no override."""

from __future__ import annotations

import hashlib

from ..config import ID_RE


def check(ctx, task_id) -> dict:
    if not isinstance(task_id, str) or not ID_RE.fullmatch(task_id):
        return {"ok": False, "error": "invalid_task_id"}

    rows = ctx.ledger.rows()
    evidence_rows = [
        r for r in rows if r.get("kind") == "evidence" and r.get("task_id") == task_id
    ]
    rules = (ctx.config.gates or {}).get("default") or {}
    if not isinstance(rules, dict):
        rules = {}

    checks: list[dict] = []

    if rules.get("require_evidence", True):
        min_n = int(rules.get("min_evidence", 1))
        checks.append(
            {
                "check": "evidence_count",
                "ok": len(evidence_rows) >= min_n,
                "detail": f"{len(evidence_rows)} evidence row(s); require >= {min_n}",
            }
        )

    if rules.get("forbid_failed", True):
        blocking = set(ctx.config.veto.get("blocking_statuses") or ["failed"])
        hit = sorted(
            {str(e.get("status")) for e in evidence_rows if e.get("status") in blocking}
        )
        checks.append(
            {
                "check": "no_blocking_evidence",
                "ok": not hit,
                "detail": ("blocking statuses: " + ",".join(hit)) if hit else "none",
            }
        )

    if rules.get("require_hash_match", True):
        mismatched: list[str] = []
        for e in evidence_rows:
            sha = str(e.get("evidence_sha") or "")
            path = ctx.storage / "evidence" / f"{sha}.json"
            if not path.is_file():
                mismatched.append(sha)
                continue
            if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                mismatched.append(sha)
        checks.append(
            {
                "check": "evidence_hash_match",
                "ok": not mismatched,
                "detail": ("mismatched/missing: " + ",".join(mismatched))
                if mismatched
                else "all match",
            }
        )

    verdict = "PASS" if (checks and all(c["ok"] for c in checks)) else "BLOCKED"
    row = ctx.ledger.append("gate_verdict", task_id=task_id, verdict=verdict)
    return {
        "ok": True,
        "task_id": task_id,
        "verdict": verdict,
        "checks": checks,
        "seq": row["seq"],
    }
