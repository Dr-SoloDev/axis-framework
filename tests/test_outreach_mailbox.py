"""Mailbox adapter boundary tests (none/fake, credentials, no network in tests)."""

from __future__ import annotations

import json
import os
import socket
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import configure_phase2, make_env  # noqa: E402

from axis_mcp.outreach import mailbox  # noqa: E402
from axis_mcp.outreach.mailbox import (  # noqa: E402
    FakeAdapter,
    NoneAdapter,
    OutboundMessage,
    get_adapter,
    load_mailbox_credentials,
)
from axis_mcp.outreach.store import OutreachError  # noqa: E402


def _msg() -> OutboundMessage:
    return OutboundMessage(
        approval_id="apr-001",
        draft_id="draft-001",
        idempotency_key="k" * 64,
        from_address="owner@axis.test",
        to_address="buyer@acme.test",
        subject="Quick idea",
        body="Hello body",
        rfc_message_id="<out-1@axis.test>",
    )


def test_fake_adapter_send_fetch_roundtrip_without_socket(tmp_path, monkeypatch):
    directory = tmp_path / "mailbox"
    directory.mkdir(parents=True, exist_ok=True)
    adapter = FakeAdapter(directory=directory)
    (directory / "inbox.jsonl").write_text(
        json.dumps({"uid": 1, "raw": "From: buyer@acme.test\nSubject: Re\n\nhello"})
        + "\n",
        encoding="utf-8",
    )
    (directory / "inbox-meta.json").write_text(json.dumps({"uidvalidity": "77"}))

    def deny_socket(*args, **kwargs):
        raise AssertionError("socket opened in fake adapter")

    monkeypatch.setattr(socket, "socket", deny_socket)
    assert adapter.preflight()["ok"] is True
    receipt = adapter.send(_msg())
    assert receipt.accepted is True and receipt.provider_message_id.startswith("fake-")
    sent = [
        json.loads(line) for line in (directory / "sent.jsonl").read_text().splitlines()
    ]
    assert sent[0]["subject"] == "Quick idea" and sent[0]["body"] == "Hello body"
    page = adapter.fetch(None, 10)
    assert page.uidvalidity == "77"
    assert len(page.messages) == 1 and page.next_cursor == "1"
    assert b"hello" in page.messages[0].raw
    assert adapter.fetch("1", 10).messages == []


def test_fake_adapter_failure_and_timeout_modes(tmp_path):
    directory = tmp_path / "mailbox"
    adapter = FakeAdapter(directory=directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "fake-behavior.json").write_text(
        json.dumps({"send": {"mode": "fail", "error_code": "rejected_recipient"}})
    )
    receipt = adapter.send(_msg())
    assert receipt.accepted is False and receipt.error_code == "rejected_recipient"
    (directory / "fake-behavior.json").write_text(
        json.dumps({"send": {"mode": "timeout"}})
    )
    with pytest.raises(TimeoutError):
        adapter.send(_msg())


def test_none_adapter_refuses_and_get_adapter_none(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch, adapter="none")
    from axis_mcp.outreach import config as config_mod

    config = config_mod.load_send_config()
    adapter = get_adapter(config)
    assert isinstance(adapter, NoneAdapter)
    assert adapter.preflight()["ok"] is False
    with pytest.raises(OutreachError) as exc:
        adapter.send(_msg())
    assert exc.value.code == "adapter_disabled"
    with pytest.raises(OutreachError) as exc2:
        adapter.fetch(None, 10)
    assert exc2.value.code == "adapter_disabled"


def test_fake_adapter_selected_by_config(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch, adapter="fake")
    from axis_mcp.outreach import config as config_mod

    adapter = get_adapter(config_mod.load_send_config())
    assert isinstance(adapter, FakeAdapter)


