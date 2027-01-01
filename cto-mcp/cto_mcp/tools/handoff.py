"""Handoff contract tools — validate, confirm, timeline (D1 R1–R3, R7)."""

from __future__ import annotations

from datetime import datetime

from ..config import ID_RE

PRIORITIES = ("P0", "P1", "P2", "P3")
CONFIRM_STATUSES = ("acknowledged", "need_clarify", "rejected")
REQUIRED = (
    "id",
    "from",
    "to",
    "title",
    "acceptance_criteria",
    "deadline",
    "priority",
    "context",
)


def _valid_deadline(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def check_handoff(handoff: object) -> tuple[bool, list[str], dict | None]:
    """Validate the R1 handoff contract. Returns (ok, violations, normalized)."""

    if not isinstance(handoff, dict):
        return False, ["handoff must be an object"], None
    violations: list[str] = []
    for field in REQUIRED:
        if field not in handoff:
            violations.append(f"missing field: {field}")

    normalized: dict = {}
    if "id" in handoff:
        if isinstance(handoff["id"], str) and ID_RE.fullmatch(handoff["id"]):
            normalized["id"] = handoff["id"]
        else:
            violations.append("id must be 1-64 chars of [A-Za-z0-9_.-]")
    for field in ("from", "to", "title", "context"):
        if field in handoff:
            v = handoff[field]
            if isinstance(v, str) and v.strip():
                normalized[field] = v.strip()
            else:
                violations.append(f"{field} must be a non-empty string")
    if "acceptance_criteria" in handoff:
        ac = handoff["acceptance_criteria"]
        if (
            isinstance(ac, list)
            and len(ac) >= 1
            and all(isinstance(x, str) and x.strip() for x in ac)
        ):
            normalized["acceptance_criteria"] = [x.strip() for x in ac]
        else:
            violations.append(
                "acceptance_criteria must be a non-empty list of non-empty strings"
            )
    if "deadline" in handoff:
        if _valid_deadline(handoff["deadline"]):
            normalized["deadline"] = handoff["deadline"].strip()
        else:
            violations.append("deadline must be an ISO 8601 date/datetime")
    if "priority" in handoff:
        if handoff["priority"] in PRIORITIES:
            normalized["priority"] = handoff["priority"]
        else:
            violations.append("priority must be one of P0, P1, P2, P3")
    return (not violations), violations, (normalized if not violations else None)


def validate(ctx, handoff) -> dict:
    ok, violations, normalized = check_handoff(handoff)
    if not ok:
        return {"ok": False, "violations": violations}
    ctx.ledger.append(
        "handoff_validated",
        handoff_id=normalized["id"],
        priority=normalized["priority"],
        deadline=normalized["deadline"],
    )
    return {"ok": True, "normalized": normalized}


def confirm(ctx, handoff_id, status, by, note="") -> dict:
    if not isinstance(handoff_id, str) or not ID_RE.fullmatch(handoff_id):
        return {"ok": False, "error": "invalid_handoff_id"}
    if status not in CONFIRM_STATUSES:
        return {"ok": False, "error": "invalid_status", "valid": list(CONFIRM_STATUSES)}
    if not isinstance(by, str) or not by.strip():
        return {"ok": False, "error": "invalid_actor"}
    rows = ctx.ledger.rows()
    if not any(
        r.get("kind") == "handoff_validated" and r.get("handoff_id") == handoff_id
        for r in rows
    ):
        return {"ok": False, "error": "handoff_not_validated", "handoff_id": handoff_id}
    row = ctx.ledger.append(
        "handoff_confirm",
        handoff_id=handoff_id,
        status=status,
        by=by.strip(),
        note=str(note)[:200],
    )
    return {
        "ok": True,
        "handoff_id": handoff_id,
        "status": status,
        "seq": row["seq"],
        "sha": row["sha"],
    }


def get(ctx, task_id) -> dict:
    if not isinstance(task_id, str) or not ID_RE.fullmatch(task_id):
        return {"ok": False, "error": "invalid_task_id"}
    keys = (
        "seq",
        "ts",
        "kind",
        "status",
        "handoff_id",
        "task_id",
        "verdict",
        "evidence_sha",
        "by",
        "note",
    )
    events = [
        {k: v for k, v in r.items() if k in keys}
        for r in ctx.ledger.rows()
        if task_id in (r.get("handoff_id"), r.get("task_id"))
    ]
    return {"ok": True, "found": bool(events), "events": events}
