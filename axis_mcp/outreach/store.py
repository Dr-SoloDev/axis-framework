"""AXIS Outreach — data contract, validation and append-only local store (MVP-0).

MIT licensed, clean-room implementation for this repository.  This module
reads and writes only the local data files described in ``outreach/README.md``.

Hard limits for MVP-0:
* no network calls (URLs are provenance data only — never fetched)
* no model / LLM calls
* no sending and no credential storage
* the module is the only writer of ``outreach/*`` data files; everything under
  the data directory except ``README.md`` is local runtime data (gitignored).

A missing or unreadable file is ``missing_data``; malformed content is
``invalid_data``.  Bad rows are reported with reasons and excluded; nothing is
silently dropped.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .. import paths

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
HOST_RE = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$"
)
SOURCE_URL_RE = re.compile(r"^https?://[^\s]+$")
UPPER_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SECRET_KEY_RE = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|credential)", re.IGNORECASE
)

EMAIL_STATUSES = ("verified", "risky", "guess", "invalid", "unknown")
SUPPRESSION_KINDS = ("email", "domain")
DECISION_VALUES = ("pending", "approved", "rejected", "revoked")
EVENT_TYPES = (
    "company_imported",
    "contact_imported",
    "signal_recorded",
    "campaign_created",
    "draft_created",
    "approval_requested",
    "approval_decided",
    "suppression_added",
    "suppression_proposed",
    "send_refused",
    "send_queued",
    "send_started",
    "send_accepted",
    "send_failed",
    "send_unknown",
    "send_resolved",
    "send_self_test_recorded",
    "reply_imported",
    "reply_triaged",
    "activity_proposed",
)

#: Zero-width / bidi / invisible format characters.  Stripped for matching
#: only; the original text is never modified (Thai ZWSP is legitimate).
INVISIBLE_CHARS = frozenset(
    "\u200b\u200c\u200d\u2060\ufeff\u00ad\u180e"
    "\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069"
)

COMPANY_FIELDS = frozenset(
    {
        "ts",
        "id",
        "name",
        "domain",
        "website",
        "country",
        "source_url",
        "observed_at",
        "note",
    }
)
CONTACT_FIELDS = frozenset(
    {
        "ts",
        "id",
        "company_id",
        "email",
        "name",
        "role",
        "email_status",
        "source_url",
        "observed_at",
        "verified_source",
        "verified_at",
    }
)
SIGNAL_FIELDS = frozenset(
    {
        "id",
        "company_id",
        "code",
        "value_text",
        "value_num",
        "source_url",
        "observed_at",
        "confirmed",
    }
)
CAMPAIGN_FIELDS = frozenset(
    {
        "campaign_id",
        "name",
        "goal",
        "channel",
        "brief_ref",
        "created_at",
        "opt_out_text",
        "sender_name",
        "sender_reply_to",
        "status",
    }
)
DRAFT_FIELDS = frozenset(
    {
        "draft_id",
        "campaign_id",
        "contact_id",
        "subject",
        "body",
        "created_at",
        "draft_sha256",
        "supersedes",
    }
)
SUPPRESSION_FIELDS = frozenset(
    {"value", "kind", "reason", "added_at", "added_by", "source", "source_ref"}
)

FORBIDDEN_EVENT_KEYS = frozenset(
    {
        "email",
        "body",
        "subject",
        "value",
        "password",
        "secret",
        "token",
        "api_key",
        "apikey",
    }
)


class OutreachError(ValueError):
    """Structured error with a stable machine-readable code."""

    def __init__(self, code: str, message: str, details: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details


# ---------------------------------------------------------------------------
# Paths, time, hashing, normalisation
# ---------------------------------------------------------------------------


def outreach_dir() -> Path:
    """Data directory: ``SOLOCORP_OUTREACH_DIR`` else ``paths.ensure_workspace_dir``."""

    raw = os.environ.get("SOLOCORP_OUTREACH_DIR", "").strip()
    if raw:
        return Path(raw).expanduser()
    return paths.ensure_workspace_dir("outreach")


def workspace_dir() -> Path:
    """Shared workspace root holding read-only ``sales/`` and ``marketing/``."""

    raw = os.environ.get("SOLOCORP_WORKSPACE", "").strip()
    if raw:
        return Path(raw).expanduser()
    return paths.workspace_dir()


def resolve_workspace_file(ref: str) -> Path | None:
    """Resolve a relative reference (e.g. ``marketing/briefs/x.md``) inside workspace."""

    if not isinstance(ref, str) or not ref.strip():
        return None
    rel = Path(ref.strip())
    if rel.is_absolute():
        return None
    root = workspace_dir().resolve()
    candidate = (root / rel).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def parse_timestamp(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp with timezone; convert Buddhist-era years.

    A year >= 2400 in the leading date position is treated as พ.ศ. (B.E.) and
    converted by subtracting 543.  Naive timestamps are rejected.
    """

    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    match = re.match(r"^(\d{4})(-\d{2}-\d{2}(?:[T ].*)?)$", raw)
    if match and int(match.group(1)) >= 2400:
        year = int(match.group(1)) - 543
        raw = f"{year:04d}{match.group(2)}"
    if raw.endswith("Z") or raw.endswith("z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    if parsed.year >= 2400:
        parsed = parsed.replace(year=parsed.year - 543)
    return parsed


def iso_ts(value: datetime) -> str:
    """Canonical UTC ISO-8601 string."""

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def now() -> datetime:
    raw = os.environ.get("SOLOCORP_OUTREACH_NOW", "").strip()
    if raw:
        parsed = parse_timestamp(raw)
        if parsed is not None:
            return parsed
    return datetime.now(timezone.utc)


def normalize_check(text: str) -> str:
    """NFKC + invisible-char strip + whitespace collapse (matching only)."""

    value = unicodedata.normalize("NFKC", text or "")
    value = "".join(ch for ch in value if ch not in INVISIBLE_CHARS)
    return re.sub(r"\s+", " ", value).strip()


def has_invisible_chars(text: str) -> bool:
    return any(ch in INVISIBLE_CHARS for ch in (text or ""))


def draft_sha256(subject: str, body: str) -> str:
    """``sha256(utf8(NFC(subject) + "\\n" + NFC(body)))``."""

    payload = (
        unicodedata.normalize("NFC", subject)
        + "\n"
        + unicodedata.normalize("NFC", body)
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def mask_email(email: str) -> str:
    email = (email or "").strip()
    if "@" not in email:
        return ""
    local, domain = email.split("@", 1)
    return f"{local[:1]}***@{domain}"


def is_valid_id(value: Any) -> bool:
    return isinstance(value, str) and ID_RE.match(value) is not None


# ---------------------------------------------------------------------------
# Low-level file helpers
# ---------------------------------------------------------------------------


def find_secret_keys(obj: Any) -> list[str]:
    found: list[str] = []
    stack = [obj]
    while stack:
        current = stack.pop()
        if isinstance(current, dict):
            for key, value in current.items():
                if isinstance(key, str) and SECRET_KEY_RE.search(key):
                    found.append(key)
                stack.append(value)
        elif isinstance(current, list):
            stack.extend(current)
    return found


def read_json_object(path: Path, label: str | None = None) -> dict[str, Any]:
    name = label or path.name
    if not path.is_file():
        raise OutreachError(
            "missing_data", paths.missing_data_message(path), {"path": str(path)}
        )
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise OutreachError(
            "invalid_data", f"{name}: {type(exc).__name__}", {"path": str(path)}
        ) from exc
    try:
        document = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise OutreachError(
            "invalid_data",
            f"{name}: invalid JSON (line {exc.lineno})",
            {"path": str(path)},
        ) from exc
    if not isinstance(document, dict):
        raise OutreachError(
            "invalid_data", f"{name} must be a JSON object", {"path": str(path)}
        )
    secret_keys = find_secret_keys(document)
    if secret_keys:
        raise OutreachError(
            "invalid_data",
            f"{name}: forbidden secret-like key '{secret_keys[0]}'",
            {"path": str(path)},
        )
    return document


def read_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (valid entries with line numbers, problems). Whole file must be UTF-8."""

    if not path.is_file():
        raise OutreachError(
            "missing_data", paths.missing_data_message(path), {"path": str(path)}
        )
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise OutreachError(
            "invalid_data", f"{path.name}: {type(exc).__name__}", {"path": str(path)}
        ) from exc
    entries: list[dict[str, Any]] = []
    problems: list[dict[str, Any]] = []
    for lineno, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            problems.append(
                {
                    "line": lineno,
                    "reason_code": "invalid_json",
                    "problems": ["invalid JSON"],
                }
            )
            continue
        if not isinstance(row, dict):
            problems.append(
                {
                    "line": lineno,
                    "reason_code": "invalid_row",
                    "problems": ["row must be an object"],
                }
            )
            continue
        secret_keys = find_secret_keys(row)
        if secret_keys:
            raise OutreachError(
                "invalid_data",
                f"{path.name}: forbidden secret-like key '{secret_keys[0]}'",
                {"path": str(path)},
            )
        entries.append({"line": lineno, "row": row})
    return entries, problems


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _write_json_file(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def append_array_entry(filename: str, key: str, entry: dict[str, Any]) -> Path:
    """Append one entry to a ``{key: [...]}`` JSON file, preserving prior entries."""

    path = outreach_dir() / filename
    if path.is_file():
        document = read_json_object(path)
        existing = document.get(key)
        if not isinstance(existing, list):
            raise OutreachError(
                "invalid_data",
                f"{filename}: '{key}' must be a list",
                {"path": str(path)},
            )
    else:
        document = {key: []}
        existing = document[key]
    existing.append(entry)
    document[key] = existing
    _write_json_file(path, document)
    return path


def read_array_file(filename: str, key: str) -> list[Any]:
    path = outreach_dir() / filename
    document = read_json_object(path)
    items = document.get(key)
    if not isinstance(items, list):
        raise OutreachError(
            "invalid_data", f"{filename}: '{key}' must be a list", {"path": str(path)}
        )
    return items


# ---------------------------------------------------------------------------
# Row validation
# ---------------------------------------------------------------------------


def _problem(code: str, field: str, message: str) -> dict[str, str]:
    return {"code": code, "field": field, "message": message}


def _result(
    row: dict[str, Any] | None,
    problems: list[dict[str, str]],
    warnings: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "ok": not problems,
        "row": row,
        "problems": problems,
        "reason_code": problems[0]["code"] if problems else None,
        "warnings": warnings or [],
    }


def _unknown_fields(
    row: dict[str, Any], allowed: frozenset[str], problems: list
) -> None:
    for key in row:
        if key not in allowed:
            problems.append(
                _problem("unknown_field", str(key), f"unknown field '{key}'")
            )


def _check_id(row: dict[str, Any], field: str, problems: list) -> None:
    value = row.get(field)
    if value is None or (isinstance(value, str) and not value.strip()):
        problems.append(_problem("missing_field", field, f"{field} is required"))
    elif not is_valid_id(value):
        problems.append(
            _problem(
                "invalid_id", field, f"{field} must match ^[a-z0-9][a-z0-9_-]{{0,63}}$"
            )
        )


def _check_ts(
    row: dict[str, Any], field: str, problems: list, *, required: bool
) -> str | None:
    value = row.get(field)
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            problems.append(_problem("missing_field", field, f"{field} is required"))
        return None
    parsed = parse_timestamp(value)
    if parsed is None:
        problems.append(
            _problem(
                "invalid_timestamp", field, f"{field} must be ISO-8601 with timezone"
            )
        )
        return None
    return iso_ts(parsed)


def _check_source(row: dict[str, Any], problems: list) -> str | None:
    value = row.get("source_url")
    if value is None or (isinstance(value, str) and not value.strip()):
        problems.append(
            _problem("missing_source", "source_url", "source_url is required")
        )
        return None
    if not isinstance(value, str) or not SOURCE_URL_RE.match(value.strip()):
        problems.append(
            _problem("invalid_source_url", "source_url", "source_url must be http(s)")
        )
        return None
    return value.strip()


def _check_str(
    row: dict[str, Any],
    field: str,
    problems: list,
    *,
    max_len: int | None = None,
    required: bool = False,
) -> str | None:
    value = row.get(field)
    if value is None:
        if required:
            problems.append(_problem("missing_field", field, f"{field} is required"))
        return None
    if not isinstance(value, str):
        problems.append(_problem("invalid_field", field, f"{field} must be a string"))
        return None
    if required and not value.strip():
        problems.append(_problem("missing_field", field, f"{field} is required"))
        return None
    if max_len is not None and len(value) > max_len:
        problems.append(
            _problem("field_too_long", field, f"{field} exceeds {max_len} chars")
        )
        return None
    return value


def validate_company(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict):
        return _result(None, [_problem("invalid_row", "", "row must be an object")])
    secret_keys = find_secret_keys(row)
    if secret_keys:
        return _result(
            None,
            [
                _problem(
                    "secret_field", secret_keys[0], "secret-like keys are not allowed"
                )
            ],
        )
    problems: list[dict[str, str]] = []
    _unknown_fields(row, COMPANY_FIELDS, problems)
    ts = _check_ts(row, "ts", problems, required=True)
    _check_id(row, "id", problems)
    name = _check_str(row, "name", problems, required=True, max_len=200)
    source_url = _check_source(row, problems)
    observed = _check_ts(row, "observed_at", problems, required=True)
    domain = _check_str(row, "domain", problems, max_len=253)
    if domain:
        domain = domain.strip().lower()
        if not HOST_RE.match(domain):
            problems.append(
                _problem("invalid_domain", "domain", "domain must be lowercase host")
            )
    website = _check_str(row, "website", problems, max_len=500)
    if website:
        if not SOURCE_URL_RE.match(website.strip()):
            problems.append(
                _problem("invalid_url", "website", "website must be http(s)")
            )
    country = _check_str(row, "country", problems, max_len=64)
    note = _check_str(row, "note", problems, max_len=1000)
    if problems:
        return _result(None, problems)
    cleaned = {
        "ts": ts,
        "id": row["id"],
        "name": name,
        "domain": domain or "",
        "website": website.strip() if website else "",
        "country": country or "",
        "source_url": source_url,
        "observed_at": observed,
        "note": note or "",
    }
    return _result(cleaned, [])


def validate_contact(row: Any, companies: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(row, dict):
        return _result(None, [_problem("invalid_row", "", "row must be an object")])
    secret_keys = find_secret_keys(row)
    if secret_keys:
        return _result(
            None,
            [
                _problem(
                    "secret_field", secret_keys[0], "secret-like keys are not allowed"
                )
            ],
        )
    problems: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    _unknown_fields(row, CONTACT_FIELDS, problems)
    ts = _check_ts(row, "ts", problems, required=True)
    _check_id(row, "id", problems)
    company_id = row.get("company_id")
    if company_id is None or (isinstance(company_id, str) and not company_id.strip()):
        problems.append(
            _problem("missing_field", "company_id", "company_id is required")
        )
    elif not is_valid_id(company_id):
        problems.append(
            _problem("invalid_id", "company_id", "company_id is not a valid id")
        )
    elif company_id not in companies:
        problems.append(
            _problem(
                "unknown_company",
                "company_id",
                f"company '{company_id}' does not exist",
            )
        )
    email = _check_str(row, "email", problems, required=True, max_len=320)
    if email is not None:
        email = email.strip().lower()
        if not EMAIL_RE.match(email):
            problems.append(_problem("invalid_email", "email", "invalid email address"))
    name = _check_str(row, "name", problems, max_len=200)
    role = _check_str(row, "role", problems, max_len=200)
    status = row.get("email_status", "unknown")
    if status is None or status == "":
        status = "unknown"
    if not isinstance(status, str) or status not in EMAIL_STATUSES:
        problems.append(
            _problem(
                "invalid_email_status",
                "email_status",
                f"email_status must be one of {', '.join(EMAIL_STATUSES)}",
            )
        )
        status = "unknown"
    source_url = _check_source(row, problems)
    observed = _check_ts(row, "observed_at", problems, required=True)
    verified_source = _check_str(row, "verified_source", problems, max_len=500)
    verified_at = _check_ts(row, "verified_at", problems, required=False)
    if status == "verified" and (
        not (isinstance(verified_source, str) and verified_source.strip())
        or verified_at is None
    ):
        warnings.append(
            {
                "code": "verification_downgraded",
                "field": "email_status",
                "message": "verified requires verified_source and verified_at; stored as unknown",
            }
        )
        status = "unknown"
    if problems:
        return _result(None, problems, warnings)
    cleaned = {
        "ts": ts,
        "id": row["id"],
        "company_id": company_id,
        "email": email,
        "name": name or "",
        "role": role or "",
        "email_status": status,
        "source_url": source_url,
        "observed_at": observed,
    }
    if verified_source:
        cleaned["verified_source"] = verified_source
    if verified_at:
        cleaned["verified_at"] = verified_at
    return _result(cleaned, [], warnings)


def validate_signal(
    row: Any,
    companies: dict[str, dict[str, Any]],
    catalog_codes: set[str] | None = None,
) -> dict[str, Any]:
    if not isinstance(row, dict):
        return _result(None, [_problem("invalid_row", "", "row must be an object")])
    secret_keys = find_secret_keys(row)
    if secret_keys:
        return _result(
            None,
            [
                _problem(
                    "secret_field", secret_keys[0], "secret-like keys are not allowed"
                )
            ],
        )
    problems: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    _unknown_fields(row, SIGNAL_FIELDS, problems)
    _check_id(row, "id", problems)
    company_id = row.get("company_id")
    if company_id is None or (isinstance(company_id, str) and not company_id.strip()):
        problems.append(
            _problem("missing_field", "company_id", "company_id is required")
        )
    elif not is_valid_id(company_id):
        problems.append(
            _problem("invalid_id", "company_id", "company_id is not a valid id")
        )
    elif company_id not in companies:
        problems.append(
            _problem(
                "unknown_company",
                "company_id",
                f"company '{company_id}' does not exist",
            )
        )
    code = row.get("code")
    if code is not None and code != "":
        if not isinstance(code, str) or not UPPER_CODE_RE.match(code):
            problems.append(
                _problem("invalid_code", "code", "code must be UPPER_SNAKE_CASE")
            )
        elif catalog_codes is not None and code not in catalog_codes:
            problems.append(
                _problem(
                    "unknown_signal_code",
                    "code",
                    f"code '{code}' is not in sales/signals.json",
                )
            )
    else:
        code = None
    value_text = _check_str(row, "value_text", problems, max_len=1000)
    value_num = row.get("value_num")
    if value_num is not None:
        if isinstance(value_num, bool) or not isinstance(value_num, (int, float)):
            problems.append(
                _problem(
                    "invalid_value_num",
                    "value_num",
                    "value_num must be a number or null",
                )
            )
    source_url = _check_source(row, problems)
    observed = _check_ts(row, "observed_at", problems, required=True)
    if row.get("confirmed") is True:
        warnings.append(
            {
                "code": "confirmed_forced_false",
                "field": "confirmed",
                "message": "the module never confirms a signal; stored confirmed=false",
            }
        )
    if problems:
        return _result(None, problems, warnings)
    cleaned = {
        "id": row["id"],
        "company_id": company_id,
        "code": code,
        "value_text": value_text or "",
        "value_num": value_num,
        "source_url": source_url,
        "observed_at": observed,
        "confirmed": False,
    }
    return _result(cleaned, [], warnings)


def validate_campaign(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict):
        return _result(None, [_problem("invalid_row", "", "row must be an object")])
    secret_keys = find_secret_keys(row)
    if secret_keys:
        return _result(
            None,
            [
                _problem(
                    "secret_field", secret_keys[0], "secret-like keys are not allowed"
                )
            ],
        )
    problems: list[dict[str, str]] = []
    _unknown_fields(row, CAMPAIGN_FIELDS, problems)
    _check_id(row, "campaign_id", problems)
    name = _check_str(row, "name", problems, required=True, max_len=200)
    goal = _check_str(row, "goal", problems, required=True, max_len=500)
    channel = row.get("channel")
    if not isinstance(channel, str) or not channel.strip():
        problems.append(_problem("missing_field", "channel", "channel is required"))
    elif channel != "email":
        problems.append(
            _problem(
                "unsupported_channel",
                "channel",
                "only channel 'email' is supported in MVP-0",
            )
        )
    created_at = _check_ts(row, "created_at", problems, required=True)
    brief_ref = _check_str(row, "brief_ref", problems, max_len=500)
    opt_out_text = _check_str(row, "opt_out_text", problems, max_len=300)
    sender_name = _check_str(row, "sender_name", problems, max_len=200)
    sender_reply_to = _check_str(row, "sender_reply_to", problems, max_len=320)
    if sender_reply_to:
        if not EMAIL_RE.match(sender_reply_to.strip().lower()):
            problems.append(
                _problem(
                    "invalid_email",
                    "sender_reply_to",
                    "sender_reply_to must be an email",
                )
            )
    status = row.get("status")
    if status is not None and status not in ("draft", "active", "archived"):
        problems.append(
            _problem(
                "invalid_status", "status", "status must be draft, active or archived"
            )
        )
    if problems:
        return _result(None, problems)
    cleaned = {
        "campaign_id": row["campaign_id"],
        "name": name,
        "goal": goal,
        "channel": "email",
        "created_at": created_at,
    }
    if status is not None:
        cleaned["status"] = status
    if brief_ref:
        cleaned["brief_ref"] = brief_ref.strip()
    if opt_out_text:
        cleaned["opt_out_text"] = opt_out_text
    if sender_name:
        cleaned["sender_name"] = sender_name
    if sender_reply_to:
        cleaned["sender_reply_to"] = sender_reply_to.strip().lower()
    return _result(cleaned, [])


def validate_draft(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict):
        return _result(None, [_problem("invalid_row", "", "row must be an object")])
    secret_keys = find_secret_keys(row)
    if secret_keys:
        return _result(
            None,
            [
                _problem(
                    "secret_field", secret_keys[0], "secret-like keys are not allowed"
                )
            ],
        )
    problems: list[dict[str, str]] = []
    _unknown_fields(row, DRAFT_FIELDS, problems)
    _check_id(row, "draft_id", problems)
    _check_id(row, "campaign_id", problems)
    _check_id(row, "contact_id", problems)
    for field, cap in (("subject", 10000), ("body", 100000)):
        if field not in row or row.get(field) is None:
            problems.append(_problem("missing_field", field, f"{field} is required"))
        elif not isinstance(row.get(field), str):
            problems.append(
                _problem("invalid_field", field, f"{field} must be a string")
            )
        elif len(row[field]) > cap:
            problems.append(
                _problem("field_too_long", field, f"{field} exceeds {cap} chars")
            )
    subject = row.get("subject") if isinstance(row.get("subject"), str) else ""
    body = row.get("body") if isinstance(row.get("body"), str) else ""
    created_at = _check_ts(row, "created_at", problems, required=True)
    stored_hash = row.get("draft_sha256")
    if not isinstance(stored_hash, str) or not SHA256_RE.match(stored_hash):
        problems.append(
            _problem(
                "invalid_hash", "draft_sha256", "draft_sha256 must be 64 lowercase hex"
            )
        )
    supersedes = row.get("supersedes")
    if supersedes is not None and not is_valid_id(supersedes):
        problems.append(
            _problem(
                "invalid_id",
                "supersedes",
                "supersedes must be a valid draft_id or null",
            )
        )
    if problems:
        return _result(None, problems)
    cleaned = {
        "draft_id": row["draft_id"],
        "campaign_id": row["campaign_id"],
        "contact_id": row["contact_id"],
        "subject": subject,
        "body": body,
        "created_at": created_at,
        "draft_sha256": stored_hash,
        "supersedes": supersedes,
    }
    return _result(cleaned, [])


def validate_suppression(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict):
        return _result(None, [_problem("invalid_row", "", "row must be an object")])
    secret_keys = find_secret_keys(row)
    if secret_keys:
        return _result(
            None,
            [
                _problem(
                    "secret_field", secret_keys[0], "secret-like keys are not allowed"
                )
            ],
        )
    problems: list[dict[str, str]] = []
    _unknown_fields(row, SUPPRESSION_FIELDS, problems)
    value = row.get("value")
    kind = row.get("kind")
    if not isinstance(value, str) or not value.strip():
        problems.append(_problem("missing_field", "value", "value is required"))
        value = ""
    if kind not in SUPPRESSION_KINDS:
        problems.append(
            _problem("invalid_kind", "kind", "kind must be 'email' or 'domain'")
        )
    value = value.strip().lower() if isinstance(value, str) else ""
    if kind == "email" and value and not EMAIL_RE.match(value):
        problems.append(_problem("invalid_email", "value", "value must be an email"))
    if kind == "domain" and value:
        if value.startswith("@"):
            value = value[1:]
        if not HOST_RE.match(value):
            problems.append(
                _problem("invalid_domain", "value", "value must be a hostname")
            )
    reason = _check_str(row, "reason", problems, max_len=500)
    added_at = _check_ts(row, "added_at", problems, required=False)
    added_by = _check_str(row, "added_by", problems, max_len=120)
    source = _check_str(row, "source", problems, max_len=120)
    source_ref = _check_str(row, "source_ref", problems, max_len=200)
    if problems:
        return _result(None, problems)
    cleaned = {"value": value, "kind": kind}
    if reason:
        cleaned["reason"] = reason
    if added_at:
        cleaned["added_at"] = added_at
    if added_by:
        cleaned["added_by"] = added_by
    if source:
        cleaned["source"] = source
    if source_ref:
        cleaned["source_ref"] = source_ref
    return _result(cleaned, [])


# ---------------------------------------------------------------------------
# Collection loaders (effective record = last valid row per id)
# ---------------------------------------------------------------------------


def _effective(rows: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    effective: dict[str, dict[str, Any]] = {}
    for row in rows:
        effective[row[key]] = row
    return effective


def load_companies() -> dict[str, Any]:
    entries, file_problems = read_jsonl(outreach_dir() / "companies.jsonl")
    invalid = list(file_problems)
    cleaned: list[dict[str, Any]] = []
    for item in entries:
        result = validate_company(item["row"])
        if result["ok"]:
            cleaned.append(result["row"])
        else:
            invalid.append(
                {
                    "line": item["line"],
                    "reason_code": result["reason_code"],
                    "problems": result["problems"],
                }
            )
    by_id = _effective(cleaned, "id")
    return {"by_id": by_id, "items": list(by_id.values()), "invalid": invalid}


def load_contacts(companies: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    if companies is None:
        companies = load_companies()["by_id"]
    entries, file_problems = read_jsonl(outreach_dir() / "contacts.jsonl")
    invalid = list(file_problems)
    cleaned: list[dict[str, Any]] = []
    for item in entries:
        result = validate_contact(item["row"], companies)
        if result["ok"]:
            cleaned.append(result["row"])
        else:
            invalid.append(
                {
                    "line": item["line"],
                    "reason_code": result["reason_code"],
                    "problems": result["problems"],
                }
            )
    by_id = _effective(cleaned, "id")
    return {"by_id": by_id, "items": list(by_id.values()), "invalid": invalid}


def load_catalog() -> dict[str, dict[str, Any]]:
    path = workspace_dir() / "sales" / "signals.json"
    document = read_json_object(path)
    items = document.get("signals")
    if not isinstance(items, list):
        raise OutreachError(
            "invalid_data",
            "signals.json: 'signals' must be a list",
            {"path": str(path)},
        )
    catalog: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get("code"), str):
            raise OutreachError(
                "invalid_data",
                f"signals.json: signals[{index}] must be an object with code",
                {"path": str(path)},
            )
        code = item["code"]
        confirmed = item.get("confirmed") is True
        catalog[code] = {
            "code": code,
            "id": item.get("id"),
            "name": item.get("name", ""),
            "description": item.get("description", ""),
            "confirmed": confirmed,
        }
    return catalog


def load_signals(
    companies: dict[str, dict[str, Any]] | None = None,
    catalog: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if companies is None:
        companies = load_companies()["by_id"]
    catalog_codes = set(catalog.keys()) if catalog is not None else None
    items = read_array_file("signals.json", "signals")
    invalid: list[dict[str, Any]] = []
    cleaned: list[dict[str, Any]] = []
    for index, row in enumerate(items):
        result = validate_signal(row, companies, catalog_codes)
        if result["ok"]:
            cleaned.append(result["row"])
        else:
            invalid.append(
                {
                    "index": index,
                    "reason_code": result["reason_code"],
                    "problems": result["problems"],
                }
            )
    by_id = _effective(cleaned, "id")
    return {"by_id": by_id, "items": list(by_id.values()), "invalid": invalid}


def load_campaigns() -> dict[str, Any]:
    items = read_array_file("campaigns.json", "campaigns")
    invalid: list[dict[str, Any]] = []
    cleaned: list[dict[str, Any]] = []
    for index, row in enumerate(items):
        result = validate_campaign(row)
        if result["ok"]:
            cleaned.append(result["row"])
        else:
            invalid.append(
                {
                    "index": index,
                    "reason_code": result["reason_code"],
                    "problems": result["problems"],
                }
            )
    by_id = _effective(cleaned, "campaign_id")
    return {"by_id": by_id, "items": list(by_id.values()), "invalid": invalid}


def load_outbox() -> dict[str, Any]:
    items = read_array_file("outbox.json", "drafts")
    invalid: list[dict[str, Any]] = []
    cleaned: list[dict[str, Any]] = []
    for index, row in enumerate(items):
        result = validate_draft(row)
        if result["ok"]:
            cleaned.append(result["row"])
        else:
            invalid.append(
                {
                    "index": index,
                    "reason_code": result["reason_code"],
                    "problems": result["problems"],
                }
            )
    by_id = _effective(cleaned, "draft_id")
    superseded = {
        row["supersedes"] for row in cleaned if row.get("supersedes") is not None
    }
    return {
        "by_id": by_id,
        "items": list(by_id.values()),
        "invalid": invalid,
        "superseded": superseded,
    }


def load_suppressions(required: bool = True) -> dict[str, Any]:
    path = outreach_dir() / "suppressions.json"
    if not path.is_file():
        if required:
            raise OutreachError(
                "missing_data", paths.missing_data_message(path), {"path": str(path)}
            )
        return {"entries": [], "invalid": []}
    document = read_json_object(path)
    entries = document.get("entries")
    if not isinstance(entries, list):
        raise OutreachError(
            "invalid_data",
            "suppressions.json: 'entries' must be a list",
            {"path": str(path)},
        )
    invalid: list[dict[str, Any]] = []
    cleaned: list[dict[str, Any]] = []
    for index, row in enumerate(entries):
        result = validate_suppression(row)
        if result["ok"]:
            cleaned.append(result["row"])
        else:
            invalid.append(
                {
                    "index": index,
                    "reason_code": result["reason_code"],
                    "problems": result["problems"],
                }
            )
    return {"entries": cleaned, "invalid": invalid}


def suppression_match(
    email: str, company_domain: str, entries: list[dict[str, Any]]
) -> bool:
    """Email exact (lowercased); domain exact or subdomain match."""

    email = (email or "").strip().lower()
    domains: set[str] = set()
    if "@" in email:
        domains.add(email.rsplit("@", 1)[1])
    if company_domain:
        domains.add(company_domain.strip().lower())
    for entry in entries:
        value = str(entry.get("value", "")).strip().lower()
        if not value:
            continue
        if entry.get("kind") == "email":
            if email and email == value:
                return True
        elif entry.get("kind") == "domain":
            for domain in domains:
                if domain == value or domain.endswith("." + value):
                    return True
    return False


# ---------------------------------------------------------------------------
# Approval records (read-only here; the human CLI writes decisions)
# ---------------------------------------------------------------------------

_DECISION_FILE_RE = re.compile(
    r"^(?P<id>[a-z0-9][a-z0-9_-]{0,63})\.(?P<decision>approved|rejected|revoked)\.(?P<seq>\d+)\.json$"
)
_REQUEST_FILE_RE = re.compile(r"^(?P<id>[a-z0-9][a-z0-9_-]{0,63})\.json$")


def approvals_dir() -> Path:
    return outreach_dir() / "approvals"


def approval_record_hash(record: dict[str, Any]) -> str:
    """Canonical self-hash of an approval decision record (tamper-evident)."""

    data = {key: value for key, value in record.items() if key != "record_sha256"}
    canonical = json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _load_approval_events() -> dict[str, Any]:
    """Load ``approval_decided`` events (authoritative decision history)."""

    path = outreach_dir() / "events.jsonl"
    if not path.is_file():
        return {
            "ok": False,
            "code": "missing_data",
            "by_approval": {},
            "problems": [],
        }
    try:
        entries, problems = read_jsonl(path)
    except OutreachError as exc:
        return {
            "ok": False,
            "code": exc.code,
            "by_approval": {},
            "problems": [exc.message],
        }
    valid = not problems
    by_approval: dict[str, list[dict[str, Any]]] = {}
    for item in entries:
        row = item["row"]
        if row.get("event") != "approval_decided":
            continue
        ids = row.get("ids")
        if not isinstance(ids, dict) or not isinstance(ids.get("approval_id"), str):
            valid = False
            continue
        by_approval.setdefault(ids["approval_id"], []).append(
            {"line": item["line"], "row": row, "ids": ids}
        )
    return {
        "ok": valid,
        "code": None if valid else "invalid_data",
        "by_approval": by_approval,
        "problems": problems,
    }


def _events_match_decisions(
    events_info: dict[str, Any], approval_id: str, entry: dict[str, Any]
) -> bool:
    """Cross-check decision files against ``approval_decided`` events (fail-closed)."""

    decisions = entry["decisions"]
    approval_events = events_info["by_approval"].get(approval_id, [])
    if not decisions:
        # An event without its decision file means the tail was deleted/forged.
        return not approval_events
    if not events_info.get("ok"):
        return False
    if len(approval_events) != len(decisions):
        return False
    seqs: list[Any] = []
    for decision, event in zip(decisions, approval_events):
        ids = event["ids"]
        top = event["row"]
        row = decision["row"]
        seqs.append(ids.get("decision_seq"))
        if ids.get("approval_id") != approval_id:
            return False
        if ids.get("decision") != decision["decision"]:
            return False
        if ids.get("decision_seq") != decision["seq"]:
            return False
        if ids.get("record_sha256") != row.get("record_sha256"):
            return False
        if ids.get("draft_id") != row.get("draft_id"):
            return False
        if top.get("actor") != row.get("approved_by"):
            return False
        if top.get("draft_sha256") is not None and top.get("draft_sha256") != row.get(
            "draft_sha256"
        ):
            return False
    try:
        if seqs != sorted(seqs):
            return False
    except TypeError:
        return False
    return True


def load_approvals() -> dict[str, Any]:
    directory = approvals_dir()
    by_id: dict[str, dict[str, Any]] = {}
    invalid_all: list[dict[str, Any]] = []
    events_info = _load_approval_events()
    if not directory.is_dir():
        for aid, events in events_info["by_approval"].items():
            invalid_all.append(
                {
                    "file": "events.jsonl",
                    "approval_id": aid,
                    "reason_code": "approval_chain_invalid",
                    "message": "approval_decided events exist without approval files",
                }
            )
        return {"by_id": by_id, "invalid": invalid_all}
    for path in sorted(directory.glob("*.json")):
        name = path.name
        try:
            document = read_json_object(path)
        except OutreachError as exc:
            invalid_all.append(
                {"file": name, "reason_code": exc.code, "message": exc.message}
            )
            continue
        decision_match = _DECISION_FILE_RE.match(name)
        request_match = _REQUEST_FILE_RE.match(name)
        if decision_match:
            approval_id = decision_match.group("id")
            seq = int(decision_match.group("seq"))
            decision_from_name = decision_match.group("decision")
            if document.get("approval_id") != approval_id:
                invalid_all.append(
                    {
                        "file": name,
                        "approval_id": approval_id,
                        "reason_code": "invalid_data",
                        "message": "approval_id does not match filename",
                    }
                )
                continue
            entry = by_id.setdefault(
                approval_id,
                {
                    "approval_id": approval_id,
                    "request": None,
                    "request_sha256": None,
                    "decisions": [],
                    "invalid": [],
                },
            )
            entry["decisions"].append(
                {
                    "seq": seq,
                    "decision": document.get("decision"),
                    "decision_from_name": decision_from_name,
                    "row": document,
                    "path": str(path),
                    "file_sha256": sha256_bytes(path.read_bytes()),
                }
            )
        elif request_match:
            approval_id = request_match.group("id")
            if document.get("approval_id") != approval_id:
                invalid_all.append(
                    {
                        "file": name,
                        "approval_id": approval_id,
                        "reason_code": "invalid_data",
                        "message": "approval_id does not match filename",
                    }
                )
                continue
            entry = by_id.setdefault(
                approval_id,
                {
                    "approval_id": approval_id,
                    "request": None,
                    "request_sha256": None,
                    "decisions": [],
                    "invalid": [],
                },
            )
            entry["request"] = document
            entry["request_sha256"] = sha256_bytes(path.read_bytes())
            entry["request_path"] = str(path)
        else:
            invalid_all.append(
                {
                    "file": name,
                    "reason_code": "invalid_data",
                    "message": "unrecognised approval filename",
                }
            )
            continue
    for approval_id, entry in by_id.items():
        entry["decisions"].sort(key=lambda item: item["seq"])
        chain_ok = True
        request = entry["request"]
        if request is not None:
            for field in (
                "approval_id",
                "campaign_id",
                "draft_id",
                "draft_sha256",
                "decision",
            ):
                if field not in request:
                    entry["invalid"].append(
                        {
                            "reason_code": "invalid_data",
                            "message": f"request missing {field}",
                        }
                    )
                    chain_ok = False
        previous_hash = entry["request_sha256"]
        expected_seq = 1
        for decision in entry["decisions"]:
            row = decision["row"]
            if decision["seq"] != expected_seq:
                chain_ok = False
            if decision["decision"] != decision["decision_from_name"]:
                chain_ok = False
            if request is None:
                chain_ok = False
            if row.get("request_sha256") != entry["request_sha256"]:
                chain_ok = False
            if row.get("previous_decision_sha256") != previous_hash:
                chain_ok = False
            if not isinstance(row.get("record_sha256"), str) or row.get(
                "record_sha256"
            ) != approval_record_hash(row):
                chain_ok = False
            for field in (
                "approval_id",
                "campaign_id",
                "draft_id",
                "draft_sha256",
                "decision",
                "approved_by",
                "decided_at",
            ):
                if field not in row:
                    chain_ok = False
            previous_hash = decision["file_sha256"]
            expected_seq += 1
        events_ok = _events_match_decisions(events_info, approval_id, entry)
        if not events_ok:
            chain_ok = False
            entry["invalid"].append(
                {
                    "reason_code": "approval_chain_invalid",
                    "message": "approval_decided events missing or mismatched",
                }
            )
        entry["events_chain_ok"] = events_ok
        entry["chain_ok"] = chain_ok
        if entry["decisions"]:
            entry["effective"] = entry["decisions"][-1]["row"]
        else:
            entry["effective"] = request
        entry["decision_seq"] = (
            entry["decisions"][-1]["seq"] if entry["decisions"] else 0
        )
    for aid, events in sorted(events_info["by_approval"].items()):
        if aid not in by_id:
            invalid_all.append(
                {
                    "file": "events.jsonl",
                    "approval_id": aid,
                    "reason_code": "approval_chain_invalid",
                    "message": "approval_decided events exist without approval records",
                }
            )
    return {"by_id": by_id, "invalid": invalid_all}


def get_approval(approval_id: str) -> dict[str, Any]:
    loaded = load_approvals()
    entry = loaded["by_id"].get(approval_id)
    if entry is None:
        for bad in loaded["invalid"]:
            if (
                approval_id in str(bad.get("file", ""))
                or bad.get("approval_id") == approval_id
            ):
                raise OutreachError(
                    "invalid_data", str(bad.get("message", "invalid approval file"))
                )
        raise OutreachError("missing_data", f"approval '{approval_id}' not found")
    return entry


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


def _assert_event_ids_clean(value: Any) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in FORBIDDEN_EVENT_KEYS:
                raise OutreachError(
                    "invalid_data",
                    f"event ids may not contain '{key}' (ids/hashes only)",
                )
            _assert_event_ids_clean(item)
    elif isinstance(value, list):
        for item in value:
            _assert_event_ids_clean(item)


def append_event(
    event: str,
    ids: dict[str, Any] | None = None,
    draft_sha256: str | None = None,
    actor: str = "outreach-mcp",
) -> None:
    if event not in EVENT_TYPES:
        raise OutreachError("invalid_data", f"unknown event type '{event}'")
    ids = ids or {}
    _assert_event_ids_clean(ids)
    record: dict[str, Any] = {
        "ts": iso_ts(now()),
        "event": event,
        "actor": actor,
        "ids": ids,
    }
    if draft_sha256:
        record["draft_sha256"] = draft_sha256
    record["bus_forwarded"] = False
    append_jsonl(outreach_dir() / "events.jsonl", record)
