"""Phase 2 explicit reply pull + immutable sanitized store (no auto-reply).

``scripts/outreach_fetch.py pull`` is human-triggered only (TTY + operator),
read-only mailbox access, attachments never stored, sanitized plain text
capped at 4000 chars, append-only replies + dedupe by Message-ID, cursor with
UIDVALIDITY guard.  No network in tests (fake adapter); live adapter lazy.
"""

from __future__ import annotations

import argparse
import email
import hashlib
import json
import os
import re
import sys
import unicodedata
from email.parser import BytesParser
from email.policy import default as email_policy_default
from email.utils import parseaddr, parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable

from . import config as config_module, gates, mailbox, store
from .store import OutreachError

MAX_REPLY_TEXT = 4000
GENESIS_CURSOR_HASH = store.sha256_text("none")


def inbox_dir() -> Path:
    return store.outreach_dir() / "inbox"


def replies_path() -> Path:
    return inbox_dir() / "replies.jsonl"


def sync_state_path() -> Path:
    return inbox_dir() / "sync-state.json"


class _HtmlToText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in ("br", "p", "div", "li", "tr"):
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        elif tag in ("p", "div", "li", "tr"):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)

    def text(self) -> str:
        return "".join(self.parts)


def html_to_text(html: str) -> str:
    parser = _HtmlToText()
    parser.feed(html)
    parser.close()
    return parser.text()


def _clean_sanitized(text: str) -> tuple[str, bool]:
    text = unicodedata.normalize("NFKC", text or "")
    lines = text.splitlines()
    kept: list[str] = []
    quoted = False
    quote_header_re = re.compile(r"^(?:On .+wrote:|เมื่อ .+เขียน:)\s*$", re.IGNORECASE)
    for line in lines:
        stripped = line.strip()
        if quote_header_re.match(stripped):
            quoted = True
            break
        if stripped.startswith(">"):
            quoted = True
            continue
        if stripped in ("--", "-- ", "—"):
            break
        kept.append(line)
    cleaned = re.sub(r"\s+", " ", "\n".join(kept)).strip()
    if len(cleaned) > MAX_REPLY_TEXT:
        return cleaned[:MAX_REPLY_TEXT], True
    return cleaned, False


def _part_text(part) -> str:
    try:
        content = part.get_content()
        if isinstance(content, str):
            return content
        if isinstance(content, (bytes, bytearray)):
            charset = part.get_content_charset() or "utf-8"
            return bytes(content).decode(charset, errors="replace")
    except Exception:
        payload = part.get_payload(decode=True)
        if isinstance(payload, (bytes, bytearray)):
            charset = part.get_content_charset() or "utf-8"
            return bytes(payload).decode(charset, errors="replace")
        if isinstance(part.get_payload(), str):
            return part.get_payload()
    return ""


def _extract_body(msg) -> dict[str, Any]:
    plain: list[str] = []
    html: list[str] = []
    dsn: list[str] = []
    attachments = 0

    def walk(part) -> None:
        nonlocal attachments
        ctype = part.get_content_type()
        # RFC 3464 DSN parts are themselves multipart in Python's email model
        # (they contain per-recipient field groups). Collect them before the
        # generic multipart recursion so Final-Recipient/Action/Status survive.
        if ctype in ("message/delivery-status", "text/rfc822-headers"):
            try:
                dsn.append(part.as_string())
            except Exception:
                dsn.append(_part_text(part))
            return
        if part.is_multipart():
            for child in part.iter_parts():
                walk(child)
            return
        disposition = part.get_content_disposition()
        filename = part.get_filename()
        if disposition == "attachment" or filename:
            attachments += 1
            return
        if ctype == "text/plain":
            plain.append(_part_text(part))
        elif ctype == "text/html":
            html.append(_part_text(part))
        elif ctype == "message/rfc822":
            attachments += 1

    walk(msg)
    raw_text = (
        "\n".join(plain) if plain else html_to_text("\n".join(html)) if html else ""
    )
    cleaned, truncated = _clean_sanitized(raw_text)
    return {
        "text": cleaned,
        "truncated": truncated,
        "attachments_ignored": attachments,
        "quoted_stripped": cleaned != re.sub(r"\s+", " ", raw_text).strip(),
        "dsn_text": "\n".join(dsn),
    }


