"""Phase 2 reply fetch/ingest tests (R1-R10 fetch side, fake mailbox, no auto-reply)."""

from __future__ import annotations

import base64
import json
import sys
from email.message import EmailMessage
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import configure_phase2, make_env, seed_phase2  # noqa: E402

from axis_mcp.outreach import config as config_mod, fetch, send, store  # noqa: E402


def _raw_email(
    *,
    message_id="<m1@test>",
    sender="buyer@acme.test",
    subject="Re: Quick idea for Acme",
    body="Interested, let's talk.",
    date="Mon, 21 Dec 2026 03:05:00 +0000",
    in_reply_to=None,
    references=None,
    html_body=None,
    attachment=None,
    headers=None,
) -> bytes:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = "owner@axis.test"
    msg["Subject"] = subject
    msg["Date"] = date
    if message_id is not None:
        msg["Message-ID"] = message_id
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
    if references:
        msg["References"] = references
    for key, value in (headers or {}).items():
        msg[key] = value
    if html_body is not None:
        msg.set_content(html_body, subtype="html")
    else:
        msg.set_content(body)
    if attachment is not None:
        msg.add_attachment(
            attachment,
            maintype="application",
            subtype="octet-stream",
            filename="file.bin",
        )
    return msg.as_bytes()


def _write_inbox(
    env, messages: list[tuple[int, bytes]], uidvalidity: str = "1"
) -> None:
    env.mailbox_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps({"uid": uid, "raw": raw.decode("utf-8")}) for uid, raw in messages
    ]
    (env.mailbox_dir / "inbox.jsonl").write_text(
        "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8"
    )
    (env.mailbox_dir / "inbox-meta.json").write_text(
        json.dumps({"uidvalidity": uidvalidity}), encoding="utf-8"
    )


def _replies(env) -> list[dict]:
    path = env.outreach / "inbox" / "replies.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_pull_stores_sanitized_reply_advances_cursor_and_dedupes(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    body = (
        "New reply text\n\n"
        "On Mon, 21 Dec 2026 at 10:00, Owner <owner@axis.test> wrote:\n"
        "> quoted history\n"
        "-- \n"
        "Signature line\n"
    )
    raw = _raw_email(body=body)
    _write_inbox(env, [(1, raw)], uidvalidity="77")
    payload, code = fetch.pull_replies(env.operator, limit=10)
    assert code == 0 and payload["ok"], payload
    data = payload["data"]
    assert data["imported"] == 1 and data["duplicates"] == 0
    assert data["cursor"]["uidvalidity"] == "77" and data["cursor"]["last_uid"] == "1"
    rows = _replies(env)
    assert len(rows) == 1
    row = rows[0]
    assert row["message_id"] == "<m1@test>" and row["synthetic_id"] is False
    assert row["subject"] == "Re: Quick idea for Acme"
    assert "New reply text" in row["text"]
    assert "quoted history" not in row["text"]
    assert "Signature line" not in row["text"]
    assert row["quoted_stripped"] is True
    assert row["raw_sha256"] == store.sha256_bytes(raw)
    assert row["text_sha256"] == store.sha256_text(row["text"])
    assert row["unmatched"] is True and row["matched_send_id"] is None
    # raw bytes/html not stored; only sanitized text
    stored_file = (env.outreach / "inbox" / "replies.jsonl").read_text()
    assert "On Mon, 21 Dec 2026" not in stored_file
    # re-pull dedupes by Message-ID (force re-scan by resetting cursor)
    fetch.sync_state_path().unlink()
    payload2, code2 = fetch.pull_replies(env.operator, limit=10)
    assert (
        code2 == 0
        and payload2["data"]["imported"] == 0
        and payload2["data"]["duplicates"] == 1
    )


