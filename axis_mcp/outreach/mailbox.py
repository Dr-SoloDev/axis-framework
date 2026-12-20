"""Mailbox adapter boundary — none / fake / imap_smtp (live lazily imported).

No network in default paths: ``none`` refuses everything and ``fake`` is a
local file-backed sandbox for tests.  Live imports (``smtplib`` / ``imaplib``)
live in ``mailbox_live.py`` and are imported only when an explicit live adapter
is configured; MCP module code never imports this package.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from .. import paths
from . import store
from .store import OutreachError

MAILBOX_REQUIRED_KEYS = (
    "OUTREACH_IMAP_HOST",
    "OUTREACH_IMAP_USER",
    "OUTREACH_IMAP_PASSWORD",
    "OUTREACH_SMTP_HOST",
    "OUTREACH_SMTP_USER",
    "OUTREACH_SMTP_PASSWORD",
)
MAILBOX_OPTIONAL_KEYS = ("OUTREACH_IMAP_PORT", "OUTREACH_SMTP_PORT")
DEFAULT_IMAP_PORT = 993
DEFAULT_SMTP_PORT = 465


@dataclass
class OutboundMessage:
    approval_id: str
    draft_id: str
    idempotency_key: str
    from_address: str
    to_address: str
    subject: str
    body: str
    rfc_message_id: str
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class SendReceipt:
    accepted: bool
    provider_message_id: str | None = None
    rfc_message_id: str | None = None
    error_code: str | None = None
    retryable: bool = False


@dataclass
class FetchMessage:
    uid: int | str
    raw: bytes


@dataclass
class FetchPage:
    messages: list[FetchMessage]
    next_cursor: str | None
    uidvalidity: str | None


class MailboxAdapter(Protocol):
    name: str

    def preflight(self) -> dict[str, Any]: ...
    def send(self, message: OutboundMessage) -> SendReceipt: ...
    def fetch(self, cursor: str | None, limit: int) -> FetchPage: ...


class NoneAdapter:
    name = "none"

    def preflight(self) -> dict[str, Any]:
        return {
            "ok": False,
            "code": "adapter_disabled",
            "detail": "mailbox adapter is none",
        }

    def send(self, message: OutboundMessage) -> SendReceipt:
        raise OutreachError("adapter_disabled", "mailbox adapter is none")

    def fetch(self, cursor: str | None, limit: int) -> FetchPage:
        raise OutreachError("adapter_disabled", "mailbox adapter is none")


def mailbox_state_dir() -> Path:
    override = os.environ.get("SOLOCORP_OUTREACH_MAILBOX_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    return store.outreach_dir() / "mailbox"


class FakeAdapter:
    """Local file-backed adapter for tests (no network, no credentials)."""

    name = "fake"

    def __init__(self, directory: Path | None = None) -> None:
        self.directory = directory or mailbox_state_dir()

    def _behavior(self) -> dict[str, Any]:
        path = self.directory / "fake-behavior.json"
        if not path.is_file():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, UnicodeError, json.JSONDecodeError):
            return {}

    def preflight(self) -> dict[str, Any]:
        return {
            "ok": True,
            "detail": {"adapter": "fake", "directory": str(self.directory)},
        }

    def send(self, message: OutboundMessage) -> SendReceipt:
        behavior = self._behavior().get("send", {})
        mode = (
            behavior.get("mode", "accept") if isinstance(behavior, dict) else "accept"
        )
        if mode == "fail":
            return SendReceipt(
                accepted=False,
                provider_message_id=None,
                rfc_message_id=message.rfc_message_id,
                error_code=str(behavior.get("error_code", "rejected_recipient")),
                retryable=bool(behavior.get("retryable", False)),
            )
        self.directory.mkdir(parents=True, exist_ok=True)
        record = {
            "ts": store.iso_ts(store.now()),
            "from": message.from_address,
            "to": message.to_address,
            "subject": message.subject,
            "body": message.body,
            "rfc_message_id": message.rfc_message_id,
            "approval_id": message.approval_id,
            "draft_id": message.draft_id,
            "idempotency_key": message.idempotency_key,
            "headers": dict(message.headers),
        }
        path = self.directory / "sent.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        if mode == "timeout":
            raise TimeoutError("fake provider timeout after submit")
        provider_id = (
            "fake-"
            + hashlib.sha256(
                f"{message.rfc_message_id}:{len(path.read_bytes())}".encode("utf-8")
            ).hexdigest()[:16]
        )
        return SendReceipt(
            accepted=True,
            provider_message_id=provider_id,
            rfc_message_id=message.rfc_message_id,
        )

    def fetch(self, cursor: str | None, limit: int) -> FetchPage:
        behavior = self._behavior().get("fetch", {})
        if isinstance(behavior, dict) and behavior.get("mode") == "fail":
            raise OutreachError(
                "connection_failed",
                f"fake fetch failure: {behavior.get('error_code', 'connection_failed')}",
            )
        meta_path = self.directory / "inbox-meta.json"
        uidvalidity = "1"
        if meta_path.is_file():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(meta, dict) and "uidvalidity" in meta:
                    uidvalidity = str(meta["uidvalidity"])
            except (OSError, UnicodeError, json.JSONDecodeError):
                pass
        inbox_path = self.directory / "inbox.jsonl"
        if not inbox_path.is_file():
            return FetchPage(
                messages=[], next_cursor=cursor or "0", uidvalidity=uidvalidity
            )
        try:
            last_uid = int(cursor or "0")
        except ValueError:
            raise OutreachError("cursor_invalid", "mailbox cursor is not numeric")
        messages: list[FetchMessage] = []
        for line in inbox_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            try:
                uid = int(row.get("uid", 0))
            except (TypeError, ValueError):
                continue
            if uid <= last_uid:
                continue
            raw = row.get("raw", "")
            if not isinstance(raw, str):
                continue
            messages.append(FetchMessage(uid=uid, raw=raw.encode("utf-8")))
        messages.sort(key=lambda item: int(item.uid))
        messages = messages[: max(0, int(limit))]
        if not messages:
            return FetchPage(
                messages=[], next_cursor=str(last_uid), uidvalidity=uidvalidity
            )
        return FetchPage(
            messages=messages,
            next_cursor=str(messages[-1].uid),
            uidvalidity=uidvalidity,
        )


def mailbox_env_path() -> Path:
    return Path.home() / ".config" / "solocorp" / "outreach" / "mailbox.env"


def _outside_repo(path: Path) -> bool:
    resolved = path.expanduser().resolve(strict=False)
    roots = [Path(__file__).resolve().parents[2]]
    try:
        checkout = paths.checkout_root()
        if checkout is not None:
            roots.append(checkout)
    except Exception:
        pass
    env_dir = os.environ.get("SOLOCORP_OUTREACH_DIR", "").strip()
    roots.append(
        Path(env_dir).expanduser()
        if env_dir
        else Path(__file__).resolve().parents[2] / "outreach"
    )
    for root in roots:
        try:
            resolved.relative_to(root.resolve(strict=False))
            return False
        except ValueError:
            continue
    return True


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key in MAILBOX_REQUIRED_KEYS or key in MAILBOX_OPTIONAL_KEYS:
            if value:
                values[key] = value
    return values


def load_mailbox_credentials(credential_source: str) -> dict[str, str]:
    """Load secrets from env or 0600 file outside repo; never print values."""

    allowed_keys = MAILBOX_REQUIRED_KEYS + MAILBOX_OPTIONAL_KEYS
    if credential_source == "env":
        values = {
            key: os.environ.get(key, "").strip()
            for key in allowed_keys
            if os.environ.get(key, "").strip()
        }
        missing = [key for key in MAILBOX_REQUIRED_KEYS if key not in values]
        if missing:
            raise OutreachError(
                "mailbox_credentials_missing",
                "missing mailbox credential env keys: " + ", ".join(missing),
            )
        return values
    if credential_source == "file":
        path = mailbox_env_path()
        if not _outside_repo(path):
            raise OutreachError(
                "mailbox_credentials_in_repo",
                "mailbox.env must live outside the repository",
            )
        if not path.is_file():
            raise OutreachError("mailbox_credentials_missing", "mailbox.env not found")
        try:
            mode = path.stat().st_mode & 0o777
        except OSError as exc:
            raise OutreachError(
                "mailbox_credentials_missing", "mailbox.env stat failed"
            ) from exc
        if mode & 0o077:
            raise OutreachError(
                "mailbox_credentials_permissions",
                "mailbox.env must be mode 0600",
            )
        try:
            values = _parse_env_file(path)
        except (OSError, UnicodeError) as exc:
            raise OutreachError(
                "mailbox_credentials_missing", "mailbox.env unreadable"
            ) from exc
        missing = [key for key in MAILBOX_REQUIRED_KEYS if key not in values]
        if missing:
            raise OutreachError(
                "mailbox_credentials_missing",
                "missing mailbox credential keys in mailbox.env: " + ", ".join(missing),
            )
        return values
    raise OutreachError("invalid_data", "mailbox.credential_source must be env or file")


def credential_presence(config: dict[str, Any]) -> dict[str, Any]:
    """Presence check without exposing any secret values or making network calls."""

    mailbox = config.get("mailbox", {})
    adapter = mailbox.get("adapter", "none")
    if adapter == "none":
        return {
            "ok": False,
            "code": "adapter_disabled",
            "detail": "mailbox.adapter is none",
        }
    if adapter == "fake":
        return {"ok": True, "code": None, "detail": "fake adapter (no credentials)"}
    try:
        load_mailbox_credentials(mailbox.get("credential_source", "env"))
        return {"ok": True, "code": None, "detail": "credentials present"}
    except OutreachError as exc:
        return {"ok": False, "code": exc.code, "detail": exc.message}


def get_adapter(config: dict[str, Any]) -> MailboxAdapter:
    mailbox = config.get("mailbox", {})
    adapter = mailbox.get("adapter", "none")
    if adapter == "none":
        return NoneAdapter()
    if adapter == "fake":
        return FakeAdapter()
    if adapter == "imap_smtp":
        from .mailbox_live import ImapSmtpAdapter  # lazy: CLI-only live boundary

        return ImapSmtpAdapter(mailbox)
    raise OutreachError("invalid_data", "unknown mailbox adapter")
