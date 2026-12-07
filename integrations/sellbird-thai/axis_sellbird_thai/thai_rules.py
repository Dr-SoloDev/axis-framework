"""Deterministic Thai compliance checks for outgoing outreach email.

Pure module: no Sellbird import, so it is testable on its own and reusable by
the CLI and the send rule. It only *reports*; it never rewrites an email.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

#: Claims that must never leave in a Thai outreach email (health, guarantees).
BLOCK_CLAIMS = (
    "รักษาโรค",
    "หายขาด",
    "การันตีผล",
    "การันตีหาย",
    "ผลลัพธ์ 100%",
    "ไม่มีผลข้างเคียง",
    "ปลอดภัย 100%",
    "กำไรแน่นอน",
    "รวยแน่นอน",
)
#: Absolute claims worth a warning (Thai ad rules may require evidence).
WARN_CLAIMS = ("ดีที่สุด", "อันดับ 1", "ถูกที่สุด", "เร็วที่สุด", "100%")

INVISIBLE_RE = re.compile("[\u00ad\u200b-\u200d\u2060\ufeff]")
PLACEHOLDER_RE = re.compile(r"\[[^\]\n]{2,90}\]|\{\{?\s*[\w.]+\s*\}?\}")
SECRET_RES = (
    re.compile(r"sk-[A-Za-z0-9_\-.]{8,}"),
    re.compile(r"bearer\s+[A-Za-z0-9_\-.]{8,}", re.IGNORECASE),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.IGNORECASE),
)
MAX_SUBJECT_CHARS = 90
MAX_BODY_CHARS = 20_000


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str  # "block" | "warn"
    detail: str


def evaluate(subject: str, body: str) -> list[Finding]:
    """Every finding for one outgoing email (subject + body)."""

    subject = unicodedata.normalize("NFKC", str(subject or ""))
    body = unicodedata.normalize("NFKC", str(body or ""))
    text = f"{subject}\n{body}"
    findings: list[Finding] = []

    if INVISIBLE_RE.search(text):
        findings.append(
            Finding("invisible_chars", "block", "invisible characters in the email")
        )
    cleaned = INVISIBLE_RE.sub("", text)
    lowered = cleaned.lower()

    for claim in BLOCK_CLAIMS:
        if claim.lower() in lowered:
            findings.append(
                Finding(
                    "banned_claim", "block", f"claim needs legal evidence: '{claim}'"
                )
            )
    for claim in WARN_CLAIMS:
        if claim.lower() in lowered:
            findings.append(
                Finding("risky_claim", "warn", f"absolute claim: '{claim}'")
            )

    for leftover in PLACEHOLDER_RE.findall(cleaned)[:3]:
        findings.append(
            Finding("placeholder_left", "block", f"unfilled placeholder: '{leftover}'")
        )

    for pattern in SECRET_RES:
        if pattern.search(cleaned):
            findings.append(
                Finding("possible_secret", "block", "looks like a secret/API key")
            )
            break

    if len(subject) > MAX_SUBJECT_CHARS:
        findings.append(
            Finding(
                "subject_too_long", "block", f"{len(subject)} > {MAX_SUBJECT_CHARS}"
            )
        )
    if len(cleaned) > MAX_BODY_CHARS:
        findings.append(
            Finding("email_too_long", "block", f"{len(cleaned)} > {MAX_BODY_CHARS}")
        )
    if not cleaned.strip():
        findings.append(Finding("empty", "block", "email is empty"))
    return findings


def hard_blocks(findings: list[Finding]) -> list[Finding]:
    """The findings a send rule must stop for."""

    return [finding for finding in findings if finding.severity == "block"]