def test_html_only_mail_is_converted_and_script_stripped(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    raw = _raw_email(
        message_id="<html@test>",
        html_body="<html><head><style>.x{}</style></head><body><script>alert(1)</script><p>Hello <b>Thai</b> สนใจครับ</p></body></html>",
    )
    _write_inbox(env, [(1, raw)])
    payload, code = fetch.pull_replies(env.operator)
    assert code == 0 and payload["data"]["imported"] == 1
    row = _replies(env)[0]
    assert "Hello Thai สนใจครับ" in row["text"]
    assert "alert(1)" not in row["text"] and "<b>" not in row["text"]


def test_attachment_bytes_never_stored_and_counted(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    raw = _raw_email(body="Please see attached", attachment=b"ATTACHMENT_SECRET_BYTES")
    _write_inbox(env, [(1, raw)])
    payload, code = fetch.pull_replies(env.operator)
    assert code == 0
    row = _replies(env)[0]
    assert row["attachments_ignored"] == 1
    assert (
        "ATTACHMENT_SECRET_BYTES"
        not in (env.outreach / "inbox" / "replies.jsonl").read_text()
    )
    assert row["raw_sha256"] == store.sha256_bytes(raw)


def test_thread_correlation_in_reply_to_and_references(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    send_row = {
        "ts": "2026-12-21T03:00:00+00:00",
        "send_id": "snd-1",
        "event": "send_accepted",
        "state": "sent",
        "approval_id": "apr-001",
        "draft_id": "draft-001",
        "campaign_id": "camp-001",
        "draft_sha256": "0" * 64,
        "rfc_message_id": "<out-1@axis.test>",
        "provider_message_id": "prov-1",
    }
    (env.outreach / "sends.jsonl").write_text(
        json.dumps(send_row) + "\n", encoding="utf-8"
    )
    raw1 = _raw_email(message_id="<m1@test>", in_reply_to="<out-1@axis.test>")
    raw2 = _raw_email(message_id="<m2@test>", references="<other@x> <out-1@axis.test>")
    raw3 = _raw_email(message_id="<m3@test>")
    _write_inbox(env, [(1, raw1), (2, raw2), (3, raw3)])
    payload, code = fetch.pull_replies(env.operator)
    assert code == 0 and payload["data"]["imported"] == 3
    rows = {row["message_id"]: row for row in _replies(env)}
    assert rows["<m1@test>"]["matched_send_id"] == "snd-1"
    assert rows["<m1@test>"]["contact_id"] == "p-buyer"
    assert rows["<m1@test>"]["campaign_id"] == "camp-001"
    assert rows["<m1@test>"]["company_id"] == "c-acme"
    assert rows["<m2@test>"]["matched_send_id"] == "snd-1"
    assert rows["<m3@test>"]["matched_send_id"] is None
    assert (
        rows["<m3@test>"]["contact_id"] is None
        and rows["<m3@test>"]["unmatched"] is True
    )


def test_missing_message_id_synthesizes_sha256_and_dedupes(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    raw = _raw_email(message_id=None, body="hello without id")
    _write_inbox(env, [(1, raw)])
    payload, code = fetch.pull_replies(env.operator)
    assert code == 0 and payload["data"]["imported"] == 1
    row = _replies(env)[0]
    assert row["synthetic_id"] is True
    assert row["message_id"].startswith("sha256:")
    _write_inbox(env, [(1, raw), (2, raw)])
    payload2, _ = fetch.pull_replies(env.operator)
    assert payload2["data"]["imported"] == 0 and payload2["data"]["duplicates"] == 1


def test_uidvalidity_change_and_cursor_invalid_then_reset_cursor(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _write_inbox(env, [(1, _raw_email(message_id="<m1@test>"))], uidvalidity="1")
    assert fetch.pull_replies(env.operator)[1] == 0
    _write_inbox(
        env,
        [
            (1, _raw_email(message_id="<m1@test>")),
            (2, _raw_email(message_id="<m2@test>", body="second")),
        ],
        uidvalidity="2",
    )
    payload, code = fetch.pull_replies(env.operator)
    assert code == 1 and payload["code"] == "cursor_invalid"
    assert len(_replies(env)) == 1
    rc = fetch.main(
        ["reset-cursor"], is_tty=True, confirm=lambda: True, user=env.operator
    )
    assert rc == 0
    assert not fetch.sync_state_path().exists()
    payload2, code2 = fetch.pull_replies(env.operator)
    assert code2 == 0 and payload2["data"]["imported"] == 1
    assert len(_replies(env)) == 2
    # corrupt sync state is fail-closed too
    fetch.sync_state_path().write_text("{broken", encoding="utf-8")
    payload3, code3 = fetch.pull_replies(env.operator)
    assert code3 == 1 and payload3["code"] == "cursor_invalid"


def test_long_reply_truncated_to_4000(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    raw = _raw_email(message_id="<long@test>", body="x" * 5000)
    _write_inbox(env, [(1, raw)])
    assert fetch.pull_replies(env.operator)[1] == 0
    row = _replies(env)[0]
    assert len(row["text"]) == 4000 and row["truncated"] is True


def test_bounce_dsn_detected_as_hard_bounce(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    raw = (
        "From: MAILER-DAEMON@axis.test\n"
        "To: owner@axis.test\n"
        "Subject: Delivery Status Notification (Failure)\n"
        "Message-ID: <dsn@test>\n"
        "Date: Mon, 21 Dec 2026 03:10:00 +0000\n"
        'Content-Type: multipart/report; report-type=delivery-status; boundary="BOUND"\n'
        "\n"
        "--BOUND\n"
        "Content-Type: text/plain\n"
        "\n"
        "Delivery failed.\n"
        "Final-Recipient: rfc822; failed@acme.test\n"
        "Status: 5.1.1\n"
        "--BOUND--\n"
    ).encode("utf-8")
    _write_inbox(env, [(1, raw)])
    assert fetch.pull_replies(env.operator)[1] == 0
    row = _replies(env)[0]
    assert row["kind"] == "bounce" and row["bounce_type"] == "hard"
    assert row["bounce_recipient"] == "failed@acme.test"


def test_auto_reply_detected(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    raw = _raw_email(
        message_id="<ooo@test>",
        subject="Automatic reply: Out of office",
        body="I am out of office until next week.",
        headers={"Auto-Submitted": "auto-replied"},
    )
    _write_inbox(env, [(1, raw)])
    assert fetch.pull_replies(env.operator)[1] == 0
    row = _replies(env)[0]
    assert row["kind"] == "auto_reply"


def test_pull_refusals_flags_gates_kill_switch_tty_operator(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch, receive_enabled=False)
    payload, code = fetch.pull_replies(env.operator)
    assert code == 1 and payload["code"] == "receive_disabled"
    (env.outreach / "send-config.json").unlink()
    payload2, code2 = fetch.pull_replies(env.operator)
    assert code2 == 1 and payload2["code"] == "receive_disabled"

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    env2.phase2_refs["legal"].unlink()
    payload3, code3 = fetch.pull_replies(env2.operator)
    assert code3 == 1 and payload3["code"] == "gate_g1_legal_counsel"

    env3 = make_env(tmp_path / "c", monkeypatch)
    configure_phase2(env3, monkeypatch)
    config_mod.kill_switch_path().write_text("stop\n", encoding="utf-8")
    payload4, code4 = fetch.pull_replies(env3.operator)
    assert code4 == 1 and payload4["code"] == "kill_switch_engaged"

    env4 = make_env(tmp_path / "d", monkeypatch)
    configure_phase2(env4, monkeypatch, adapter="none")
    assert fetch.main(["pull"], is_tty=False, user=env4.operator) == 2
    payload5, code5 = fetch.pull_replies("intruder")
    assert code5 == 1 and payload5["code"] == "operator_not_allowed"
    payload6, code6 = fetch.pull_replies(env4.operator)
    assert code6 == 1 and payload6["code"] == "adapter_disabled"


def test_rfc3464_dsn_without_text_part_extracts_recipient_and_suppresses(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    raw = (
        "From: MAILER-DAEMON@axis.test\r\n"
        "To: owner@axis.test\r\n"
        "Subject: Delivery Status Notification (Failure)\r\n"
        "Message-ID: <rfc3464@test>\r\n"
        "Date: Mon, 21 Dec 2026 03:10:00 +0000\r\n"
        "MIME-Version: 1.0\r\n"
        'Content-Type: multipart/report; report-type=delivery-status; boundary="BOUND"\r\n'
        "\r\n"
        "--BOUND\r\n"
        "Content-Type: message/delivery-status\r\n"
        "\r\n"
        "Reporting-MTA: dns; axis.test\r\n"
        "\r\n"
        "Final-Recipient: rfc822; gone@acme.test\r\n"
        "Action: failed\r\n"
        "Status: 5.1.1\r\n"
        "--BOUND--\r\n"
    ).encode("utf-8")
    _write_inbox(env, [(1, raw)])
    payload, code = fetch.pull_replies(env.operator)
    assert code == 0 and payload["data"]["imported"] == 1
    row = _replies(env)[0]
    assert row["kind"] == "bounce"
    assert row["bounce_type"] == "hard"
    assert row["bounce_recipient"] == "gone@acme.test"
    # uncorrelated DSN -> deterministic triage still suppresses the recipient
    from axis_mcp.outreach import triage

    triage_payload, triage_code = triage.run_triage(env.operator)
    assert triage_code == 0 and triage_payload["ok"], triage_payload
    entries = json.loads((env.outreach / "suppressions.json").read_text())["entries"]
    assert any(
        entry["value"] == "gone@acme.test"
        and entry["reason"] == "hard_bounce"
        for entry in entries
    )