def _parse_references(value: str | None) -> list[str]:
    if not value:
        return []
    ids = re.findall(r"<[^>]+>", value)
    if ids:
        return [item.strip() for item in ids]
    return [part.strip() for part in value.split() if part.strip()]


def _iso_from_date(value: str | None, fallback: Any) -> str:
    if value:
        try:
            parsed = parsedate_to_datetime(value)
            if parsed is not None:
                if parsed.tzinfo is None:
                    from datetime import timezone

                    parsed = parsed.replace(tzinfo=timezone.utc)
                return store.iso_ts(parsed)
        except (TypeError, ValueError):
            pass
    return store.iso_ts(fallback)


def sanitize_message(raw: bytes, uid: int | str, fetched_at: Any) -> dict[str, Any]:
    raw_sha = store.sha256_bytes(raw)
    message = BytesParser(policy=email_policy_default).parsebytes(raw)
    raw_message_id = (
        message.get("Message-ID") or message.get("Message-Id") or ""
    ).strip()
    synthetic = not bool(raw_message_id)
    message_id = raw_message_id or f"sha256:{raw_sha}"
    from_name, from_email = parseaddr(str(message.get("From", "")))
    subject = str(message.get("Subject", "")).strip()
    in_reply_to = (message.get("In-Reply-To") or "").strip()
    references = _parse_references(message.get("References"))
    body = _extract_body(message)
    text = body["text"]
    auto_submitted = str(message.get("Auto-Submitted", "")).lower()
    ctype = str(message.get("Content-Type", "")).lower()
    from_lower = from_email.lower()
    subject_lower = subject.lower()
    dsn_text = (body["dsn_text"] + "\n" + text).lower()
    bounce_signal = (
        "multipart/report" in ctype
        or from_lower.startswith("mailer-daemon")
        or from_lower.startswith("postmaster")
        or any(
            marker in subject_lower
            for marker in (
                "delivery status notification",
                "undeliverable",
                "returned mail",
                "delivery failed",
                "failure notice",
            )
        )
    )
    auto_reply = "auto-replied" in auto_submitted or any(
        marker in subject_lower
        for marker in ("out of office", "auto reply", "auto-reply", "automatic reply")
    )
    kind = "bounce" if bounce_signal else "auto_reply" if auto_reply else "reply"
    bounce_type = None
    bounce_recipient = None
    if kind == "bounce":
        hard = bool(
            re.search(r"(?:status:\s*)?5\.\d+\.\d+", dsn_text)
            or "action: failed" in dsn_text
            or "permanent" in dsn_text
            or "user unknown" in dsn_text
            or "no such user" in dsn_text
        )
        soft = bool(
            re.search(r"(?:status:\s*)?4\.\d+\.\d+", dsn_text)
            or "delayed" in dsn_text
            or "temporary" in dsn_text
            or "try again" in dsn_text
        )
        bounce_type = "hard" if hard or not soft else "soft"
        recipient_match = re.search(
            r"(?:Final-Recipient|Original-Recipient|X-Failed-Recipients):[^;\n]*;\s*<?([^\s>]+@[^\s>]+)",
            body["dsn_text"] + "\n" + text,
            re.IGNORECASE,
        )
        if recipient_match:
            bounce_recipient = recipient_match.group(1).lower()
        else:
            for candidate in re.findall(
                r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                body["dsn_text"] + "\n" + text,
            ):
                lowered = candidate.lower()
                if not lowered.startswith(("mailer-daemon", "postmaster")):
                    bounce_recipient = lowered
                    break
    return {
        "message_id": message_id,
        "synthetic_id": synthetic,
        "received_at": _iso_from_date(message.get("Date"), fetched_at),
        "fetched_at": store.iso_ts(fetched_at),
        "from_email": from_email.lower(),
        "from_display": from_name,
        "subject": subject,
        "text": text,
        "text_sha256": store.sha256_text(text),
        "raw_sha256": raw_sha,
        "truncated": body["truncated"],
        "quoted_stripped": body["quoted_stripped"],
        "attachments_ignored": body["attachments_ignored"],
        "in_reply_to": in_reply_to,
        "references": references,
        "kind": kind,
        "bounce_type": bounce_type,
        "bounce_recipient": bounce_recipient,
        "src_folder": "INBOX",
        "src_uid": uid,
    }


