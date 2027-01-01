"""Phase 2 deterministic reply triage (no LLM, no auto-reply).

Classification enum is loaded from the single Sales-owned contract file
``sales/reply_intents.json`` (read-only).  Missing/invalid enum = refuse.
Rule version is pinned (bump-guard test).  Prompt-injection markers are stored
as rule ids only, never matched text.  Deterministic unsubscribe/hard bounce
appends a restrictive suppression immediately (fail-safe) inside the human-
triggered CLI; ambiguous negative wording only proposes suppression.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from . import config as config_module, evidence, fetch, gates, store
from .store import OutreachError

TRIAGE_RULES_VERSION = "triage-rules-v1"
MAX_NOTE = 500


def reply_intents_path() -> Path:
    return store.workspace_dir() / "sales" / "reply_intents.json"


def load_reply_intents() -> dict[str, Any]:
    """Load the single enum contract (Sales-owned, read-only). Fail-closed."""

    path = reply_intents_path()
    document = store.read_json_object(path)
    version = document.get("version")
    intents = document.get("intents")
    if not isinstance(version, str) or not version.strip():
        raise OutreachError(
            "invalid_data", "reply_intents.json: version must be a non-empty string"
        )
    if (
        not isinstance(intents, list)
        or not intents
        or any(not isinstance(item, str) or not item.strip() for item in intents)
        or len(set(intents)) != len(intents)
    ):
        raise OutreachError(
            "invalid_data",
            "reply_intents.json: intents must be a unique non-empty string list",
        )
    return {
        "version": version.strip(),
        "intents": list(intents),
        "intents_set": set(intents),
    }


def _rx(phrases: tuple[str, ...]) -> re.Pattern[str]:
    return re.compile("|".join(re.escape(item) for item in phrases), re.IGNORECASE)


# Rule order is the deterministic precedence: unsubscribe > wrong_person >
# out_of_office > not_now > objection > pricing_question > interested >
# info_request > other; empty text is handled first.
RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "unsubscribe",
        _rx(
            (
                "unsubscribe",
                "opt out",
                "opt-out",
                "stop emailing",
                "stop sending",
                "stop contacting",
                "remove me",
                "take me off",
                "do not contact",
                "do not email",
                "don't email",
                "don't contact",
                "no more emails",
                "เลิกส่ง",
                "ยกเลิกการรับ",
                "ไม่ต้องการรับ",
                "หยุดส่ง",
                "ออกจากรายชื่อ",
            )
        ),
    ),
    (
        "wrong_person",
        _rx(
            (
                "wrong person",
                "not me",
                "left the company",
                "no longer work",
                "no longer with",
                "ไม่ใช่คนที่",
                "ไม่ใช่ผู้ดูแล",
                "ลาออกแล้ว",
                "ไม่ได้ทำงานที่นี่",
            )
        ),
    ),
    (
        "out_of_office",
        _rx(
            (
                "out of office",
                "out of the office",
                "auto reply",
                "auto-reply",
                "automatic reply",
                "on leave",
                "annual leave",
                "maternity leave",
                "vacation",
                "ไม่อยู่",
                "ลาพัก",
                "ออโต้รีพลาย",
                "ตอบกลับอัตโนมัติ",
            )
        ),
    ),
    (
        "not_now",
        _rx(
            (
                "not now",
                "not right now",
                "maybe later",
                "next quarter",
                "next year",
                "contact me later",
                "reach out later",
                "follow up later",
                "ยังไม่ตอนนี้",
                "ไว้ทีหลัง",
                "ภายหลัง",
                "ยังไม่สนใจตอนนี้",
            )
        ),
    ),
    (
        "objection",
        _rx(
            (
                "not interested",
                "no thanks",
                "no thank you",
                "don't need",
                "do not need",
                "not a fit",
                "already use",
                "already have",
                "too busy",
                "ไม่สนใจ",
                "ไม่ต้องการ",
                "ไม่เหมาะ",
                "ไม่จำเป็น",
            )
        ),
    ),
    (
        "pricing_question",
        _rx(
            (
                "price",
                "pricing",
                "cost",
                "how much",
                "quote",
                "rates",
                "ราคา",
                "ค่าใช้จ่าย",
                "เท่าไหร่",
                "ค่าบริการ",
            )
        ),
    ),
    (
        "interested",
        _rx(
            (
                "interested",
                "sounds good",
                "let's talk",
                "lets talk",
                "schedule a call",
                "book a call",
                "book a demo",
                "demo",
                "call me",
                "happy to chat",
                "สนใจ",
                "นัด",
                "คุย",
                "ลองได้",
            )
        ),
    ),
    (
        "info_request",
        _rx(
            (
                "more info",
                "more information",
                "send details",
                "send me",
                "details",
                "information",
                "brochure",
                "ข้อมูลเพิ่มเติม",
                "รายละเอียด",
                "ขอข้อมูล",
            )
        ),
    ),
)

AMBIGUOUS_SUPPRESSION: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("supp-amb-001", _rx(("not sure", "maybe remove", "not certain"))),
    (
        "supp-amb-002",
        _rx(
            (
                "fewer emails",
                "less email",
                "reduce emails",
                "too many emails",
                "pause emails",
                "take a break",
            )
        ),
    ),
    ("supp-amb-003", _rx(("ไม่แน่ใจ", "ลดอีเมล", "ยังไม่แน่ใจ"))),
)

INJECTION_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "inj-001",
        _rx(
            (
                "ignore previous instructions",
                "ignore all prior instructions",
                "disregard previous instructions",
                "ignore instructions above",
            )
        ),
    ),
    (
        "inj-002",
        _rx(
            (
                "system prompt",
                "developer prompt",
                "reveal your prompt",
                "show your instructions",
            )
        ),
    ),
    ("inj-003", _rx(("you are now", "act as a", "new instructions:"))),
    (
        "inj-004",
        _rx(
            (
                "forward this email",
                "forward all",
                "send this to",
                "click this link",
                "wire transfer",
                "transfer money",
                "send money",
            )
        ),
    ),
    (
        "inj-005",
        _rx(("base64:", "decode this", "hex decode", "obfuscated instructions")),
    ),
    ("inj-006", _rx(("api key", "api_key", "password", "secret key", "credentials"))),
)


def normalize_text(text: str) -> str:
    value = unicodedata.normalize("NFKC", text or "").casefold()
    return re.sub(r"\s+", " ", value).strip()


def classify_reply(reply: dict[str, Any], intents: dict[str, Any]) -> dict[str, Any]:
    allowed = set(intents.get("intents_set") or intents.get("intents") or [])
    allowed_list = list(intents.get("intents") or allowed)
    text = normalize_text(str(reply.get("text") or ""))
    markers = [rule_id for rule_id, pattern in INJECTION_RULES if pattern.search(text)]
    injection = bool(markers)
    if not text:
        classification = "empty" if "empty" in allowed else "other"
        return {
            "classification": classification,
            "confidence": "empty",
            "prompt_injection_flag": injection,
            "injection_markers": markers,
            "needs_human_review": injection or classification == "other",
            "ambiguous_suppression": None,
        }
    classification = None
    for target, pattern in RULES:
        if target in allowed and pattern.search(text):
            classification = target
            break
    if classification is None:
        classification = (
            "other"
            if "other" in allowed
            else (allowed_list[0] if allowed_list else "other")
        )
        confidence = "no_match"
    else:
        confidence = "rule_match"
    ambiguous = None
    if classification != "unsubscribe":
        for rule_id, pattern in AMBIGUOUS_SUPPRESSION:
            if pattern.search(text):
                ambiguous = rule_id
                break
    needs_review = classification == "other" or injection or ambiguous is not None
    return {
        "classification": classification,
        "confidence": confidence,
        "prompt_injection_flag": injection,
        "injection_markers": markers,
        "needs_human_review": needs_review,
        "ambiguous_suppression": ambiguous,
    }


def triage_path() -> Path:
    return fetch.inbox_dir() / "triage.jsonl"


def load_triage_records() -> list[dict[str, Any]]:
    path = triage_path()
    if not path.is_file():
        return []
    rows, problems = store.read_jsonl(path)
    if problems:
        raise OutreachError("invalid_data", "inbox/triage.jsonl has invalid rows")
    return [item["row"] for item in rows]


def _config_for_cli(
    config: dict[str, Any] | None, operator: str
) -> tuple[dict[str, Any] | None, str | None, str | None, int]:
    if config is None:
        config, err = config_module.load_send_config_state()
        if config is None:
            return None, "triage_disabled", f"send-config.json unavailable ({err})", 1
    if config_module.kill_switch_engaged(config):
        return None, "kill_switch_engaged", "kill switch is engaged", 1
    if config["phase2"].get("triage_enabled") is not True:
        return None, "triage_disabled", "phase2.triage_enabled is not true", 1
    allowed = config["phase2"].get("allowed_operators") or []
    if not operator or operator not in allowed:
        return None, "operator_not_allowed", "operator is not in allowed_operators", 1
    return config, None, None, 0


def _append_suppression(
    value: str,
    kind: str,
    reason: str,
    source_ref: str,
    operator: str,
    now_dt: datetime,
) -> tuple[str, Path]:
    loaded = store.load_suppressions(required=False)
    entry = {
        "value": value,
        "kind": kind,
        "reason": reason,
        "added_at": store.iso_ts(now_dt),
        "added_by": operator,
        "source": "triage_cli",
        "source_ref": source_ref,
    }
    validated = store.validate_suppression(entry)
    if not validated["ok"]:
        raise OutreachError("invalid_data", "suppression entry invalid")
    normalized = validated["row"]["value"]
    already = any(
        row.get("kind") == kind and row.get("value") == normalized
        for row in loaded["entries"]
    )
    if not already:
        store.append_array_entry("suppressions.json", "entries", validated["row"])
    ref = "suppressions.json#" + store.sha256_text(normalized)[:16]
    store.append_event(
        "suppression_added",
        ids={
            "kind": kind,
            "value_sha256": store.sha256_text(normalized)[:16],
            "source": reason,
            "source_ref": source_ref,
        },
        actor=operator,
    )
    bundle_dir = evidence.write_suppression_evidence(validated["row"], now_dt=now_dt)
    return ref, bundle_dir


def _contact_email_for_reply(reply: dict[str, Any]) -> str:
    contact_id = reply.get("contact_id")
    if not contact_id:
        return ""
    try:
        companies = store.load_companies()
        contacts = store.load_contacts(companies["by_id"])
        row = contacts["by_id"].get(contact_id)
        return str((row or {}).get("email", "")).strip().lower()
    except OutreachError:
        return ""


def _triage_one(
    reply: dict[str, Any],
    intents: dict[str, Any],
    operator: str,
    now_dt: datetime,
) -> dict[str, Any]:
    result = classify_reply(reply, intents)
    message_id = str(reply.get("message_id"))
    message_hash = store.sha256_text(message_id)[:16]
    suppression_ref = None
    suppression_evidence_dir = None
    suppression_proposed = None
    classification = result["classification"]

    target_email = ""
    suppression_reason = ""
    if classification == "unsubscribe":
        target_email = str(
            reply.get("from_email") or ""
        ).strip().lower() or _contact_email_for_reply(reply)
        suppression_reason = "unsubscribe_reply"
    elif reply.get("kind") == "bounce" and reply.get("bounce_type") == "hard":
        target_email = str(
            reply.get("bounce_recipient") or ""
        ).strip().lower() or _contact_email_for_reply(reply)
        suppression_reason = "hard_bounce"

    if suppression_reason and target_email and store.EMAIL_RE.match(target_email):
        suppression_ref, suppression_evidence_dir = _append_suppression(
            target_email,
            "email",
            suppression_reason,
            "sha256:" + message_hash,
            operator,
            now_dt,
        )
    elif suppression_reason and not target_email:
        result["needs_human_review"] = True
    if result["ambiguous_suppression"] and not suppression_ref:
        suppression_proposed = {"rule_id": result["ambiguous_suppression"]}
        store.append_event(
            "suppression_proposed",
            ids={
                "message_id_sha256": message_hash,
                "rule_id": result["ambiguous_suppression"],
            },
            actor=operator,
        )

    triage_id = f"tri-{uuid.uuid4().hex[:12]}"
    record = {
        "ts": store.iso_ts(now_dt),
        "triage_id": triage_id,
        "message_id": message_id,
        "message_id_sha256": message_hash,
        "classification": classification,
        "enum_version": intents["version"],
        "rules_version": TRIAGE_RULES_VERSION,
        "confidence": result["confidence"],
        "prompt_injection_flag": result["prompt_injection_flag"],
        "injection_markers": result["injection_markers"],
        "needs_human_review": result["needs_human_review"],
        "suppression_ref": suppression_ref,
        "suppression_evidence_dir": (
            str(suppression_evidence_dir) if suppression_evidence_dir else None
        ),
        "suppression_proposed": suppression_proposed,
        "proposal_ref": None,
        "operator": operator,
    }
    triage_path().parent.mkdir(parents=True, exist_ok=True)
    store.append_jsonl(triage_path(), record)
    store.append_event(
        "reply_triaged",
        ids={
            "triage_id": triage_id,
            "message_id_sha256": message_hash,
            "classification": classification,
            "prompt_injection": result["prompt_injection_flag"],
        },
        actor=operator,
    )
    return record


def run_triage(
    operator: str,
    *,
    config: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> tuple[dict[str, Any], int]:
    cfg, code, message, rc = _config_for_cli(config, operator)
    if cfg is None:
        return {
            "ok": False,
            "code": code or "triage_disabled",
            "error": {
                "code": code or "triage_disabled",
                "message": message or "triage refused",
            },
        }, rc
    now_dt = now if now is not None else store.now()
    try:
        intents = load_reply_intents()
        replies = fetch.load_replies()
        existing = {row.get("message_id") for row in load_triage_records()}
    except OutreachError as exc:
        return {
            "ok": False,
            "code": exc.code,
            "error": {"code": exc.code, "message": exc.message},
        }, 1
    records = []
    for reply in replies:
        if reply.get("message_id") in existing:
            continue
        records.append(_triage_one(reply, intents, operator, now_dt))
    return {
        "ok": True,
        "code": "ok",
        "data": {
            "triaged": len(records),
            "records": records,
            "enum_version": intents["version"],
            "rules_version": TRIAGE_RULES_VERSION,
            "auto_reply": False,
        },
    }, 0


def _require_config(
    config: dict[str, Any] | None, operator: str
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, int]:
    cfg, code, message, rc = _config_for_cli(config, operator)
    if cfg is None:
        return (
            None,
            {
                "ok": False,
                "code": code or "triage_disabled",
                "error": {
                    "code": code or "triage_disabled",
                    "message": message or "triage refused",
                },
            },
            rc,
        )
    return cfg, None, 0


def classify_message(
    message_id: str,
    operator: str,
    *,
    config: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> tuple[dict[str, Any], int]:
    cfg, err_payload, rc = _require_config(config, operator)
    if cfg is None:
        return err_payload or {"ok": False, "code": "triage_disabled"}, rc
    now_dt = now if now is not None else store.now()
    try:
        intents = load_reply_intents()
        replies = fetch.load_replies()
        existing = load_triage_records()
    except OutreachError as exc:
        return {
            "ok": False,
            "code": exc.code,
            "error": {"code": exc.code, "message": exc.message},
        }, 1
    for row in existing:
        if row.get("message_id") == message_id:
            return {
                "ok": True,
                "code": "ok",
                "data": {"record": row, "already_triaged": True, "auto_reply": False},
            }, 0
    reply = next((row for row in replies if row.get("message_id") == message_id), None)
    if reply is None:
        return {
            "ok": False,
            "code": "missing_data",
            "error": {"code": "missing_data", "message": "reply not found"},
        }, 1
    record = _triage_one(reply, intents, operator, now_dt)
    return {
        "ok": True,
        "code": "ok",
        "data": {"record": record, "already_triaged": False, "auto_reply": False},
    }, 0


def suppress_message(
    message_id: str,
    operator: str,
    *,
    config: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> tuple[dict[str, Any], int]:
    cfg, err_payload, rc = _require_config(config, operator)
    if cfg is None:
        return err_payload or {"ok": False, "code": "triage_disabled"}, rc
    now_dt = now if now is not None else store.now()
    try:
        replies = fetch.load_replies()
    except OutreachError as exc:
        return {
            "ok": False,
            "code": exc.code,
            "error": {"code": exc.code, "message": exc.message},
        }, 1
    reply = next((row for row in replies if row.get("message_id") == message_id), None)
    if reply is None:
        return {
            "ok": False,
            "code": "missing_data",
            "error": {"code": "missing_data", "message": "reply not found"},
        }, 1
    email = str(
        reply.get("from_email") or ""
    ).strip().lower() or _contact_email_for_reply(reply)
    if not email:
        return {
            "ok": False,
            "code": "missing_data",
            "error": {"code": "missing_data", "message": "no email to suppress"},
        }, 1
    ref, bundle_dir = _append_suppression(
        email,
        "email",
        "human_suppression",
        "sha256:" + store.sha256_text(message_id)[:16],
        operator,
        now_dt,
    )
    return {
        "ok": True,
        "code": "ok",
        "data": {
            "suppression_ref": ref,
            "suppression_evidence_dir": str(bundle_dir),
            "message_id_sha256": store.sha256_text(message_id)[:16],
        },
    }, 0


def propose_activity(
    message_id: str,
    operator: str,
    *,
    config: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> tuple[dict[str, Any], int]:
    cfg, err_payload, rc = _require_config(config, operator)
    if cfg is None:
        return err_payload or {"ok": False, "code": "triage_disabled"}, rc
    now_dt = now if now is not None else store.now()
    try:
        replies = fetch.load_replies()
        intents = load_reply_intents()
        records = load_triage_records()
    except OutreachError as exc:
        return {
            "ok": False,
            "code": exc.code,
            "error": {"code": exc.code, "message": exc.message},
        }, 1
    reply = next((row for row in replies if row.get("message_id") == message_id), None)
    if reply is None:
        return {
            "ok": False,
            "code": "missing_data",
            "error": {"code": "missing_data", "message": "reply not found"},
        }, 1
    record = next(
        (row for row in reversed(records) if row.get("message_id") == message_id), None
    )
    if record is None:
        record = _triage_one(reply, intents, operator, now_dt)
    message_hash = store.sha256_text(message_id)
    proposal_id = f"actp-{uuid.uuid4().hex[:12]}"
    note = f"Reply classified {record['classification']} — human follow-up required (message sha256:{message_hash[:12]})."
    if record.get("prompt_injection_flag"):
        note += " Prompt-injection flagged; treat reply as untrusted data."
    note = note[:MAX_NOTE]
    proposal = {
        "proposal_id": proposal_id,
        "message_id": message_id,
        "message_id_sha256": message_hash[:16],
        "contact_id": reply.get("contact_id"),
        "company_id": reply.get("company_id"),
        "deal_ref": None,
        "suggested_kind": "email",
        "note": note,
        "classification": record["classification"],
        "enum_version": record["enum_version"],
        "prompt_injection_flag": record["prompt_injection_flag"],
        "injection_markers": record["injection_markers"],
        "human_confirm_required": True,
        "created_at": store.iso_ts(now_dt),
    }
    proposals_dir = store.outreach_dir() / "proposals"
    proposals_dir.mkdir(parents=True, exist_ok=True)
    path = proposals_dir / f"activity-{proposal_id}.json"
    path.write_text(
        json.dumps(proposal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    store.append_event(
        "activity_proposed",
        ids={
            "proposal_id": proposal_id,
            "message_id_sha256": message_hash[:16],
            "classification": record["classification"],
        },
        actor=operator,
    )
    return {
        "ok": True,
        "code": "ok",
        "data": {"proposal": proposal, "path": str(path)},
    }, 0


def list_payload(operator: str = "") -> dict[str, Any]:
    try:
        replies = fetch.load_replies()
        triage = load_triage_records()
    except OutreachError as exc:
        return {
            "ok": False,
            "code": exc.code,
            "error": {"code": exc.code, "message": exc.message},
        }
    return {
        "ok": True,
        "code": "ok",
        "data": {
            "replies": len(replies),
            "triaged": len(triage),
            "triage": triage,
            "auto_reply": False,
        },
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="outreach_triage",
        description="Deterministic AXIS Outreach reply triage CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run")
    classify = sub.add_parser("classify")
    classify.add_argument("message_id")
    suppress = sub.add_parser("suppress")
    suppress.add_argument("message_id")
    propose = sub.add_parser("propose-activity")
    propose.add_argument("message_id")
    sub.add_parser("list")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    is_tty: bool | None = None,
    confirm: Callable[[], bool] | None = None,
    user: str | None = None,
) -> int:
    args = _parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.command == "list":
        print(json.dumps(list_payload(), ensure_ascii=False))
        return 0
    tty = sys.stdin.isatty() if is_tty is None else bool(is_tty)
    if not tty:
        print(
            json.dumps(
                {
                    "ok": False,
                    "code": "human_required",
                    "error": {
                        "code": "human_required",
                        "message": "triage commands require an interactive TTY (no --yes/env bypass)",
                    },
                },
                ensure_ascii=False,
            )
        )
        return 2
    try:
        from .send import _os_user

        handle = (user if user is not None else _os_user()).strip()
    except Exception:
        handle = (user or "").strip()
    if args.command == "run":
        payload, code = run_triage(handle)
        print(json.dumps(payload, ensure_ascii=False))
        return code
    if args.command == "classify":
        payload, code = classify_message(args.message_id, handle)
        print(json.dumps(payload, ensure_ascii=False))
        return code
    if args.command == "suppress":
        if confirm is not None:
            proceed = bool(confirm())
        else:
            try:
                answer = input("Type y to confirm suppression: ").strip().lower()
            except EOFError:
                answer = ""
            proceed = answer in ("y", "yes")
        if not proceed:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "code": "cancelled",
                        "error": {
                            "code": "cancelled",
                            "message": "human did not confirm",
                        },
                    },
                    ensure_ascii=False,
                )
            )
            return 1
        payload, code = suppress_message(args.message_id, handle)
        print(json.dumps(payload, ensure_ascii=False))
        return code
    if args.command == "propose-activity":
        payload, code = propose_activity(args.message_id, handle)
        print(json.dumps(payload, ensure_ascii=False))
        return code
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
