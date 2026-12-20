"""Phase 2 send path — human-triggered TTY CLI only (no MCP tools).

No daemon, no batch, no ``--yes``, no env bypass.  One approval per call.
Every send revalidates keyed anchor, approval, expiry, exact draft hash, gate,
suppression, verified email, caps, quiet hours, gates G1–G7, idempotency and
kill switch.  State transitions are append-only rows in ``outreach/sends.jsonl``
(ids/hashes only; never subject/body/full email).
"""

from __future__ import annotations

import argparse
import fcntl
import getpass
import hashlib
import json
import os
import sys
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Callable

from . import anchor, config as config_module, evidence, gate, gates, mailbox, store
from .store import OutreachError

SEND_STATE_EVENTS = (
    "send_queued",
    "send_started",
    "send_accepted",
    "send_failed",
    "send_unknown",
    "send_resolved",
)


def sends_path():
    return store.outreach_dir() / "sends.jsonl"


@contextmanager
def approval_send_lock(approval_id: str):
    """Exclusive per-approval lock around idempotency check + send appends."""

    locks_dir = store.outreach_dir() / "locks"
    locks_dir.mkdir(parents=True, exist_ok=True)
    lock_path = locks_dir / f"send-{store.sha256_text(approval_id)[:16]}.lock"
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield lock_path
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _print(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def _ok(data: Any, code: str = "ok") -> dict[str, Any]:
    return {"ok": True, "code": code, "data": data}


def _error(code: str, message: str, details: Any = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "ok": False,
        "code": code,
        "error": {"code": code, "message": message},
    }
    if details is not None:
        payload["error"]["details"] = details
    return payload


def _os_user() -> str:
    try:
        name = getpass.getuser()
    except Exception:
        name = ""
    if name and name.strip():
        return name.strip()
    try:
        import pwd

        return pwd.getpwuid(os.getuid()).pw_name.strip()
    except Exception:
        return ""


def hash_recipient(email: str) -> tuple[str, str]:
    normalized = (email or "").strip().lower()
    domain = normalized.rsplit("@", 1)[1] if "@" in normalized else ""
    return store.sha256_text(normalized), store.sha256_text(domain)


def load_sends() -> list[dict[str, Any]]:
    path = sends_path()
    if not path.is_file():
        return []
    rows, problems = store.read_jsonl(path)
    if problems:
        raise OutreachError(
            "invalid_data", "sends.jsonl contains invalid rows", {"problems": problems}
        )
    result: list[dict[str, Any]] = []
    for item in rows:
        row = item["row"]
        if not isinstance(row.get("event"), str) or not isinstance(
            row.get("send_id"), str
        ):
            raise OutreachError("invalid_data", "sends.jsonl row missing event/send_id")
        result.append(row)
    return result


def _append_send_row(row: dict[str, Any]) -> None:
    store.append_jsonl(sends_path(), row)


def _event_ids(
    row: dict[str, Any], extra: dict[str, Any] | None = None
) -> dict[str, Any]:
    ids = {
        "send_id": row.get("send_id"),
        "approval_id": row.get("approval_id"),
        "draft_id": row.get("draft_id"),
        "event": row.get("event"),
    }
    if extra:
        ids.update(extra)
    return ids


def _append_event_for_row(
    row: dict[str, Any],
    extra: dict[str, Any] | None = None,
    actor: str = "outreach-send-cli",
) -> None:
    event = row.get("event")
    if event not in store.EVENT_TYPES:
        return
    store.append_event(
        event,
        ids=_event_ids(row, extra),
        draft_sha256=row.get("draft_sha256"),
        actor=actor,
    )


def _parse_now(now_override: datetime | None) -> datetime:
    return now_override if now_override is not None else store.now()


def idempotency_key(approval_id: str, draft_sha256: str, decision_seq: int) -> str:
    return store.sha256_text(f"{approval_id}:{draft_sha256}:{decision_seq}")


def _state_from_row(row: dict[str, Any]) -> str:
    event = row.get("event")
    if event == "send_queued":
        return "queued"
    if event == "send_started":
        return "sending"
    if event == "send_accepted":
        return "sent"
    if event == "send_failed":
        return "failed"
    if event == "send_unknown":
        return "unknown"
    if event == "send_resolved":
        resolution = row.get("resolution") or row.get("state")
        if resolution in ("sent", "resolved_sent"):
            return "resolved_sent"
        return "resolved_not_sent"
    return ""


def effective_send_state(
    rows: list[dict[str, Any]],
    approval_id: str,
    now_dt: datetime,
    stale_minutes: int,
) -> dict[str, Any]:
    relevant = [
        row
        for row in rows
        if row.get("approval_id") == approval_id
        and row.get("event") in SEND_STATE_EVENTS
    ]
    if not relevant:
        return {"state": "approved", "stale": False, "row": None}
    row = relevant[-1]
    state = _state_from_row(row)
    stale = False
    if state in ("queued", "sending"):
        ts = store.parse_timestamp(row.get("ts"))
        if ts is None or (now_dt - ts).total_seconds() > stale_minutes * 60:
            state = "unknown"
            stale = True
    elif state == "unknown":
        ts = store.parse_timestamp(row.get("ts"))
        if ts is None or (now_dt - ts).total_seconds() > stale_minutes * 60:
            stale = True
    return {"state": state, "stale": stale, "row": row}


def _fail(
    checks: list[dict[str, Any]], code: str, name: str, message: str
) -> dict[str, Any]:
    checks.append({"name": name, "ok": False, "code": code, "message": message})
    return {"ok": False, "code": code, "message": message, "checks": checks}


def _check(
    checks: list[dict[str, Any]],
    name: str,
    ok: bool,
    code: str | None = None,
    message: str = "",
) -> bool:
    checks.append(
        {"name": name, "ok": bool(ok), "code": None if ok else code, "message": message}
    )
    return bool(ok)


def _preflight(
    approval_id: str,
    operator: str,
    *,
    now: datetime | None = None,
    config: dict[str, Any] | None = None,
    send_config_error: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    now_dt = _parse_now(now)
    checks: list[dict[str, Any]] = []
    base: dict[str, Any] = {
        "approval_id": approval_id,
        "operator": operator,
        "checks": checks,
        "send": False,
    }

    def fail(
        code: str, name: str, message: str
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        result = {**base, **_fail(checks, code, name, message)}
        return result, None

    # 1. config / flags / kill switch / operator
    if config_module.kill_switch_file_engaged():
        return fail(
            "kill_switch_engaged", "kill_switch", "KILL_SWITCH marker file is engaged"
        )
    if config is None:
        config, err = config_module.load_send_config_state()
        if config is None:
            return fail(
                "send_disabled",
                "config",
                f"send-config.json unavailable ({err or send_config_error or 'config_invalid'})",
            )
    if not _check(
        checks,
        "send_enabled",
        config["phase2"].get("send_enabled") is True,
        "send_disabled",
        "phase2.send_enabled is not true",
    ):
        return fail("send_disabled", "send_enabled", "phase2.send_enabled is false")
    if config["phase2"]["kill_switch"].get("engaged", True):
        return fail("kill_switch_engaged", "kill_switch", "kill switch is engaged")
    _check(checks, "kill_switch", True)
    allowed = config["phase2"].get("allowed_operators") or []
    if not operator or operator not in allowed:
        return fail(
            "operator_not_allowed", "operator", "operator is not in allowed_operators"
        )
    _check(checks, "operator", True)
    if config["mailbox"].get("adapter") == "none":
        return fail("adapter_disabled", "mailbox_adapter", "mailbox adapter is none")
    if (
        config["mailbox"].get("adapter") == "imap_smtp"
        and os.environ.get("SOLOCORP_OUTREACH_LIVE") != "1"
    ):
        return fail(
            "live_disabled",
            "mailbox_live",
            "live mailbox requires SOLOCORP_OUTREACH_LIVE=1",
        )
    _check(checks, "mailbox_adapter", True)

    # 2. approval + keyed anchor + expiry
    try:
        entry = store.get_approval(approval_id)
    except OutreachError as exc:
        return fail(exc.code, "approval_lookup", exc.message)
    if not entry.get("chain_ok"):
        return fail(
            "approval_chain_invalid", "approval_chain", "approval unkeyed chain invalid"
        )
    _check(checks, "approval_chain", True)
    effective = entry.get("effective") or {}
    request = entry.get("request") or {}
    decision = effective.get("decision")
    if decision != "approved":
        return fail(
            "approval_invalid",
            "approval_decision",
            f"effective decision is '{decision}'",
        )
    approved_by = str(effective.get("approved_by") or "").strip()
    if not approved_by:
        return fail("approval_invalid", "approval_approver", "approved_by is empty")
    if approved_by == "outreach-mcp" or approved_by == str(
        effective.get("requested_by") or ""
    ):
        return fail(
            "maker_cannot_check", "approval_maker", "maker cannot approve own draft"
        )
    _check(checks, "approval_decision", True)

    decision_seq = effective.get("decision_seq")
    if not isinstance(decision_seq, int) or decision_seq < 1:
        return fail("approval_invalid", "approval_seq", "decision_seq missing")
    anchor_result = anchor.verify_anchors(
        require_all_decisions=False,
        required_anchor=(approval_id, "approved", decision_seq),
    )
    if not anchor_result["valid"]:
        reason = (
            anchor_result["reasons"][0]
            if anchor_result["reasons"]
            else "anchor_invalid"
        )
        if reason not in ("approval_unanchored",):
            reason = (
                reason
                if reason.startswith("anchor") or reason == "approval_unanchored"
                else "anchor_invalid"
            )
        return fail(reason, "anchor", "keyed approval anchor verification failed")
    _check(checks, "anchor", True)

    max_age_hours = config["phase2"].get(
        "approval_max_age_hours", config_module.DEFAULT_APPROVAL_MAX_AGE_HOURS
    )
    decided_at = store.parse_timestamp(effective.get("decided_at"))
    if decided_at is None:
        return fail(
            "approval_invalid", "approval_decided_at", "decided_at missing or invalid"
        )
    age_seconds = (now_dt - decided_at).total_seconds()
    if age_seconds > max_age_hours * 3600:
        return fail("approval_expired", "approval_expiry", "approval has expired")
    _check(checks, "approval_expiry", True)

    draft_id = effective.get("draft_id") or request.get("draft_id")
    campaign_id = effective.get("campaign_id") or request.get("campaign_id")
    approved_draft_hash = effective.get("draft_sha256") or request.get("draft_sha256")

    # 3. draft / campaign / contact / gate
    try:
        outbox = store.load_outbox()
        campaigns = store.load_campaigns()
        companies = store.load_companies()
        contacts = store.load_contacts(companies["by_id"])
        suppressions = store.load_suppressions(required=True)
    except OutreachError as exc:
        return fail(exc.code, "state_files", exc.message)
    if suppressions.get("invalid"):
        return fail(
            "invalid_data", "suppressions", "suppressions.json has invalid rows"
        )
    _check(checks, "state_files", True)

    draft = outbox["by_id"].get(draft_id) if draft_id else None
    if draft is None:
        return fail("missing_data", "draft", "draft not found")
    computed = store.draft_sha256(draft["subject"], draft["body"])
    if (
        draft.get("draft_sha256") != computed
        or computed != approved_draft_hash
        or draft.get("campaign_id") != campaign_id
    ):
        return fail("hash_mismatch", "draft_hash", "draft hash does not match approval")
    _check(checks, "draft_hash", True)
    if draft_id in outbox["superseded"]:
        return fail("draft_superseded", "draft_superseded", "draft was superseded")
    _check(checks, "draft_superseded", True)
    campaign = campaigns["by_id"].get(draft["campaign_id"])
    if campaign is None:
        return fail("missing_data", "campaign", "campaign not found")
    if campaign.get("status") == "archived":
        return fail("campaign_archived", "campaign_archived", "campaign is archived")
    _check(checks, "campaign_archived", True)
    contact = contacts["by_id"].get(draft["contact_id"])
    company = companies["by_id"].get(contact["company_id"]) if contact else None
    if contact is None or company is None:
        return fail("contact_missing", "contact", "contact/company not found")
    email = str(contact.get("email", "")).strip().lower()
    if not store.EMAIL_RE.match(email):
        return fail("missing_email", "recipient_email", "recipient email missing")
    if store.suppression_match(
        email, company.get("domain", ""), suppressions["entries"]
    ):
        return fail("suppressed", "suppression", "recipient is on the suppression list")
    _check(checks, "suppression", True)
    recipient_hash, domain_hash = hash_recipient(email)
    from_address = str(config["mailbox"].get("from_address") or "").strip().lower()
    self_test = bool(from_address and email == from_address)

    if (
        contact.get("email_status") != "verified"
        or not str(contact.get("verified_source") or "").strip()
        or store.parse_timestamp(contact.get("verified_at")) is None
    ):
        return fail(
            "email_not_verified",
            "email_status",
            "recipient email is not verified with source+date",
        )
    _check(checks, "email_status", True)

    gate_result = gate.gate(draft_id)
    if gate_result["verdict"] != "pass":
        g_reasons = gate_result.get("reasons", [])
        mapped = "gate_failed"
        for reason in (
            "hash_mismatch",
            "draft_superseded",
            "campaign_archived",
            "suppressed",
        ):
            if reason in g_reasons:
                mapped = reason
                break
        return fail(
            mapped, "gate", f"pre-send gate blocked: {gate_result.get('reasons')}"
        )
    _check(checks, "gate", True)
    if "claims_unmatched" in gate_result.get("warnings", []):
        return fail("claims_unmatched", "claims", "gate reported unmatched claims")
    _check(checks, "claims", True)
    sender_name = str(campaign.get("sender_name") or "").strip()
    sender_reply_to = str(campaign.get("sender_reply_to") or "").strip().lower()
    opt_out_text = str(campaign.get("opt_out_text") or "").strip()
    if (
        not sender_name
        or not sender_reply_to
        or not config_module.EMAIL_RE.match(sender_reply_to)
        or not opt_out_text
    ):
        return fail(
            "sender_identity_missing",
            "sender_identity",
            "campaign sender_name/sender_reply_to/opt_out_text required",
        )
    _check(checks, "sender_identity", True)

    # caps + idempotency
    try:
        sends = load_sends()
    except OutreachError as exc:
        return fail(exc.code, "sends_log", exc.message)
    stale_minutes = config["phase2"].get(
        "stale_send_minutes", config_module.DEFAULT_STALE_SEND_MINUTES
    )
    state_info = effective_send_state(sends, approval_id, now_dt, stale_minutes)
    state = state_info["state"]
    key = idempotency_key(approval_id, computed, decision_seq)
    if state in ("sent", "resolved_sent"):
        return fail("already_sent", "idempotency", "approval already sent")
    if state in ("queued", "sending"):
        return fail("send_in_progress", "idempotency", "send already queued/sending")
    if state == "unknown":
        return fail(
            "send_unknown_unresolved",
            "idempotency",
            "send outcome unknown; resolve first",
        )
    _check(checks, "idempotency", True)

    caps = config["phase2"]["caps"]
    queued_attempts = sum(
        1
        for row in sends
        if row.get("approval_id") == approval_id and row.get("event") == "send_queued"
    )
    if queued_attempts >= caps["per_approval_attempts"]:
        return fail(
            "attempts_exhausted", "cap_attempts", "per-approval attempt cap reached"
        )
    quiet = config["phase2"]["quiet_hours"]
    start, end = config_module.local_day_bounds(now_dt, quiet["tz"])
    in_day: dict[str, dict[str, Any]] = {}
    for row in sends:
        if row.get("event") not in ("send_started", "send_accepted"):
            continue
        ts = store.parse_timestamp(row.get("ts"))
        if ts is not None and start <= ts < end:
            in_day[str(row.get("send_id"))] = row
    if len(in_day) >= caps["per_day_total"]:
        return fail("cap_day_total", "cap_day", "per-day total cap reached")
    domain_rows = [
        row for row in in_day.values() if row.get("domain_sha256") == domain_hash
    ]
    if len(domain_rows) >= caps["per_domain_per_day"]:
        return fail("cap_domain_day", "cap_domain", "per-domain daily cap reached")
    soft_bounces = sum(
        1
        for row in sends
        if row.get("event") == "bounce_soft"
        and row.get("recipient_hash") == recipient_hash
    )
    if soft_bounces >= caps["soft_bounce_limit"]:
        return fail(
            "soft_bounce_limit", "soft_bounce_limit", "soft bounce limit reached"
        )
    _check(checks, "caps", True)

    # quiet hours
    if config_module.quiet_hours_blocked(now_dt, quiet):
        return fail(
            "quiet_hours", "quiet_hours", "send blocked by quiet hours / non-weekday"
        )
    _check(checks, "quiet_hours", True)

    if not config_module.recipient_allowed(email, config):
        return fail(
            "recipient_not_allowed",
            "recipient_allowlist",
            "recipient is not in allowed_recipients/allowed_domains (Owner self-test only by default)",
        )
    _check(checks, "recipient_allowlist", True)

    # gates G1–G7 (G6 may be bypassed only for the Owner self-test recipient)
    gate_rows = gates.evaluate_gates(config)
    required = ["G1", "G2", "G3", "G4", "G5", "G7"] + ([] if self_test else ["G6"])
    gate_code = gates.first_failure(gate_rows, tuple(required))
    if gate_code:
        return fail(gate_code, "gates", "enablement gate check failed")
    _check(checks, "gates", True)

    result = {
        **base,
        "ok": True,
        "code": "ok",
        "message": "preflight passed",
        "draft_id": draft_id,
        "campaign_id": campaign_id,
        "draft_sha256": computed,
        "decision_seq": decision_seq,
        "recipient_masked": store.mask_email(email),
        "recipient_hash": recipient_hash,
        "domain_sha256": domain_hash,
        "subject": draft["subject"],
        "from_address": from_address,
        "self_test": self_test,
        "gate": {
            "verdict": gate_result["verdict"],
            "gate_version": gate_result["gate_version"],
            "warnings": gate_result.get("warnings", []),
        },
        "idempotency_key": key,
        "state": state,
        "gates": gate_rows,
    }
    context = {
        "config": config,
        "draft": draft,
        "contact": contact,
        "company": company,
        "campaign": campaign,
        "email": email,
        "recipient_hash": recipient_hash,
        "domain_sha256": domain_hash,
        "idempotency_key": key,
        "decision_seq": decision_seq,
        "gate_version": gate_result["gate_version"],
        "self_test": self_test,
        "from_address": from_address,
        "state": state,
        "sends": sends,
    }
    return result, context


def preflight_send(
    approval_id: str,
    operator: str,
    *,
    now: datetime | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    result, _ctx = _preflight(approval_id, operator, now=now, config=config)
    return result


def _record_refusal(
    approval_id: str, code: str, operator: str, ctx: dict[str, Any] | None = None
) -> None:
    try:
        store.append_event(
            "send_refused",
            ids={"approval_id": approval_id, "code": code, "operator": operator},
            draft_sha256=(ctx or {}).get("draft", {}).get("draft_sha256")
            if ctx
            else None,
            actor="outreach-send-cli",
        )
    except Exception:
        pass


def execute_send(
    approval_id: str,
    operator: str,
    *,
    now: datetime | None = None,
    config: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], int]:
    """Run revalidation and provider call under an exclusive per-approval lock."""

    with approval_send_lock(approval_id):
        return _execute_send_locked(approval_id, operator, now=now, config=config)


def _execute_send_locked(
    approval_id: str,
    operator: str,
    *,
    now: datetime | None = None,
    config: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], int]:
    now_dt = _parse_now(now)
    result, ctx = _preflight(approval_id, operator, now=now_dt, config=config)
    if not result["ok"] or ctx is None:
        _record_refusal(approval_id, result["code"], operator)
        return result, 1

    send_id = f"snd-{uuid.uuid4().hex[:12]}"
    attempt = (
        sum(
            1
            for row in ctx["sends"]
            if row.get("approval_id") == approval_id
            and row.get("event") == "send_queued"
        )
        + 1
    )
    base_row = {
        "send_id": send_id,
        "approval_id": approval_id,
        "draft_id": result["draft_id"],
        "campaign_id": result["campaign_id"],
        "draft_sha256": result["draft_sha256"],
        "idempotency_key": ctx["idempotency_key"],
        "attempt": attempt,
        "gate_version": ctx["gate_version"],
        "operator": operator,
        "recipient_hash": ctx["recipient_hash"],
        "domain_sha256": ctx["domain_sha256"],
        "self_test": ctx["self_test"],
    }

    queued = {
        **base_row,
        "ts": store.iso_ts(now_dt),
        "event": "send_queued",
        "state": "queued",
    }
    _append_send_row(queued)
    _append_event_for_row(queued, actor=operator)
    started = {
        **base_row,
        "ts": store.iso_ts(now_dt),
        "event": "send_started",
        "state": "sending",
    }
    _append_send_row(started)
    _append_event_for_row(started, actor=operator)

    from_address = ctx["from_address"]
    from_domain = from_address.split("@", 1)[1] if "@" in from_address else "localhost"
    rfc_message_id = f"<outreach-{ctx['idempotency_key'][:24]}@{from_domain}>"
    message = mailbox.OutboundMessage(
        approval_id=approval_id,
        draft_id=result["draft_id"],
        idempotency_key=ctx["idempotency_key"],
        from_address=from_address,
        to_address=ctx["email"],
        subject=ctx["draft"]["subject"],
        body=ctx["draft"]["body"],
        rfc_message_id=rfc_message_id,
    )
    try:
        adapter = mailbox.get_adapter(ctx["config"])
        receipt = adapter.send(message)
    except TimeoutError as exc:
        unknown = {
            **base_row,
            "ts": store.iso_ts(now_dt),
            "event": "send_unknown",
            "state": "unknown",
            "error_code": "timeout",
            "note": type(exc).__name__,
        }
        _append_send_row(unknown)
        _append_event_for_row(unknown, actor=operator)
        evidence_dir = evidence.write_send_evidence(unknown, now_dt=now_dt)
        return _error(
            "send_unknown",
            "provider outcome unknown after submit",
            {"send_id": send_id, "evidence_dir": str(evidence_dir)},
        ), 1
    except OutreachError as exc:
        failed = {
            **base_row,
            "ts": store.iso_ts(now_dt),
            "event": "send_failed",
            "state": "failed",
            "error_code": exc.code,
            "retryable": False,
        }
        _append_send_row(failed)
        _append_event_for_row(failed, actor=operator)
        evidence_dir = evidence.write_send_evidence(failed, now_dt=now_dt)
        return _error(
            "send_failed",
            exc.message,
            {
                "send_id": send_id,
                "error_code": exc.code,
                "evidence_dir": str(evidence_dir),
            },
        ), 1
    except Exception as exc:  # ambiguous provider failure after submit -> unknown
        unknown = {
            **base_row,
            "ts": store.iso_ts(now_dt),
            "event": "send_unknown",
            "state": "unknown",
            "error_code": "ambiguous_error",
            "note": type(exc).__name__,
        }
        _append_send_row(unknown)
        _append_event_for_row(unknown, actor=operator)
        evidence_dir = evidence.write_send_evidence(unknown, now_dt=now_dt)
        return _error(
            "send_unknown",
            "ambiguous provider outcome",
            {"send_id": send_id, "evidence_dir": str(evidence_dir)},
        ), 1

    if receipt.accepted:
        accepted = {
            **base_row,
            "ts": store.iso_ts(now_dt),
            "event": "send_accepted",
            "state": "sent",
            "provider_message_id": receipt.provider_message_id,
            "rfc_message_id": receipt.rfc_message_id or rfc_message_id,
            "accepted_at": store.iso_ts(now_dt),
        }
        _append_send_row(accepted)
        _append_event_for_row(accepted, actor=operator)
        if ctx["self_test"]:
            store.append_event(
                "send_self_test_recorded",
                ids={"send_id": send_id, "approval_id": approval_id},
                draft_sha256=result["draft_sha256"],
                actor=operator,
            )
        evidence_dir = evidence.write_send_evidence(accepted, now_dt=now_dt)
        return _ok(
            {
                "send_id": send_id,
                "approval_id": approval_id,
                "state": "sent",
                "provider_message_id": receipt.provider_message_id,
                "rfc_message_id": accepted["rfc_message_id"],
                "self_test": ctx["self_test"],
                "send": True,
                "evidence_dir": str(evidence_dir),
            }
        ), 0
    failed = {
        **base_row,
        "ts": store.iso_ts(now_dt),
        "event": "send_failed",
        "state": "failed",
        "error_code": receipt.error_code or "rejected_recipient",
        "retryable": bool(receipt.retryable),
    }
    _append_send_row(failed)
    _append_event_for_row(failed, actor=operator)
    evidence_dir = evidence.write_send_evidence(failed, now_dt=now_dt)
    return _error(
        "send_failed",
        "provider refused the message",
        {
            "send_id": send_id,
            "error_code": failed["error_code"],
            "retryable": failed["retryable"],
            "evidence_dir": str(evidence_dir),
        },
    ), 1


def resolve_send(
    send_id: str,
    resolution: str,
    note: str,
    operator: str,
    *,
    now: datetime | None = None,
) -> tuple[dict[str, Any], int]:
    if resolution not in ("sent", "not-sent"):
        return _error("invalid_data", "resolution must be sent or not-sent"), 1
    if not isinstance(note, str) or len(note) > 500:
        return _error("invalid_data", "note must be <= 500 chars"), 1
    now_dt = _parse_now(now)
    try:
        rows = load_sends()
    except OutreachError as exc:
        return _error(exc.code, exc.message), 1
    matching = [row for row in rows if row.get("send_id") == send_id]
    if not matching:
        return _error("missing_data", f"send '{send_id}' not found"), 1
    last = matching[-1]
    state = _state_from_row(last)
    if state not in ("unknown", "queued", "sending"):
        return _error("invalid_state", f"send state '{state}' cannot be resolved"), 1
    if state in ("queued", "sending"):
        config_obj, cfg_err = config_module.load_send_config_state()
        if config_obj is None:
            return _error(
                "send_disabled", f"send-config.json unavailable ({cfg_err})"
            ), 1
        stale_minutes = config_obj["phase2"].get(
            "stale_send_minutes", config_module.DEFAULT_STALE_SEND_MINUTES
        )
        ts = store.parse_timestamp(last.get("ts"))
        if ts is not None and (now_dt - ts).total_seconds() <= stale_minutes * 60:
            return _error(
                "invalid_state", "send is still in progress; not stale yet"
            ), 1
    resolved_state = "resolved_sent" if resolution == "sent" else "resolved_not_sent"
    row = {
        "ts": store.iso_ts(now_dt),
        "send_id": send_id,
        "event": "send_resolved",
        "state": resolved_state,
        "resolution": resolution,
        "approval_id": last.get("approval_id"),
        "draft_id": last.get("draft_id"),
        "campaign_id": last.get("campaign_id"),
        "draft_sha256": last.get("draft_sha256"),
        "idempotency_key": last.get("idempotency_key"),
        "attempt": last.get("attempt"),
        "gate_version": last.get("gate_version"),
        "operator": operator,
        "recipient_hash": last.get("recipient_hash"),
        "domain_sha256": last.get("domain_sha256"),
        "self_test": last.get("self_test", False),
        "note": note or "",
    }
    _append_send_row(row)
    store.append_event(
        "send_resolved",
        ids={
            "send_id": send_id,
            "approval_id": row.get("approval_id"),
            "resolution": resolution,
        },
        draft_sha256=row.get("draft_sha256"),
        actor=operator,
    )
    return _ok(
        {"send_id": send_id, "state": resolved_state, "resolution": resolution}
    ), 0


def record_bounce(
    send_id: str,
    kind: str,
    operator: str,
    note: str = "",
    *,
    now: datetime | None = None,
) -> tuple[dict[str, Any], int]:
    if kind not in ("hard", "soft"):
        return _error("invalid_data", "bounce kind must be hard or soft"), 1
    if not isinstance(note, str) or len(note) > 500:
        return _error("invalid_data", "note must be <= 500 chars"), 1
    now_dt = _parse_now(now)
    try:
        rows = load_sends()
    except OutreachError as exc:
        return _error(exc.code, exc.message), 1
    matching = [row for row in rows if row.get("send_id") == send_id]
    if not matching:
        return _error("missing_data", f"send '{send_id}' not found"), 1
    last = matching[-1]
    ts = store.iso_ts(now_dt)
    base = {
        "ts": ts,
        "send_id": send_id,
        "approval_id": last.get("approval_id"),
        "draft_id": last.get("draft_id"),
        "campaign_id": last.get("campaign_id"),
        "draft_sha256": last.get("draft_sha256"),
        "idempotency_key": last.get("idempotency_key"),
        "attempt": last.get("attempt"),
        "gate_version": last.get("gate_version"),
        "operator": operator,
        "recipient_hash": last.get("recipient_hash"),
        "domain_sha256": last.get("domain_sha256"),
        "self_test": last.get("self_test", False),
        "note": note or "",
    }
    if kind == "soft":
        row = {**base, "event": "bounce_soft", "state": "bounce_soft"}
        _append_send_row(row)
        return _ok({"send_id": send_id, "bounce": "soft", "suppression": None}), 0
    # hard bounce -> find contact email and append suppression immediately (fail-safe)
    try:
        outbox = store.load_outbox()
        campaigns = store.load_campaigns()
        companies = store.load_companies()
        contacts = store.load_contacts(companies["by_id"])
        suppressions = store.load_suppressions(required=False)
    except OutreachError as exc:
        return _error(exc.code, exc.message), 1
    draft = outbox["by_id"].get(last.get("draft_id"))
    contact = contacts["by_id"].get(draft["contact_id"]) if draft else None
    if contact is None or not contact.get("email"):
        return _error(
            "missing_data", "contact not found for hard bounce suppression"
        ), 1
    email = contact["email"].lower()
    entry = {
        "value": email,
        "kind": "email",
        "reason": "hard_bounce",
        "added_at": store.iso_ts(now_dt),
        "added_by": operator,
        "source": "send_cli",
        "source_ref": "sha256:" + store.sha256_text(send_id)[:16],
    }
    validated = store.validate_suppression(entry)
    if not validated["ok"]:
        return _error("invalid_data", "hard bounce suppression entry invalid"), 1
    already = any(
        existing["kind"] == "email" and existing["value"] == email
        for existing in suppressions["entries"]
    )
    if not already:
        store.append_array_entry("suppressions.json", "entries", validated["row"])
    store.append_event(
        "suppression_added",
        ids={
            "kind": "email",
            "value_sha256": store.sha256_text(email)[:16],
            "source": "hard_bounce",
            "source_ref": "sha256:" + store.sha256_text(send_id)[:16],
        },
        actor=operator,
    )
    suppression_evidence = evidence.write_suppression_evidence(
        validated["row"], now_dt=now_dt
    )
    row = {**base, "event": "bounce_hard", "state": "bounce_hard"}
    _append_send_row(row)
    return _ok(
        {
            "send_id": send_id,
            "bounce": "hard",
            "suppression": {
                "kind": "email",
                "value_sha256": store.sha256_text(email)[:16],
            },
            "suppression_evidence_dir": str(suppression_evidence),
        }
    ), 0


def engage_kill_switch(operator: str) -> dict[str, Any]:
    path = config_module.write_kill_switch_marker(f"engaged_by={operator}\n")
    return _ok({"kill_switch": "engaged", "marker": str(path), "engaged": True})


def disengage_kill_switch(
    operator: str, *, config: dict[str, Any] | None = None
) -> tuple[dict[str, Any], int]:
    config_obj, err = (
        (config, None) if config is not None else config_module.load_send_config_state()
    )
    if config_obj is None:
        return _error("send_disabled", f"send-config.json unavailable ({err})"), 1
    allowed = config_obj["phase2"].get("allowed_operators") or []
    if not operator or operator not in allowed:
        return _error("operator_not_allowed", "operator is not in allowed_operators"), 1
    config_module.clear_kill_switch_marker()
    config_module.update_config_kill_switch(False, operator, reason="disengaged")
    return _ok({"kill_switch": "disengaged", "engaged": False}), 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _status_gates_payload() -> dict[str, Any]:
    config, err = config_module.load_send_config_state()
    if config is None:
        return {
            "ok": True,
            "code": "ok",
            "data": {
                "config": None,
                "config_error": err,
                "send_enabled": False,
                "receive_enabled": False,
                "kill_switch_engaged": True,
                "gates": [],
                "all_gates_ok": False,
                "first_failure_code": "send_disabled",
                "send": False,
            },
        }
    summary = gates.gates_summary(config)
    return _ok(
        {
            "config": {
                "send_enabled": config["phase2"]["send_enabled"],
                "receive_enabled": config["phase2"]["receive_enabled"],
                "triage_enabled": config["phase2"]["triage_enabled"],
                "adapter": config["mailbox"]["adapter"],
            },
            "kill_switch_engaged": config_module.kill_switch_engaged(config),
            "gates": summary["gates"],
            "all_gates_ok": summary["all_ok"],
            "first_failure_code": summary["first_failure_code"],
            "send": False,
        }
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="outreach_send", description="Human-only AXIS Outreach send CLI."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("approval_id")
    send = sub.add_parser("send")
    send.add_argument("approval_id")
    resolve = sub.add_parser("resolve")
    resolve.add_argument("send_id")
    resolve.add_argument("resolution", choices=("sent", "not-sent"))
    resolve.add_argument("--note", default="")
    bounce = sub.add_parser("bounce")
    bounce.add_argument("send_id")
    bounce.add_argument("kind", choices=("hard", "soft"))
    bounce.add_argument("--note", default="")
    kill = sub.add_parser("kill")
    kill.add_argument("action", choices=("engage", "disengage"))
    status = sub.add_parser("status")
    status.add_argument("approval_id", nargs="?", default=None)
    status.add_argument("--gates", action="store_true")
    sub.add_parser("gates")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    is_tty: bool | None = None,
    confirm: Callable[[], bool] | None = None,
    user: str | None = None,
) -> int:
    args = _parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    handle = (user if user is not None else _os_user()).strip()
    if args.command == "gates" or (
        args.command == "status" and (args.gates or args.approval_id is None)
    ):
        _print(_status_gates_payload())
        return 0
    if args.command == "plan":
        result = preflight_send(args.approval_id, handle)
        _print(
            _ok(result)
            if result["ok"]
            else _error(
                result["code"], result.get("message", "preflight failed"), result
            )
        )
        return 0 if result["ok"] else 1
    if args.command == "status":
        try:
            approval = store.get_approval(args.approval_id)
        except OutreachError as exc:
            _print(_error(exc.code, exc.message))
            return 1
        result = preflight_send(args.approval_id, handle)
        _print(
            _ok(
                {
                    "gates": _status_gates_payload()["data"],
                    "approval_effective": approval.get("effective"),
                    "preflight": result,
                    "send": False,
                }
            )
        )
        return 0
    if args.command == "kill":
        if args.action == "engage":
            _print(engage_kill_switch(handle or "unknown"))
            return 0
        tty = sys.stdin.isatty() if is_tty is None else bool(is_tty)
        if not tty:
            _print(
                _error("human_required", "kill disengage requires an interactive TTY")
            )
            return 2
        if confirm is not None:
            proceed = bool(confirm())
        else:
            try:
                answer = input("Type y to disengage kill switch: ").strip().lower()
            except EOFError:
                answer = ""
            proceed = answer in ("y", "yes")
        if not proceed:
            _print(_error("cancelled", "human did not confirm"))
            return 1
        payload, code = disengage_kill_switch(handle)
        _print(payload)
        return code
    # send / resolve / bounce require TTY + operator allowlist
    tty = sys.stdin.isatty() if is_tty is None else bool(is_tty)
    if not tty:
        _print(
            _error(
                "human_required",
                f"{args.command} requires an interactive TTY (no --yes/env bypass/batch)",
            )
        )
        return 2
    if args.command == "send":
        preflight = preflight_send(args.approval_id, handle)
        if not preflight["ok"]:
            _record_refusal(args.approval_id, preflight["code"], handle)
            _print(
                _error(
                    preflight["code"],
                    preflight.get("message", "preflight failed"),
                    preflight,
                )
            )
            return 1
        print(
            f"SEND {args.approval_id} to {preflight['recipient_masked']} "
            f"subject={preflight['subject']!r} sha256={preflight['draft_sha256'][:12]}… "
            f"gate={preflight['gate']['verdict']}/{preflight['gate']['gate_version']} as={handle}"
        )
        if confirm is not None:
            proceed = bool(confirm())
        else:
            try:
                answer = input("Type y to confirm send: ").strip().lower()
            except EOFError:
                answer = ""
            proceed = answer in ("y", "yes")
        if not proceed:
            _print(_error("cancelled", "human did not confirm"))
            return 1
        payload, code = execute_send(args.approval_id, handle)
        _print(payload)
        return code
    config, err = config_module.load_send_config_state()
    if config is None:
        _print(_error("send_disabled", f"send-config.json unavailable ({err})"))
        return 1
    allowed = config["phase2"].get("allowed_operators") or []
    if not handle or handle not in allowed:
        _print(_error("operator_not_allowed", "operator is not in allowed_operators"))
        return 1
    if confirm is not None:
        proceed = bool(confirm())
    else:
        try:
            answer = input(f"Type y to confirm {args.command}: ").strip().lower()
        except EOFError:
            answer = ""
        proceed = answer in ("y", "yes")
    if not proceed:
        _print(_error("cancelled", "human did not confirm"))
        return 1
    if args.command == "resolve":
        payload, code = resolve_send(args.send_id, args.resolution, args.note, handle)
        _print(payload)
        return code
    if args.command == "bounce":
        payload, code = record_bounce(args.send_id, args.kind, handle, args.note)
        _print(payload)
        return code
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