def _send_index(sends_rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for row in sends_rows:
        if row.get("event") != "send_accepted":
            continue
        info = {
            "send_id": row.get("send_id"),
            "approval_id": row.get("approval_id"),
            "draft_id": row.get("draft_id"),
            "campaign_id": row.get("campaign_id"),
        }
        for key in ("rfc_message_id", "provider_message_id"):
            value = row.get(key)
            if isinstance(value, str) and value:
                index[value] = info
    return index


def _correlate(
    reply: dict[str, Any],
    send_index: dict[str, dict[str, Any]],
    outbox: dict[str, Any],
    contacts: dict[str, Any],
) -> dict[str, Any]:
    match = None
    if reply.get("in_reply_to") and reply["in_reply_to"] in send_index:
        match = send_index[reply["in_reply_to"]]
    if match is None:
        for ref in reversed(reply.get("references") or []):
            if ref in send_index:
                match = send_index[ref]
                break
    if match is None:
        return {
            "matched_send_id": None,
            "campaign_id": None,
            "contact_id": None,
            "company_id": None,
            "thread_key": None,
            "unmatched": True,
        }
    draft = (
        outbox["by_id"].get(match.get("draft_id")) if match.get("draft_id") else None
    )
    contact = contacts["by_id"].get(draft["contact_id"]) if draft else None
    thread_key = reply.get("in_reply_to") or (reply.get("references") or [None])[0]
    return {
        "matched_send_id": match.get("send_id"),
        "campaign_id": draft["campaign_id"] if draft else match.get("campaign_id"),
        "contact_id": draft["contact_id"] if draft else None,
        "company_id": contact["company_id"] if contact else None,
        "thread_key": thread_key or reply.get("message_id"),
        "unmatched": False,
    }


def load_replies() -> list[dict[str, Any]]:
    path = replies_path()
    if not path.is_file():
        return []
    rows, problems = store.read_jsonl(path)
    if problems:
        raise OutreachError("invalid_data", "inbox/replies.jsonl has invalid rows")
    return [item["row"] for item in rows]


def load_sync_state() -> dict[str, Any] | None:
    path = sync_state_path()
    if not path.is_file():
        return None
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OutreachError(
            "cursor_invalid", "inbox/sync-state.json unreadable"
        ) from exc
    if not isinstance(document, dict):
        raise OutreachError("cursor_invalid", "inbox/sync-state.json is not an object")
    return document


def _write_sync_state(page, now_dt, adapter_name: str) -> dict[str, Any]:
    uidvalidity = page.uidvalidity
    last_uid = page.next_cursor or "0"
    state = {
        "adapter": adapter_name,
        "folder": "INBOX",
        "uidvalidity": uidvalidity,
        "last_uid": str(last_uid),
        "updated_at": store.iso_ts(now_dt),
        "cursor_hash": store.sha256_text(f"{uidvalidity}:{last_uid}")[:16],
    }
    path = sync_state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    os.replace(tmp, path)
    return state


def _receive_preflight(
    operator: str, config: dict[str, Any], now_dt
) -> tuple[str | None, str]:
    if config["phase2"].get("receive_enabled") is not True:
        return "receive_disabled", "phase2.receive_enabled is not true"
    if config_module.kill_switch_engaged(config):
        return "kill_switch_engaged", "kill switch is engaged"
    if not operator or operator not in (
        config["phase2"].get("allowed_operators") or []
    ):
        return "operator_not_allowed", "operator is not in allowed_operators"
    if config["mailbox"].get("adapter") == "none":
        return "adapter_disabled", "mailbox.adapter is none"
    if (
        config["mailbox"].get("adapter") == "imap_smtp"
        and os.environ.get("SOLOCORP_OUTREACH_LIVE") != "1"
    ):
        return "live_disabled", "live mailbox requires SOLOCORP_OUTREACH_LIVE=1"
    gate_rows = gates.evaluate_gates(config)
    gate_code = gates.first_failure(gate_rows, ("G1", "G3", "G4", "G7"))
    if gate_code:
        return gate_code, "receive enablement gate failed"
    return None, ""


def pull_replies(
    operator: str,
    *,
    limit: int = 50,
    now: Any = None,
    config: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], int]:
    now_dt = now if now is not None else store.now()
    if config is None:
        config, err = config_module.load_send_config_state()
        if config is None:
            return {
                "ok": False,
                "code": "receive_disabled",
                "error": {
                    "code": "receive_disabled",
                    "message": f"send-config.json unavailable ({err})",
                },
            }, 1
    code, msg = _receive_preflight(operator, config, now_dt)
    if code:
        return {"ok": False, "code": code, "error": {"code": code, "message": msg}}, 1
    if not isinstance(limit, int) or limit < 1 or limit > 500:
        return {
            "ok": False,
            "code": "invalid_data",
            "error": {"code": "invalid_data", "message": "limit must be 1..500"},
        }, 1
    adapter = mailbox.get_adapter(config)
    pre = adapter.preflight()
    if not pre.get("ok"):
        code = str(pre.get("code") or pre.get("detail") or "adapter_disabled")
        if code not in ("adapter_disabled", "connection_failed", "auth_failed"):
            code = "adapter_disabled"
        return {
            "ok": False,
            "code": code,
            "error": {"code": code, "message": "mailbox preflight failed"},
        }, 1

    try:
        state = load_sync_state()
        existing = load_replies()
        sends_rows: list[dict[str, Any]] = []
        sends_path = store.outreach_dir() / "sends.jsonl"
        if sends_path.is_file():
            raw_rows, problems = store.read_jsonl(sends_path)
            if problems:
                raise OutreachError("invalid_data", "sends.jsonl has invalid rows")
            sends_rows = [item["row"] for item in raw_rows]
        try:
            outbox = store.load_outbox()
        except OutreachError as exc:
            if exc.code != "missing_data":
                raise
            outbox = {"by_id": {}, "superseded": set(), "items": [], "invalid": []}
        try:
            companies = store.load_companies()
            contacts = store.load_contacts(companies["by_id"])
        except OutreachError as exc:
            if exc.code != "missing_data":
                raise
            contacts = {"by_id": {}, "items": [], "invalid": []}
    except OutreachError as exc:
        return {
            "ok": False,
            "code": exc.code,
            "error": {"code": exc.code, "message": exc.message},
        }, 1

    cursor = None
    if state is not None:
        stored_validity = state.get("uidvalidity")
        cursor = str(state.get("last_uid") or "0")
        if state.get("folder") not in (None, "INBOX"):
            return {
                "ok": False,
                "code": "cursor_invalid",
                "error": {
                    "code": "cursor_invalid",
                    "message": "cursor folder is not INBOX",
                },
            }, 1
    else:
        stored_validity = None
    try:
        page = adapter.fetch(cursor, limit)
    except OutreachError as exc:
        return {
            "ok": False,
            "code": exc.code,
            "error": {"code": exc.code, "message": exc.message},
        }, 1
    except Exception as exc:  # live/network sanitized
        return {
            "ok": False,
            "code": "connection_failed",
            "error": {"code": "connection_failed", "message": type(exc).__name__},
        }, 1

    if (
        state is not None
        and stored_validity is not None
        and page.uidvalidity is not None
        and str(page.uidvalidity) != str(stored_validity)
    ):
        return {
            "ok": False,
            "code": "cursor_invalid",
            "error": {
                "code": "cursor_invalid",
                "message": "UIDVALIDITY changed; human reset-cursor required",
            },
        }, 1

    existing_ids = {str(row.get("message_id")) for row in existing}
    send_index = _send_index(sends_rows)
    imported = 0
    duplicates = 0
    matched = 0
    replies_path().parent.mkdir(parents=True, exist_ok=True)
    for fetched in page.messages:
        reply = sanitize_message(fetched.raw, fetched.uid, now_dt)
        message_id = reply["message_id"]
        if message_id in existing_ids:
            duplicates += 1
            continue
        existing_ids.add(message_id)
        correlated = _correlate(reply, send_index, outbox, contacts)
        row = {
            "message_id": message_id,
            "synthetic_id": reply["synthetic_id"],
            "received_at": reply["received_at"],
            "fetched_at": reply["fetched_at"],
            "from_email": reply["from_email"],
            "from_display": reply["from_display"],
            "contact_id": correlated["contact_id"],
            "company_id": correlated["company_id"],
            "matched_send_id": correlated["matched_send_id"],
            "campaign_id": correlated["campaign_id"],
            "thread_key": correlated["thread_key"],
            "unmatched": correlated["unmatched"],
            "in_reply_to": reply["in_reply_to"],
            "references": reply["references"],
            "subject": reply["subject"],
            "text": reply["text"],
            "text_sha256": reply["text_sha256"],
            "raw_sha256": reply["raw_sha256"],
            "truncated": reply["truncated"],
            "quoted_stripped": reply["quoted_stripped"],
            "attachments_ignored": reply["attachments_ignored"],
            "kind": reply["kind"],
            "bounce_type": reply["bounce_type"],
            "bounce_recipient": reply["bounce_recipient"],
            "src_folder": reply["src_folder"],
            "src_uid": reply["src_uid"],
        }
        store.append_jsonl(replies_path(), row)
        store.append_event(
            "reply_imported",
            ids={
                "message_id_sha256": store.sha256_text(message_id)[:16],
                "kind": row["kind"],
                "matched": not row["unmatched"],
            },
            actor=operator,
        )
        imported += 1
        if not row["unmatched"]:
            matched += 1
    new_state = _write_sync_state(page, now_dt, adapter.name)
    return {
        "ok": True,
        "code": "ok",
        "data": {
            "imported": imported,
            "duplicates": duplicates,
            "matched": matched,
            "unmatched": imported - matched,
            "cursor": new_state,
            "gates_ok": True,
            "auto_reply": False,
        },
    }, 0