def test_missing_credentials_and_secret_sanitization(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    for key in (
        "OUTREACH_IMAP_HOST",
        "OUTREACH_IMAP_USER",
        "OUTREACH_IMAP_PASSWORD",
        "OUTREACH_SMTP_HOST",
        "OUTREACH_SMTP_USER",
        "OUTREACH_SMTP_PASSWORD",
    ):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(OutreachError) as exc:
        load_mailbox_credentials("env")
    assert exc.value.code == "mailbox_credentials_missing"
    assert "PASSWORD" in exc.value.message  # field name only, never a value
    secret = "super-secret-password-123"
    monkeypatch.setenv("OUTREACH_IMAP_HOST", "imap.test")
    monkeypatch.setenv("OUTREACH_IMAP_USER", "owner@axis.test")
    monkeypatch.setenv("OUTREACH_IMAP_PASSWORD", secret)
    monkeypatch.setenv("OUTREACH_SMTP_HOST", "smtp.test")
    monkeypatch.setenv("OUTREACH_SMTP_USER", "owner@axis.test")
    monkeypatch.setenv("OUTREACH_SMTP_PASSWORD", secret)
    creds = load_mailbox_credentials("env")
    assert creds["OUTREACH_SMTP_PASSWORD"] == secret

    from axis_mcp.outreach import config as config_mod

    config = {
        "mailbox": {
            "adapter": "imap_smtp",
            "credential_source": "env",
            "from_address": "owner@axis.test",
        }
    }
    presence = mailbox.credential_presence(config)
    assert presence["ok"] is True and secret not in json.dumps(presence)


def test_credential_file_permissions_repo_and_valid(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    home = env.home
    path = home / ".config" / "solocorp" / "outreach" / "mailbox.env"
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(
        [
            "OUTREACH_IMAP_HOST=imap.test",
            "OUTREACH_IMAP_USER=owner@axis.test",
            "OUTREACH_IMAP_PASSWORD=secret1",
            "OUTREACH_SMTP_HOST=smtp.test",
            "OUTREACH_SMTP_USER=owner@axis.test",
            "OUTREACH_SMTP_PASSWORD=secret2",
        ]
    )
    path.write_text(content, encoding="utf-8")
    path.chmod(0o644)
    with pytest.raises(OutreachError) as exc:
        load_mailbox_credentials("file")
    assert exc.value.code == "mailbox_credentials_permissions"
    path.chmod(0o600)
    creds = load_mailbox_credentials("file")
    assert creds["OUTREACH_SMTP_PASSWORD"] == "secret2"
    # file inside outreach data dir is refused
    monkeypatch.setenv("HOME", str(env.outreach / "home"))
    bad = env.outreach / "home" / ".config" / "solocorp" / "outreach" / "mailbox.env"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_text(content, encoding="utf-8")
    bad.chmod(0o600)
    with pytest.raises(OutreachError) as exc2:
        load_mailbox_credentials("file")
    assert exc2.value.code == "mailbox_credentials_in_repo"


def test_mailbox_live_sanitize_never_leaks_secret(tmp_path, monkeypatch):
    from axis_mcp.outreach import mailbox_live

    secrets = {"OUTREACH_SMTP_PASSWORD": "top-secret-value"}
    text = mailbox_live._sanitize("login failed for password top-secret-value", secrets)
    assert "top-secret-value" not in text and "[redacted]" in text


def test_live_adapter_requires_credentials_without_network(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    for key in (
        "OUTREACH_IMAP_HOST",
        "OUTREACH_IMAP_USER",
        "OUTREACH_IMAP_PASSWORD",
        "OUTREACH_SMTP_HOST",
        "OUTREACH_SMTP_USER",
        "OUTREACH_SMTP_PASSWORD",
    ):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(OutreachError) as exc:
        mailbox.get_adapter(
            {
                "mailbox": {
                    "adapter": "imap_smtp",
                    "credential_source": "env",
                    "from_address": "owner@axis.test",
                }
            }
        )
    assert exc.value.code == "mailbox_credentials_missing"


def test_fake_send_fetch_triage_never_open_socket(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)

    def deny(*args, **kwargs):
        raise AssertionError("socket opened")

    monkeypatch.setattr(socket, "socket", deny)
    from outreach_support import seed_phase2

    seed_phase2(
        env,
        company_id="c-axis",
        company_name="AXIS",
        domain="axis.test",
        contact_id="p-self",
        email=env.from_address,
        campaign_id="camp-self",
        draft_id="draft-001",
        approval_id="apr-001",
    )
    from axis_mcp.outreach import fetch, send, triage

    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 0 and payload["ok"]
    raw = b"From: buyer@acme.test\nTo: owner@axis.test\nSubject: Re\nMessage-ID: <sock@test>\n\ninterested, let's talk"
    (env.mailbox_dir / "inbox.jsonl").write_text(
        json.dumps({"uid": 1, "raw": raw.decode("utf-8")}) + "\n", encoding="utf-8"
    )
    fetch_payload, fetch_code = fetch.pull_replies(env.operator)
    assert fetch_code == 0 and fetch_payload["data"]["imported"] == 1
    triage_payload, triage_code = triage.run_triage(env.operator)
    assert triage_code == 0 and triage_payload["data"]["triaged"] == 1


class _FakeIMAP:
    def __init__(self, single=True):
        self.single = single
        self.commands = []

    def uid(self, command, uid, spec):
        self.commands.append(spec)
        header = b"From: buyer@acme.test\r\nTo: owner@axis.test\r\nSubject: Re\r\nMessage-ID: <live@test>\r\n\r\n"
        if spec == "(BODYSTRUCTURE)":
            if self.single:
                body = '("TEXT" "PLAIN" ("CHARSET" "UTF-8") NIL NIL "7BIT" 11 1 NIL NIL NIL NIL)'
            else:
                body = (
                    '(("TEXT" "PLAIN" ("CHARSET" "UTF-8") NIL NIL "7BIT" 11 1 NIL NIL NIL NIL)'
                    '("APPLICATION" "PDF" ("NAME" "secret.pdf") NIL NIL "BASE64" 100 NIL'
                    ' ("ATTACHMENT" ("FILENAME" "secret.pdf")) NIL NIL) "MIXED")'
                )
            return "OK", [f"1 (BODYSTRUCTURE {body})".encode("utf-8")]
        if spec == "(BODY.PEEK[HEADER])":
            return "OK", [(b"1 (BODY[HEADER])", header)]
        if spec == "(BODY.PEEK[TEXT])":
            return "OK", [(b"1 (BODY[TEXT])", b"Hello from a live single-part text reply")]
        if spec == "(BODY.PEEK[1.MIME])":
            return "OK", [(b"1", b"Content-Type: text/plain; charset=\"utf-8\"\r\n")]
        if spec == "(BODY.PEEK[1])":
            return "OK", [(b"1", b"Hello from a multipart text part")]
        if spec == "(BODY.PEEK[2])" or spec == "(BODY.PEEK[2.MIME])":
            raise AssertionError("attachment part must never be fetched")
        return "OK", []


def test_live_fetch_single_part_uses_headers_and_text_not_full_body():
    from axis_mcp.outreach import mailbox_live, fetch as fetch_mod

    client = _FakeIMAP(single=True)
    raw = mailbox_live.fetch_message_raw_without_attachments(client, b"1")
    assert raw is not None
    assert all("BODY.PEEK[]" not in cmd for cmd in client.commands)
    assert "(BODY.PEEK[HEADER])" in client.commands
    assert "(BODY.PEEK[TEXT])" in client.commands
    sanitized = fetch_mod.sanitize_message(raw, 1, fetch_mod.store.now())
    assert "Hello from a live single-part text reply" in sanitized["text"]


def test_live_fetch_multipart_skips_attachment_section_and_bytes():
    from axis_mcp.outreach import mailbox_live, fetch as fetch_mod

    client = _FakeIMAP(single=False)
    raw = mailbox_live.fetch_message_raw_without_attachments(client, b"1")
    assert raw is not None
    assert all("BODY.PEEK[]" not in cmd for cmd in client.commands)
    assert not any("[2]" in cmd or "[2.MIME]" in cmd for cmd in client.commands)
    assert b"secret.pdf" not in raw
    sanitized = fetch_mod.sanitize_message(raw, 1, fetch_mod.store.now())
    assert "Hello from a multipart text part" in sanitized["text"]
    source = Path(mailbox_live.__file__).read_text(encoding="utf-8")
    assert "BODY.PEEK[]" not in source
