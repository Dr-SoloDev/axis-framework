"""Dashboard routes the Thai extension adds (read-only, no Sellbird import).

They are served behind the dashboard's own sign-in by Sellbird's extension
registry. Keeping them free of ``sellbird`` imports makes them testable on
their own and impossible to use for sending.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .thai_rules import BLOCK_CLAIMS, WARN_CLAIMS, evaluate, hard_blocks

router = APIRouter(prefix="/api/axis-thai", tags=["axis-thai"])

MAX_CHECK_CHARS = 20_000


@router.get("/rules")
def rules() -> dict:
    """The rule catalog this extension enforces (no user data)."""

    return {
        "status": "ok",
        "version": "0.1.0",
        "license": "AGPL-3.0-only",
        "block_claims": list(BLOCK_CLAIMS),
        "warn_claims": list(WARN_CLAIMS),
        "checks": [
            "banned_claim",
            "risky_claim",
            "placeholder_left",
            "invisible_chars",
            "possible_secret",
            "subject_too_long",
            "email_too_long",
            "empty",
        ],
        "note": "read-only: these routes never send, approve or change Sellbird data",
    }


@router.post("/check")
def check(payload: dict) -> dict:
    """Check one subject/body pair with the same rules as the send rule."""

    subject = str(payload.get("subject") or "")
    body = str(payload.get("body") or "")
    if not subject.strip() and not body.strip():
        raise HTTPException(status_code=400, detail="subject or body is required")
    if len(subject) + len(body) > MAX_CHECK_CHARS:
        raise HTTPException(status_code=400, detail="text is too long to check")
    findings = evaluate(subject, body)
    blocked = hard_blocks(findings)
    return {
        "status": "ok",
        "ok": not blocked,
        "findings": [
            {"code": finding.code, "severity": finding.severity, "detail": finding.detail}
            for finding in findings
        ],
        "blocking": [finding.code for finding in blocked],
    }