def reset_cursor(
    operator: str, *, config: dict[str, Any] | None = None
) -> tuple[dict[str, Any], int]:
    if config is None:
        config, err = config_module.load_send_config_state()
        if config is None:
            return {
                "ok": False,
                "code": "receive_disabled",
                "error": {
                    "code": "receive_disabled",
                    "message": f"send-config.json unavailable ({err})",
                },
            }, 1
    if not operator or operator not in (
        config["phase2"].get("allowed_operators") or []
    ):
        return {
            "ok": False,
            "code": "operator_not_allowed",
            "error": {
                "code": "operator_not_allowed",
                "message": "operator not allowed",
            },
        }, 1
    path = sync_state_path()
    if path.exists():
        path.unlink()
    return {
        "ok": True,
        "code": "ok",
        "data": {"cursor": "reset", "human_confirmed": True},
    }, 0


def receive_status_payload() -> dict[str, Any]:
    config, err = config_module.load_send_config_state()
    if config is None:
        return {
            "ok": True,
            "code": "ok",
            "data": {
                "config": None,
                "config_error": err,
                "receive_enabled": False,
                "receive_gates": [],
                "receive_all_ok": False,
                "first_failure_code": "receive_disabled",
                "auto_reply": False,
            },
        }
    gate_rows = gates.evaluate_gates(config)
    summary = gates.gates_summary(config)
    req = ("G1", "G3", "G4", "G7")
    first = gates.first_failure(gate_rows, req)
    try:
        state = load_sync_state()
    except OutreachError as exc:
        state = {"error": exc.code}
    return {
        "ok": True,
        "code": "ok",
        "data": {
            "config": {
                "receive_enabled": config["phase2"]["receive_enabled"],
                "triage_enabled": config["phase2"]["triage_enabled"],
                "adapter": config["mailbox"]["adapter"],
            },
            "kill_switch_engaged": config_module.kill_switch_engaged(config),
            "receive_gates": gate_rows,
            "receive_all_ok": first is None,
            "first_failure_code": first,
            "cursor": state,
            "auto_reply": False,
        },
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="outreach_fetch", description="Human-only AXIS Outreach reply pull CLI."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    pull = sub.add_parser("pull")
    pull.add_argument("--limit", type=int, default=50)
    sub.add_parser("status")
    sub.add_parser("reset-cursor")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    is_tty: bool | None = None,
    confirm: Callable[[], bool] | None = None,
    user: str | None = None,
) -> int:
    args = _parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.command == "status":
        print(json.dumps(receive_status_payload(), ensure_ascii=False))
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
                        "message": "pull/reset-cursor require an interactive TTY",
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
    if args.command == "pull":
        payload, code = pull_replies(handle, limit=args.limit)
        print(json.dumps(payload, ensure_ascii=False))
        return code
    if confirm is not None:
        proceed = bool(confirm())
    else:
        try:
            answer = input("Type y to confirm reset cursor: ").strip().lower()
        except EOFError:
            answer = ""
        proceed = answer in ("y", "yes")
    if not proceed:
        print(
            json.dumps(
                {
                    "ok": False,
                    "code": "cancelled",
                    "error": {"code": "cancelled", "message": "human did not confirm"},
                },
                ensure_ascii=False,
            )
        )
        return 1
    payload, code = reset_cursor(handle)
    print(json.dumps(payload, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
