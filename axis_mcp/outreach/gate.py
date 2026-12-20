"""AXIS Outreach — deterministic pre-send gate (stdlib only, no network, no LLM).

The gate is pure rule logic over local files.  It is fail-closed: a missing or
unreadable required source file blocks the draft, an invalid row in a required
file blocks the draft, and a check that raises is recorded as ``check_error``
and blocks.  Warnings never flip the verdict.

Every check result carries ``gate_version``.  Changing a blocking rule without
bumping ``GATE_VERSION`` (and its bump-guard test) is forbidden.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Callable

from . import store
from .store import OutreachError

GATE_VERSION = "1.1.0"

MAX_SUBJECT_CHARS = 80
MAX_BODY_CHARS = 1200
MAX_BODY_WORDS = 220
MAX_LINKS = 1

# Small documented module list (clean-room, MIT).  Thai claim blocks are seeded
# from this repository's documented content rule set (content_quality.BLOCK_CLAIMS)
# and the CMO pre-release claim rule; the English brand-voice phrases also come
# from marketing/brand.json at runtime.
MODULE_BANNED_PHRASES: tuple[str, ...] = (
    # Thai absolute health / outcome claims (same documented set as content_quality)
    "รักษาโรค",
    "หายขาด",
    "การันตีผล",
    "การันตีหาย",
    "ผลลัพธ์ 100%",
    "ไม่มีผลข้างเคียง",
    "ปลอดภัย 100%",
    "กำไรแน่นอน",
    "รวยแน่นอน",
    "ฟรีดอกเบี้ยตลอดชีพ",
    # Pre-release / honesty claims that must never appear
    "e1 passed",
    "validated by outside testers",
    "app ready",
    "production ready",
    "tested across vendors",
    "multi-vendor",
    "fully autonomous",
)

# Versioned opt-out phrases (subject to GATE_VERSION bump on change).
OPT_OUT_PHRASES: tuple[str, ...] = (
    "unsubscribe",
    "opt out",
    "opt-out",
    "stop receiving",
    "reply stop",
    "ยกเลิกการรับ",
    "ไม่ต้องการรับ",
    "ตอบกลับเพื่อยกเลิก",
    "ขอ unsubscribe",
)

# Versioned honesty suffix markers (pre-release / E1 not passed).
HONESTY_MARKERS: tuple[str, ...] = (
    "pre-release",
    "e1 not passed",
    "e1 outside test not passed",
    "e1 (outside-human test) not passed",
    "e1 ยังไม่ผ่าน",
)

MERGE_TAG_PATTERNS = (
    ("double_brace", re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*\}\}")),
    ("brace", re.compile(r"(?<!\{)\{\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*\}(?!\})")),
    ("percent", re.compile(r"%\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*%")),
    ("double_bracket", re.compile(r"\[\[\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*\]\]")),
)

HTTP_LINK_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)
SCHEME_LINK_RE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z][A-Za-z0-9+.-]*)://[^\s<>\"')]+")
NUMBER_CLAIM_RE = re.compile(r"\b\d+(?:[.,]\d+)?%?\b")
SUPERLATIVE_CLAIMS = (
    "best",
    "fastest",
    "cheapest",
    "guaranteed",
    "number one",
    "#1",
    "10x",
    "100%",
    "ดีที่สุด",
    "อันดับ 1",
    "ถูกที่สุด",
    "เร็วที่สุด",
)


def _add(
    checks: list[dict[str, Any]],
    reasons: list[str],
    warnings: list[str],
    name: str,
    severity: str,
    passed: bool,
    reason_code: str | None = None,
    detail: Any = None,
    **extra: Any,
) -> None:
    record: dict[str, Any] = {
        "name": name,
        "severity": severity,
        "passed": bool(passed),
        "reason_code": None if passed else reason_code,
        "detail": detail,
        "gate_version": GATE_VERSION,
    }
    record.update(extra)
    checks.append(record)
    if not passed and reason_code:
        if severity == "block":
            if reason_code not in reasons:
                reasons.append(reason_code)
        else:
            if reason_code not in warnings:
                warnings.append(reason_code)


def _run(
    checks: list[dict[str, Any]],
    reasons: list[str],
    warnings: list[str],
    name: str,
    severity: str,
    fn: Callable[[], tuple[bool, str | None, Any]],
) -> None:
    try:
        passed, reason_code, detail = fn()
        _add(checks, reasons, warnings, name, severity, passed, reason_code, detail)
    except Exception as exc:  # fail-closed: an erroring check blocks
        _add(
            checks,
            reasons,
            warnings,
            name,
            "block",
            False,
            "check_error",
            f"{type(exc).__name__}: {exc}",
        )


def _load_brand_avoid() -> list[str]:
    path = store.workspace_dir() / "marketing" / "brand.json"
    document = store.read_json_object(path)
    voice = document.get("voice")
    if not isinstance(voice, dict):
        raise OutreachError("invalid_data", "brand.json: voice must be an object")
    avoid = voice.get("avoid", [])
    if not isinstance(avoid, list) or any(not isinstance(item, str) for item in avoid):
        raise OutreachError(
            "invalid_data", "brand.json: voice.avoid must be a list of strings"
        )
    return avoid


def _call_signature(
    contact: dict[str, Any] | None, company: dict[str, Any] | None
) -> str:
    text = ""
    if contact:
        text += (
            f"{contact.get('name', '')} {contact.get('role', '')} "
            f"{contact.get('email', '')}"
        )
        if company:
            text += f" at {company.get('name', '')}"
    return text


def _merge_tokens(subject: str, body: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    # Match on NFKC-normalised text with invisible/zero-width chars stripped so
    # zero-width splits and fullwidth braces cannot bypass the allowlist.
    text = store.normalize_check(subject) + "\n" + store.normalize_check(body)
    for syntax, pattern in MERGE_TAG_PATTERNS:
        for match in pattern.finditer(text):
            token = (syntax, match.group(1))
            if token not in found:
                found.append(token)
    return found


def _allowed_fields(
    contact: dict[str, Any] | None, company: dict[str, Any] | None
) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    contact = contact or {}
    company = company or {}
    for key in ("id", "company_id", "email", "email_status", "name", "role"):
        if key in contact:
            fields[key] = contact.get(key)
    for key in ("name", "domain", "website", "country"):
        fields[f"company_{key}"] = company.get(key)
    fields["first_name"] = contact.get("name")
    fields["company_name"] = company.get("name")
    fields["company_domain"] = company.get("domain")
    fields["website"] = company.get("website")
    return fields


def _resolve_token_field(
    field: str, contact: dict[str, Any] | None, company: dict[str, Any] | None
) -> tuple[bool, Any]:
    contact = contact or {}
    company = company or {}
    if field.startswith("company."):
        key = field[len("company.") :]
        return key in company, company.get(key)
    if field.startswith("contact."):
        key = field[len("contact.") :]
        return key in contact, contact.get(key)
    fields = _allowed_fields(contact, company)
    return field in fields, fields.get(field)


def _banned_matches(
    subject: str, body: str, brand_avoid: list[str]
) -> list[dict[str, str]]:
    text = store.normalize_check(subject + "\n" + body).casefold()
    candidate_phrases: list[tuple[str, str]] = [
        ("module:rules", phrase) for phrase in MODULE_BANNED_PHRASES
    ]
    for index, entry in enumerate(brand_avoid):
        for part in re.split(r"\s*/\s*|\n", entry):
            part = part.strip()
            if part:
                candidate_phrases.append((f"brand.voice.avoid[{index}]", part))
    matches: list[dict[str, str]] = []
    seen: set[str] = set()
    for source, phrase in candidate_phrases:
        normalized = store.normalize_check(phrase).casefold()
        if not normalized or normalized in seen:
            continue
        if normalized in text:
            seen.add(normalized)
            matches.append({"source": source, "phrase": phrase})
    return matches


def _link_report(subject: str, body: str) -> dict[str, Any]:
    text = store.normalize_check(subject + "\n" + body)
    http_links = HTTP_LINK_RE.findall(text)
    non_http_schemes: list[str] = []
    for match in SCHEME_LINK_RE.finditer(text):
        scheme = match.group(1).lower()
        if scheme not in ("http", "https"):
            if scheme not in non_http_schemes:
                non_http_schemes.append(scheme)
    return {"http_count": len(http_links), "non_http_schemes": non_http_schemes}


def _claim_tokens(body: str) -> list[str]:
    normalized = store.normalize_check(body).casefold()
    tokens: list[str] = []
    for token in NUMBER_CLAIM_RE.findall(normalized):
        if token not in tokens:
            tokens.append(token)
    for phrase in SUPERLATIVE_CLAIMS:
        if phrase.casefold() in normalized and phrase not in tokens:
            tokens.append(phrase)
    return tokens


def _optional_brief_text(brief_ref: str | None) -> str | None:
    if not brief_ref:
        return None
    path = store.resolve_workspace_file(brief_ref)
    if path is None:
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def gate(draft_id: str, *, now=None) -> dict[str, Any]:
    """Evaluate one draft.  Same inputs -> identical verdict/checks."""

    evaluated_at = store.iso_ts(now or store.now())
    checks: list[dict[str, Any]] = []
    reasons: list[str] = []
    warnings: list[str] = []

    def result(verdict: str, draft_hash: str | None) -> dict[str, Any]:
        return {
            "verdict": verdict,
            "checks": checks,
            "reasons": reasons,
            "warnings": warnings,
            "send": False,
            "gate_version": GATE_VERSION,
            "draft_id": draft_id,
            "draft_sha256": draft_hash,
            "evaluated_at": evaluated_at,
        }

    # --- 1. data integrity (fail-closed) --------------------------------
    data_problems: list[dict[str, str]] = []
    companies: dict[str, dict[str, Any]] | None = None
    contacts: dict[str, dict[str, Any]] | None = None
    campaigns: dict[str, dict[str, Any]] | None = None
    outbox: dict[str, Any] | None = None
    suppressions: dict[str, Any] | None = None
    brand_avoid: list[str] | None = None

    try:
        loaded = store.load_companies()
        companies = loaded["by_id"]
        if loaded["invalid"]:
            data_problems.append(
                {
                    "source": "companies.jsonl",
                    "code": "invalid_data",
                    "detail": f"{len(loaded['invalid'])} invalid row(s)",
                }
            )
    except OutreachError as exc:
        data_problems.append(
            {"source": "companies.jsonl", "code": exc.code, "detail": exc.message}
        )
    try:
        loaded = store.load_contacts(companies)
        contacts = loaded["by_id"]
        if loaded["invalid"]:
            data_problems.append(
                {
                    "source": "contacts.jsonl",
                    "code": "invalid_data",
                    "detail": f"{len(loaded['invalid'])} invalid row(s)",
                }
            )
    except OutreachError as exc:
        data_problems.append(
            {"source": "contacts.jsonl", "code": exc.code, "detail": exc.message}
        )
    try:
        loaded = store.load_campaigns()
        campaigns = loaded["by_id"]
        if loaded["invalid"]:
            data_problems.append(
                {
                    "source": "campaigns.json",
                    "code": "invalid_data",
                    "detail": f"{len(loaded['invalid'])} invalid row(s)",
                }
            )
    except OutreachError as exc:
        data_problems.append(
            {"source": "campaigns.json", "code": exc.code, "detail": exc.message}
        )
    try:
        outbox = store.load_outbox()
        if outbox["invalid"]:
            data_problems.append(
                {
                    "source": "outbox.json",
                    "code": "invalid_data",
                    "detail": f"{len(outbox['invalid'])} invalid row(s)",
                }
            )
    except OutreachError as exc:
        data_problems.append(
            {"source": "outbox.json", "code": exc.code, "detail": exc.message}
        )
    try:
        suppressions = store.load_suppressions(required=True)
        if suppressions["invalid"]:
            data_problems.append(
                {
                    "source": "suppressions.json",
                    "code": "invalid_data",
                    "detail": f"{len(suppressions['invalid'])} invalid row(s)",
                }
            )
    except OutreachError as exc:
        data_problems.append(
            {"source": "suppressions.json", "code": exc.code, "detail": exc.message}
        )
    try:
        brand_avoid = _load_brand_avoid()
    except OutreachError as exc:
        data_problems.append(
            {"source": "marketing/brand.json", "code": exc.code, "detail": exc.message}
        )

    if data_problems:
        codes: list[str] = []
        for problem in data_problems:
            if problem["code"] not in codes:
                codes.append(problem["code"])
        _add(
            checks,
            reasons,
            warnings,
            "data_integrity",
            "block",
            False,
            codes[0],
            data_problems,
        )
        for code in codes[1:]:
            if code not in reasons:
                reasons.append(code)
        return result("blocked", None)
    assert companies is not None and contacts is not None and campaigns is not None
    assert outbox is not None and suppressions is not None and brand_avoid is not None

    # --- 2. draft preconditions -----------------------------------------
    draft = outbox["by_id"].get(draft_id)
    if draft is None:
        _add(
            checks,
            reasons,
            warnings,
            "draft_exists",
            "block",
            False,
            "missing_data",
            f"draft '{draft_id}' not found",
        )
        return result("blocked", None)
    _add(checks, reasons, warnings, "draft_exists", "block", True)

    subject = draft["subject"]
    body = draft["body"]
    computed_hash = store.draft_sha256(subject, body)

    _run(
        checks,
        reasons,
        warnings,
        "draft_integrity",
        "block",
        lambda: (
            draft["draft_sha256"] == computed_hash,
            "hash_mismatch",
            None,
        ),
    )
    _run(
        checks,
        reasons,
        warnings,
        "draft_not_superseded",
        "block",
        lambda: (
            draft_id not in outbox["superseded"],
            "draft_superseded",
            None,
        ),
    )

    campaign = campaigns.get(draft["campaign_id"])
    if campaign is None:
        _add(
            checks,
            reasons,
            warnings,
            "campaign_exists",
            "block",
            False,
            "campaign_missing",
            f"campaign '{draft['campaign_id']}' not found",
        )
    else:
        _add(checks, reasons, warnings, "campaign_exists", "block", True)
        _run(
            checks,
            reasons,
            warnings,
            "campaign_not_archived",
            "block",
            lambda: (
                campaign.get("status", "draft") != "archived",
                "campaign_archived",
                None,
            ),
        )

    contact = contacts.get(draft["contact_id"])
    company = companies.get(contact["company_id"]) if contact else None
    if contact is None or company is None:
        _add(
            checks,
            reasons,
            warnings,
            "contact_exists",
            "block",
            False,
            "contact_missing",
            f"contact '{draft['contact_id']}' not found",
        )
    else:
        _add(checks, reasons, warnings, "contact_exists", "block", True)

    email = (contact or {}).get("email", "")
    company_domain = (company or {}).get("domain", "")

    def rule_recipient_email() -> tuple[bool, str | None, Any]:
        if not email or not store.EMAIL_RE.match(email):
            return False, "missing_email", None
        return True, None, None

    _run(checks, reasons, warnings, "recipient_email", "block", rule_recipient_email)

    def rule_email_status() -> tuple[bool, str | None, Any]:
        if contact is None:
            return False, "email_not_verified", "contact_missing"
        verified = contact.get("email_status") == "verified"
        has_source = bool(str(contact.get("verified_source", "")).strip())
        has_time = store.parse_timestamp(contact.get("verified_at")) is not None
        if verified and has_source and has_time:
            return True, None, None
        return False, "email_not_verified", contact.get("email_status", "unknown")

    _run(checks, reasons, warnings, "email_status", "block", rule_email_status)

    def rule_suppression() -> tuple[bool, str | None, Any]:
        if not email:
            return False, "missing_email", "cannot check suppression without email"
        matched = store.suppression_match(
            email, company_domain, suppressions["entries"]
        )
        if matched:
            return False, "suppressed", "email or domain is on the suppression list"
        return True, None, None

    _run(checks, reasons, warnings, "suppression", "block", rule_suppression)

    # --- 3. content rules ------------------------------------------------
    check_subject = store.normalize_check(subject)
    check_body = store.normalize_check(body)

    _run(
        checks,
        reasons,
        warnings,
        "subject_nonempty",
        "block",
        lambda: (bool(check_subject), "subject_empty", None),
    )

    def rule_subject_single_line() -> tuple[bool, str | None, Any]:
        if "\n" in subject or "\r" in subject:
            return False, "subject_multiline", None
        return True, None, None

    _run(
        checks,
        reasons,
        warnings,
        "subject_single_line",
        "block",
        rule_subject_single_line,
    )
    _run(
        checks,
        reasons,
        warnings,
        "subject_length",
        "block",
        lambda: (
            len(check_subject) <= MAX_SUBJECT_CHARS,
            "subject_too_long",
            len(check_subject),
        ),
    )
    _run(
        checks,
        reasons,
        warnings,
        "body_nonempty",
        "block",
        lambda: (bool(check_body), "body_empty", None),
    )
    _run(
        checks,
        reasons,
        warnings,
        "body_max_chars",
        "block",
        lambda: (len(check_body) <= MAX_BODY_CHARS, "body_too_long", len(check_body)),
    )
    _run(
        checks,
        reasons,
        warnings,
        "body_max_words",
        "block",
        lambda: (
            len(check_body.split()) <= MAX_BODY_WORDS,
            "too_many_words",
            len(check_body.split()),
        ),
    )

    def rule_merge_tags() -> tuple[bool, str | None, Any]:
        tokens = _merge_tokens(subject, body)
        unresolved: list[dict[str, str]] = []
        for syntax, field_name in tokens:
            present, value = _resolve_token_field(field_name, contact, company)
            resolved = present and value is not None and str(value).strip() != ""
            if not resolved:
                unresolved.append({"syntax": syntax, "field": field_name})
        if unresolved:
            return False, "unresolved_merge_tag", unresolved
        return True, None, None

    _run(checks, reasons, warnings, "merge_tags", "block", rule_merge_tags)

    def rule_banned() -> tuple[bool, str | None, Any]:
        matches = _banned_matches(subject, body, brand_avoid)
        if matches:
            return False, "banned_phrase", matches
        return True, None, None

    _run(checks, reasons, warnings, "banned_phrases", "block", rule_banned)

    def rule_link_scheme() -> tuple[bool, str | None, Any]:
        report = _link_report(subject, body)
        if report["non_http_schemes"]:
            return False, "invalid_link_scheme", report["non_http_schemes"]
        return True, None, None

    _run(checks, reasons, warnings, "link_scheme", "block", rule_link_scheme)

    def rule_link_count() -> tuple[bool, str | None, Any]:
        report = _link_report(subject, body)
        if report["http_count"] > MAX_LINKS:
            return False, "too_many_links", report["http_count"]
        return True, None, None

    _run(checks, reasons, warnings, "link_count", "block", rule_link_count)

    def rule_opt_out() -> tuple[bool, str | None, Any]:
        campaign_opt_out = (campaign or {}).get("opt_out_text") if campaign else None
        candidates = [campaign_opt_out] if campaign_opt_out else list(OPT_OUT_PHRASES)
        normalized_body = check_body.casefold()
        for candidate in candidates:
            normalized = store.normalize_check(candidate).casefold()
            if normalized and normalized in normalized_body:
                return True, None, None
        return False, "missing_opt_out", None

    _run(checks, reasons, warnings, "opt_out", "block", rule_opt_out)

    def rule_honesty() -> tuple[bool, str | None, Any]:
        normalized_body = check_body.casefold()
        for marker in HONESTY_MARKERS:
            if store.normalize_check(marker).casefold() in normalized_body:
                return True, None, None
        return False, "missing_honesty_suffix", None

    _run(checks, reasons, warnings, "honesty_suffix", "block", rule_honesty)

    # --- 4. warnings (never flip the verdict) ---------------------------
    def warn_claims() -> tuple[bool, str | None, Any]:
        brief_ref = (campaign or {}).get("brief_ref") if campaign else None
        brief_text = _optional_brief_text(brief_ref)
        if brief_text is None:
            return False, "brief_unavailable", {"skipped": "brief_unavailable"}
        brief_normalized = store.normalize_check(brief_text).casefold()
        unmatched = [
            token
            for token in _claim_tokens(body)
            if token.casefold() not in brief_normalized
        ]
        if unmatched:
            return False, "claims_unmatched", unmatched
        return True, None, None

    _run(checks, reasons, warnings, "claims", "warn", warn_claims)

    def warn_invisible() -> tuple[bool, str | None, Any]:
        if store.has_invisible_chars(subject) or store.has_invisible_chars(body):
            return False, "invisible_chars", None
        return True, None, None

    _run(checks, reasons, warnings, "invisible_chars", "warn", warn_invisible)

    def warn_exclamation() -> tuple[bool, str | None, Any]:
        if "!" in subject or "!" in body:
            return False, "exclamation_marks", None
        return True, None, None

    _run(checks, reasons, warnings, "exclamation_marks", "warn", warn_exclamation)

    verdict = "pass" if not reasons else "blocked"
    return result(verdict, computed_hash)


# ---------------------------------------------------------------------------
# Approval validity (5 conditions; used by status and the human CLI)
# ---------------------------------------------------------------------------


def check_approval(approval_id: str) -> dict[str, Any]:
    """Re-validate an approval record against the current draft and gate."""

    reasons: list[str] = []
    try:
        entry = store.get_approval(approval_id)
    except OutreachError as exc:
        return {
            "valid": False,
            "approval_id": approval_id,
            "reasons": [exc.code],
            "detail": exc.message,
        }
    if not entry.get("chain_ok"):
        reasons.append("approval_chain_invalid")
    effective = entry.get("effective") or {}
    if (
        effective.get("decision") != "approved"
        or not str(effective.get("approved_by") or "").strip()
    ):
        reasons.append("approval_invalid")
    approved_by = str(effective.get("approved_by") or "").strip()
    if approved_by and (
        approved_by == "outreach-mcp"
        or approved_by == str(effective.get("requested_by") or "")
    ):
        if "maker_cannot_check" not in reasons:
            reasons.append("maker_cannot_check")
    try:
        outbox = store.load_outbox()
        campaigns = store.load_campaigns()
        companies = store.load_companies()
        contacts = store.load_contacts(companies["by_id"])
        suppressions = store.load_suppressions(required=True)
    except OutreachError as exc:
        return {
            "valid": False,
            "approval_id": approval_id,
            "reasons": [exc.code],
            "detail": exc.message,
            "draft_id": effective.get("draft_id"),
            "decision": effective.get("decision"),
        }
    draft_id = effective.get("draft_id")
    draft = outbox["by_id"].get(draft_id) if draft_id else None
    if draft is None:
        reasons.append("missing_data")
        return {
            "valid": False,
            "approval_id": approval_id,
            "draft_id": draft_id,
            "decision": effective.get("decision"),
            "reasons": reasons,
        }
    computed = store.draft_sha256(draft["subject"], draft["body"])
    if (
        draft.get("draft_sha256") != computed
        or effective.get("draft_sha256") != computed
    ):
        reasons.append("hash_mismatch")
    if draft_id in outbox["superseded"]:
        reasons.append("draft_superseded")
    if effective.get("campaign_id") != draft.get("campaign_id"):
        reasons.append("approval_invalid")
    campaign = campaigns["by_id"].get(draft["campaign_id"])
    if campaign is not None and campaign.get("status") == "archived":
        reasons.append("campaign_archived")
    contact = contacts["by_id"].get(draft["contact_id"])
    company = companies["by_id"].get(contact["company_id"]) if contact else None
    if contact is None:
        reasons.append("contact_missing")
    else:
        if store.suppression_match(
            contact.get("email", ""),
            (company or {}).get("domain", ""),
            suppressions["entries"],
        ):
            reasons.append("suppressed")
    gate_result = gate(draft_id)
    if gate_result["verdict"] != "pass":
        reasons.append("gate_failed")
    unique_reasons: list[str] = []
    for reason in reasons:
        if reason not in unique_reasons:
            unique_reasons.append(reason)
    return {
        "valid": not unique_reasons,
        "approval_id": approval_id,
        "draft_id": draft_id,
        "decision": effective.get("decision"),
        "approved_by": effective.get("approved_by"),
        "draft_sha256": computed,
        "reasons": unique_reasons,
        "gate": {
            "verdict": gate_result["verdict"],
            "reasons": gate_result["reasons"],
            "gate_version": GATE_VERSION,
        },
        "send": False,
    }
