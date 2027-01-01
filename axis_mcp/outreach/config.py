"""Phase 2 send/receive configuration (fail-closed, no secrets).

``outreach/send-config.json`` is human-edited runtime data (gitignored) and
never contains credentials.  Missing, unreadable or invalid config means every
Phase-2 capability is OFF (``send_enabled`` / ``receive_enabled`` / kill switch
engaged) — never an implicit default-on.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .. import paths
from . import store
from .store import OutreachError

CONFIG_VERSION = 1
DEFAULT_CAPS = {
    "per_day_total": 10,
    "per_domain_per_day": 1,
    "per_approval_attempts": 1,
    "soft_bounce_limit": 2,
}
DEFAULT_QUIET_HOURS = {
    "enabled": True,
    "start": "18:00",
    "end": "09:00",
    "tz": "Asia/Bangkok",
    "weekdays_only": True,
}
DEFAULT_APPROVAL_MAX_AGE_HOURS = 72
DEFAULT_STALE_SEND_MINUTES = 10
ADAPTERS = ("none", "fake", "imap_smtp")
CREDENTIAL_SOURCES = ("env", "file")
HHMM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

TOP_KEYS = frozenset({"version", "phase2", "gates", "mailbox"})
PHASE2_KEYS = frozenset(
    {
        "send_enabled",
        "receive_enabled",
        "triage_enabled",
        "kill_switch",
        "allowed_operators",
        "allowed_recipients",
        "allowed_domains",
        "owner_opt_in_ref",
        "caps",
        "quiet_hours",
        "approval_max_age_hours",
        "stale_send_minutes",
    }
)
KILL_SWITCH_KEYS = frozenset({"engaged", "reason", "changed_at", "changed_by"})
CAPS_KEYS = frozenset(DEFAULT_CAPS)
QUIET_KEYS = frozenset(DEFAULT_QUIET_HOURS)
GATE_KEYS = frozenset(
    {
        "legal_counsel_ref",
        "owner_email_source_attestation_ref",
        "clean_room_signoff_ref",
        "anchor_key_id",
        "owner_self_test_send_id",
    }
)
MAILBOX_KEYS = frozenset({"adapter", "credential_source", "from_address"})


def config_path() -> Path:
    return store.outreach_dir() / "send-config.json"


def kill_switch_path() -> Path:
    return store.outreach_dir() / "KILL_SWITCH"


def _invalid(problems: list[str]) -> OutreachError:
    return OutreachError(
        "invalid_data", "send-config.json invalid", {"problems": problems}
    )


def _bool(
    value: Any, field: str, problems: list[str], *, default: bool | None = None
) -> bool:
    if value is None and default is not None:
        return default
    if not isinstance(value, bool):
        problems.append(f"{field} must be a boolean")
        return bool(default) if default is not None else False
    return value


def _int(
    value: Any,
    field: str,
    problems: list[str],
    *,
    minimum: int,
    default: int | None = None,
) -> int:
    if value is None and default is not None:
        return default
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        problems.append(f"{field} must be an integer >= {minimum}")
        return default if default is not None else minimum
    return value


def _str_or_none(
    value: Any, field: str, problems: list[str], *, max_len: int = 500
) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > max_len:
        problems.append(f"{field} must be a string <= {max_len} chars or null")
        return None
    return value


def _unknown(
    obj: dict[str, Any], allowed: frozenset[str], prefix: str, problems: list[str]
) -> None:
    for key in sorted(obj):
        if key not in allowed:
            problems.append(f"{prefix}{key}: unknown field")


def validate_send_config(document: Any) -> tuple[dict[str, Any] | None, list[str]]:
    problems: list[str] = []
    if not isinstance(document, dict):
        return None, ["config must be a JSON object"]
    _unknown(document, TOP_KEYS, "", problems)
    if document.get("version") != CONFIG_VERSION:
        problems.append("version must be 1")
    phase2_raw = document.get("phase2")
    gates_raw = document.get("gates")
    mailbox_raw = document.get("mailbox")
    if not isinstance(phase2_raw, dict):
        problems.append("phase2 must be an object")
        phase2_raw = {}
    else:
        _unknown(phase2_raw, PHASE2_KEYS, "phase2.", problems)
    if not isinstance(gates_raw, dict):
        problems.append("gates must be an object")
        gates_raw = {}
    else:
        _unknown(gates_raw, GATE_KEYS, "gates.", problems)
    if not isinstance(mailbox_raw, dict):
        problems.append("mailbox must be an object")
        mailbox_raw = {}
    else:
        _unknown(mailbox_raw, MAILBOX_KEYS, "mailbox.", problems)

    phase2: dict[str, Any] = {
        "send_enabled": _bool(
            phase2_raw.get("send_enabled"),
            "phase2.send_enabled",
            problems,
            default=False,
        ),
        "receive_enabled": _bool(
            phase2_raw.get("receive_enabled"),
            "phase2.receive_enabled",
            problems,
            default=False,
        ),
        "triage_enabled": _bool(
            phase2_raw.get("triage_enabled"),
            "phase2.triage_enabled",
            problems,
            default=False,
        ),
    }

    kill_raw = phase2_raw.get("kill_switch", {"engaged": True})
    if not isinstance(kill_raw, dict):
        problems.append("phase2.kill_switch must be an object")
        kill_raw = {"engaged": True}
    else:
        _unknown(kill_raw, KILL_SWITCH_KEYS, "phase2.kill_switch.", problems)
    phase2["kill_switch"] = {
        "engaged": _bool(
            kill_raw.get("engaged"),
            "phase2.kill_switch.engaged",
            problems,
            default=True,
        ),
        "reason": _str_or_none(
            kill_raw.get("reason"), "phase2.kill_switch.reason", problems, max_len=300
        )
        or "",
        "changed_at": _str_or_none(
            kill_raw.get("changed_at"),
            "phase2.kill_switch.changed_at",
            problems,
            max_len=64,
        ),
        "changed_by": _str_or_none(
            kill_raw.get("changed_by"),
            "phase2.kill_switch.changed_by",
            problems,
            max_len=120,
        ),
    }

    operators = phase2_raw.get("allowed_operators", [])
    if not isinstance(operators, list) or any(
        not isinstance(item, str) or not item.strip() or len(item) > 120
        for item in operators
    ):
        problems.append("phase2.allowed_operators must be a list of non-empty strings")
        operators = []
    phase2["allowed_operators"] = [item.strip() for item in operators]

    recipients = phase2_raw.get("allowed_recipients", [])
    if not isinstance(recipients, list):
        problems.append("phase2.allowed_recipients must be a list of email addresses")
        recipients = []
    normalized_recipients: list[str] = []
    for item in recipients:
        if not isinstance(item, str) or not EMAIL_RE.match(item.strip().lower()):
            problems.append(
                "phase2.allowed_recipients contains an invalid email address"
            )
            continue
        normalized_recipients.append(item.strip().lower())
    phase2["allowed_recipients"] = normalized_recipients

    domains = phase2_raw.get("allowed_domains", [])
    if not isinstance(domains, list):
        problems.append("phase2.allowed_domains must be a list of hostnames")
        domains = []
    normalized_domains: list[str] = []
    for item in domains:
        if not isinstance(item, str):
            problems.append("phase2.allowed_domains contains a non-string hostname")
            continue
        value = item.strip().lower().lstrip("@")
        if not store.HOST_RE.match(value):
            problems.append("phase2.allowed_domains contains an invalid hostname")
            continue
        normalized_domains.append(value)
    phase2["allowed_domains"] = normalized_domains

    phase2["owner_opt_in_ref"] = _str_or_none(
        phase2_raw.get("owner_opt_in_ref"), "phase2.owner_opt_in_ref", problems
    )

    caps_raw = phase2_raw.get("caps", {})
    if not isinstance(caps_raw, dict):
        problems.append("phase2.caps must be an object")
        caps_raw = {}
    else:
        _unknown(caps_raw, CAPS_KEYS, "phase2.caps.", problems)
    phase2["caps"] = {
        "per_day_total": _int(
            caps_raw.get("per_day_total"),
            "phase2.caps.per_day_total",
            problems,
            minimum=1,
            default=DEFAULT_CAPS["per_day_total"],
        ),
        "per_domain_per_day": _int(
            caps_raw.get("per_domain_per_day"),
            "phase2.caps.per_domain_per_day",
            problems,
            minimum=1,
            default=DEFAULT_CAPS["per_domain_per_day"],
        ),
        "per_approval_attempts": _int(
            caps_raw.get("per_approval_attempts"),
            "phase2.caps.per_approval_attempts",
            problems,
            minimum=1,
            default=DEFAULT_CAPS["per_approval_attempts"],
        ),
        "soft_bounce_limit": _int(
            caps_raw.get("soft_bounce_limit"),
            "phase2.caps.soft_bounce_limit",
            problems,
            minimum=0,
            default=DEFAULT_CAPS["soft_bounce_limit"],
        ),
    }

    quiet_raw = phase2_raw.get("quiet_hours", {})
    if not isinstance(quiet_raw, dict):
        problems.append("phase2.quiet_hours must be an object")
        quiet_raw = {}
    else:
        _unknown(quiet_raw, QUIET_KEYS, "phase2.quiet_hours.", problems)
    quiet = {
        "enabled": _bool(
            quiet_raw.get("enabled"),
            "phase2.quiet_hours.enabled",
            problems,
            default=True,
        ),
        "start": quiet_raw.get("start", DEFAULT_QUIET_HOURS["start"]),
        "end": quiet_raw.get("end", DEFAULT_QUIET_HOURS["end"]),
        "tz": quiet_raw.get("tz", DEFAULT_QUIET_HOURS["tz"]),
        "weekdays_only": _bool(
            quiet_raw.get("weekdays_only"),
            "phase2.quiet_hours.weekdays_only",
            problems,
            default=True,
        ),
    }
    for field in ("start", "end"):
        if not isinstance(quiet[field], str) or not HHMM_RE.match(quiet[field]):
            problems.append(f"phase2.quiet_hours.{field} must be HH:MM")
    if not isinstance(quiet["tz"], str) or not quiet["tz"]:
        problems.append("phase2.quiet_hours.tz must be a timezone name")
    else:
        try:
            ZoneInfo(quiet["tz"])
        except (ZoneInfoNotFoundError, ValueError):
            problems.append("phase2.quiet_hours.tz is not a known timezone")
    phase2["quiet_hours"] = quiet

    phase2["approval_max_age_hours"] = _int(
        phase2_raw.get("approval_max_age_hours"),
        "phase2.approval_max_age_hours",
        problems,
        minimum=1,
        default=DEFAULT_APPROVAL_MAX_AGE_HOURS,
    )
    phase2["stale_send_minutes"] = _int(
        phase2_raw.get("stale_send_minutes"),
        "phase2.stale_send_minutes",
        problems,
        minimum=1,
        default=DEFAULT_STALE_SEND_MINUTES,
    )

    gates: dict[str, Any] = {}
    for key in GATE_KEYS:
        gates[key] = _str_or_none(gates_raw.get(key), f"gates.{key}", problems)

    adapter = mailbox_raw.get("adapter", "none")
    if adapter not in ADAPTERS:
        problems.append(f"mailbox.adapter must be one of {', '.join(ADAPTERS)}")
        adapter = "none"
    credential_source = mailbox_raw.get("credential_source", "env")
    if credential_source not in CREDENTIAL_SOURCES:
        problems.append("mailbox.credential_source must be 'env' or 'file'")
        credential_source = "env"
    from_address = _str_or_none(
        mailbox_raw.get("from_address"), "mailbox.from_address", problems, max_len=320
    )
    if from_address:
        from_address = from_address.strip().lower()
        if not EMAIL_RE.match(from_address):
            problems.append("mailbox.from_address must be an email address")
    mailbox = {
        "adapter": adapter,
        "credential_source": credential_source,
        "from_address": from_address,
    }

    if problems:
        return None, problems
    return {
        "version": CONFIG_VERSION,
        "phase2": phase2,
        "gates": gates,
        "mailbox": mailbox,
    }, []


def load_send_config() -> dict[str, Any]:
    """Read + validate config; missing/invalid raises missing_data/invalid_data."""

    path = config_path()
    if not path.is_file():
        raise OutreachError("missing_data", f"send-config.json missing at {path}")
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise OutreachError(
            "invalid_data", f"send-config.json unreadable: {type(exc).__name__}"
        ) from exc
    try:
        document = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise OutreachError(
            "invalid_data", f"send-config.json invalid JSON (line {exc.lineno})"
        ) from exc
    cleaned, problems = validate_send_config(document)
    if problems or cleaned is None:
        raise _invalid(problems)
    return cleaned


def load_send_config_state() -> tuple[dict[str, Any] | None, str | None]:
    """Fail-closed loader: returns (config|None, error_code config_missing/config_invalid)."""

    try:
        return load_send_config(), None
    except OutreachError as exc:
        if exc.code == "missing_data":
            return None, "config_missing"
        return None, "config_invalid"


def kill_switch_file_engaged() -> bool:
    """Presence = engaged; any stat error (except not-found) = engaged."""

    path = kill_switch_path()
    try:
        os.stat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return True


def kill_switch_engaged(config: dict[str, Any] | None) -> bool:
    if kill_switch_file_engaged():
        return True
    if config is None:
        return True
    return bool(config["phase2"]["kill_switch"].get("engaged", True))


def write_kill_switch_marker(content: str | None = None) -> Path:
    path = kill_switch_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        content or f"engaged_at={store.iso_ts(store.now())}\n", encoding="utf-8"
    )
    return path


def clear_kill_switch_marker() -> None:
    path = kill_switch_path()
    if path.exists():
        path.unlink()


def update_config_kill_switch(
    engaged: bool, operator: str, reason: str = ""
) -> dict[str, Any]:
    config = load_send_config()
    config["phase2"]["kill_switch"] = {
        "engaged": bool(engaged),
        "reason": reason,
        "changed_at": store.iso_ts(store.now()),
        "changed_by": operator,
    }
    path = config_path()
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    os.replace(tmp, path)
    return config


def resolve_ref(ref: str | None) -> Path | None:
    """Resolve a gate reference to an existing non-empty file, else None."""

    if not isinstance(ref, str) or not ref.strip():
        return None
    candidate = Path(ref.strip()).expanduser()
    candidates: list[Path] = [candidate] if candidate.is_absolute() else []
    if not candidate.is_absolute():
        try:
            candidates.append(store.workspace_dir() / candidate)
        except Exception:
            pass
        candidates.append(Path(__file__).resolve().parents[2] / candidate)
    for path in candidates:
        try:
            if path.is_file() and path.stat().st_size > 0:
                return path
        except OSError:
            continue
    return None


def quiet_hours_blocked(now_dt: datetime, quiet: dict[str, Any]) -> bool:
    if not quiet.get("enabled", True):
        return False
    tz = ZoneInfo(quiet["tz"])
    local = now_dt.astimezone(tz)
    if quiet.get("weekdays_only", True) and local.weekday() >= 5:
        return True
    start_h, start_m = (int(part) for part in quiet["start"].split(":"))
    end_h, end_m = (int(part) for part in quiet["end"].split(":"))
    start = start_h * 60 + start_m
    end = end_h * 60 + end_m
    current = local.hour * 60 + local.minute
    if start == end:
        return True
    if start > end:
        return current >= start or current < end
    return start <= current < end


def local_day_bounds(now_dt: datetime, tz_name: str) -> tuple[datetime, datetime]:
    tz = ZoneInfo(tz_name)
    local = now_dt.astimezone(tz)
    start = datetime.combine(local.date(), time.min, tzinfo=tz)
    end = start + timedelta(days=1)
    return start, end


def recipient_allowed(email: str, config: dict[str, Any]) -> bool:
    """Recipient allowlist (default = Owner/self-test address only).

    Explicit ``allowed_recipients`` (emails) or ``allowed_domains`` (exact or
    subdomain) must be added by the Owner to send to anyone else.
    """

    normalized = (email or "").strip().lower()
    if not normalized or not EMAIL_RE.match(normalized):
        return False
    owner = (config.get("mailbox", {}).get("from_address") or "").strip().lower()
    if owner and normalized == owner:
        return True
    phase2 = config.get("phase2", {})
    if normalized in (phase2.get("allowed_recipients") or []):
        return True
    domain = normalized.rsplit("@", 1)[1]
    for allowed in phase2.get("allowed_domains") or []:
        if domain == allowed or domain.endswith("." + allowed):
            return True
    return False


def normalize_operator(
    value: str | None, config: dict[str, Any]
) -> tuple[str | None, str | None]:
    """Return (operator, reason) — operator must be in allowed_operators."""

    handle = (value or "").strip()
    allowed = config["phase2"].get("allowed_operators") or []
    if not handle:
        return None, "operator_not_allowed"
    if handle not in allowed:
        return None, "operator_not_allowed"
    return handle, None
