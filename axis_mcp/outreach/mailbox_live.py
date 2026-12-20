"""Live IMAP/SMTP mailbox adapter — imported lazily by human CLI paths only.

This is the ONLY module in the outreach package that imports network libraries
(``smtplib`` / ``imaplib``).  MCP module code (server/tools/gate/store) never
reaches it; default tests use the fake adapter and never open a socket.
Credentials come from env or a 0600 file outside the repo; values are never
printed, logged, or included in errors.
"""

from __future__ import annotations

import imaplib
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import format_datetime

from datetime import datetime, timezone

from . import mailbox
from .mailbox import (
    DEFAULT_IMAP_PORT,
    DEFAULT_SMTP_PORT,
    FetchMessage,
    FetchPage,
    OutboundMessage,
    SendReceipt,
)
from .store import OutreachError


def _sanitize(message: str, secrets: dict[str, str]) -> str:
    text = str(message)
    for value in secrets.values():
        if value and value in text:
            text = text.replace(value, "[redacted]")
    return text


def _parse_sexpr(text: str, pos: int = 0):
    n = len(text)
    while pos < n and text[pos].isspace():
        pos += 1
    if pos >= n:
        raise ValueError("unexpected end")
    if text[pos] == "(":
        pos += 1
        items: list[object] = []
        while True:
            while pos < n and text[pos].isspace():
                pos += 1
            if pos >= n:
                raise ValueError("unterminated list")
            if text[pos] == ")":
                return items, pos + 1
            item, pos = _parse_sexpr(text, pos)
            items.append(item)
    if text[pos] == '"':
        pos += 1
        out: list[str] = []
        while pos < n:
            ch = text[pos]
            if ch == "\\" and pos + 1 < n:
                out.append(text[pos + 1])
                pos += 2
                continue
            if ch == '"':
                return "".join(out), pos + 1
            out.append(ch)
            pos += 1
        raise ValueError("unterminated string")
    start = pos
    while pos < n and not text[pos].isspace() and text[pos] not in "()":
        pos += 1
    token = text[start:pos]
    if token.upper() == "NIL":
        return None, pos
    return token, pos


def _extract_bodystructure(raw: bytes):
    text = raw.decode("utf-8", "replace")
    idx = text.upper().find("BODYSTRUCTURE")
    if idx == -1:
        return None
    tail = text[idx + len("BODYSTRUCTURE") :].lstrip()
    if not tail.startswith("("):
        return None
    try:
        node, _pos = _parse_sexpr(tail, 0)
        return node
    except ValueError:
        return None


def _has_attachment_marker(node) -> bool:
    if isinstance(node, list):
        return any(_has_attachment_marker(item) for item in node)
    if isinstance(node, str):
        return node.upper() in ("ATTACHMENT", "FILENAME")
    return False


def text_sections_from_structure(node, prefix: str = "") -> list[dict[str, str]]:
    """Return text/plain|html part sections, skipping attachments entirely."""

    if not isinstance(node, list) or not node:
        return []
    if isinstance(node[0], list):
        sections: list[dict[str, str]] = []
        index = 0
        for child in node:
            if isinstance(child, list):
                index += 1
                section = str(index) if not prefix else f"{prefix}.{index}"
                sections.extend(text_sections_from_structure(child, section))
        return sections
    if (
        len(node) >= 2
        and isinstance(node[0], str)
        and isinstance(node[1], str)
        and node[0].upper() == "TEXT"
        and not _has_attachment_marker(node)
    ):
        return [{"section": prefix, "subtype": node[1].lower()}]
    return []


def _fetch_structure_bytes(client, raw_uid: bytes) -> bytes:
    typ, data = client.uid("FETCH", raw_uid, "(BODYSTRUCTURE)")
    if typ != "OK" or not data:
        return b""
    chunks: list[bytes] = []
    for item in data:
        if isinstance(item, tuple):
            for part in item:
                if isinstance(part, (bytes, bytearray)):
                    chunks.append(bytes(part))
        elif isinstance(item, (bytes, bytearray)):
            chunks.append(bytes(item))
    return b"".join(chunks)


def _fetch_section_bytes(client, raw_uid: bytes, spec: str) -> bytes | None:
    typ, data = client.uid("FETCH", raw_uid, f"({spec})")
    if typ != "OK" or not data:
        return None
    for item in data:
        if (
            isinstance(item, tuple)
            and len(item) >= 2
            and isinstance(item[1], (bytes, bytearray))
        ):
            return bytes(item[1])
        if isinstance(item, (bytes, bytearray)):
            return bytes(item)
    return None


def _strip_content_headers(header: bytes) -> bytes:
    lines = header.decode("utf-8", "replace").replace("\r\n", "\n").split("\n")
    kept: list[str] = []
    skip_cont = False
    for line in lines:
        if line == "":
            break
        if skip_cont:
            if line[:1] in (" ", "\t"):
                continue
            skip_cont = False
        low = line.lower()
        if low.startswith(("content-type:", "content-transfer-encoding:")):
            skip_cont = True
            continue
        kept.append(line)
    return ("\r\n".join(kept) + "\r\n").encode("utf-8")


def fetch_message_raw_without_attachments(client, raw_uid: bytes) -> bytes | None:
    """Fetch headers + text parts only using BODYSTRUCTURE (never full raw fetch).

    Attachment parts are never requested; if the structure cannot be parsed,
    only headers are returned (fail-safe, no attachment bytes downloaded).
    """

    header = _fetch_section_bytes(client, raw_uid, "BODY.PEEK[HEADER]")
    if header is None:
        return None
    structure = _extract_bodystructure(_fetch_structure_bytes(client, raw_uid))
    sections = text_sections_from_structure(structure) if structure is not None else []
    if not sections:
        return header
    if len(sections) == 1 and sections[0]["section"] == "":
        body = _fetch_section_bytes(client, raw_uid, "BODY.PEEK[TEXT]")
        return header + (body or b"")
    boundary = "OUTREACHSAFE"
    top = _strip_content_headers(header) + (
        f'Content-Type: multipart/mixed; boundary="{boundary}"\r\n\r\n'
    ).encode("utf-8")
    parts: list[bytes] = []
    for section in sections:
        sec = section["section"]
        if not sec:
            continue
        mime = _fetch_section_bytes(client, raw_uid, f"BODY.PEEK[{sec}.MIME]") or b""
        body = _fetch_section_bytes(client, raw_uid, f"BODY.PEEK[{sec}]")
        if body is None:
            continue
        if not mime or b"content-type" not in mime.lower():
            mime = (
                f'Content-Type: text/{section["subtype"]}; charset="utf-8"\r\n'
            ).encode("utf-8")
        mime = mime.rstrip(b"\r\n") + b"\r\n\r\n"
        parts.append(f"--{boundary}\r\n".encode("utf-8") + mime + body + b"\r\n")
    if not parts:
        return header
    return top + b"".join(parts) + f"--{boundary}--\r\n".encode("utf-8")


class ImapSmtpAdapter:
    name = "imap_smtp"

    def __init__(self, mailbox_config: dict[str, str]) -> None:
        self.config = mailbox_config
        self._credentials = mailbox.load_mailbox_credentials(
            mailbox_config.get("credential_source", "env")
        )

    def _smtp_connect(self):
        host = self._credentials["OUTREACH_SMTP_HOST"]
        user = self._credentials["OUTREACH_SMTP_USER"]
        password = self._credentials["OUTREACH_SMTP_PASSWORD"]
        port = int(self._credentials.get("OUTREACH_SMTP_PORT", DEFAULT_SMTP_PORT))
        context = ssl.create_default_context()
        client = smtplib.SMTP_SSL(host, port, context=context, timeout=30)
        client.login(user, password)
        return client

    def _imap_connect(self):
        host = self._credentials["OUTREACH_IMAP_HOST"]
        user = self._credentials["OUTREACH_IMAP_USER"]
        password = self._credentials["OUTREACH_IMAP_PASSWORD"]
        port = int(self._credentials.get("OUTREACH_IMAP_PORT", DEFAULT_IMAP_PORT))
        client = imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context())
        client.login(user, password)
        return client

    def preflight(self) -> dict[str, object]:
        try:
            smtp = self._smtp_connect()
            try:
                smtp.noop()
            finally:
                smtp.quit()
            imap = self._imap_connect()
            try:
                imap.noop()
            finally:
                imap.logout()
            return {"ok": True, "detail": "smtp+imap login ok"}
        except Exception as exc:  # noqa: BLE001 - sanitized error only
            return {
                "ok": False,
                "code": "auth_failed"
                if "Auth" in type(exc).__name__
                else "connection_failed",
                "detail": _sanitize(f"{type(exc).__name__}: {exc}", self._credentials),
            }

    def send(self, message: OutboundMessage) -> SendReceipt:
        email = EmailMessage()
        from_addr = message.from_address or self._credentials["OUTREACH_SMTP_USER"]
        email["From"] = from_addr
        email["To"] = message.to_address
        email["Subject"] = message.subject
        email["Date"] = format_datetime(datetime.now(timezone.utc))
        email["Message-ID"] = message.rfc_message_id
        for key, value in message.headers.items():
            if key not in ("From", "To", "Subject", "Date", "Message-ID"):
                email[key] = value
        email.set_content(message.body, subtype="plain", charset="utf-8")
        try:
            client = self._smtp_connect()
            try:
                refused = client.send_message(email)
            finally:
                try:
                    client.quit()
                except Exception:
                    pass
            if refused:
                return SendReceipt(
                    accepted=False,
                    rfc_message_id=message.rfc_message_id,
                    error_code="rejected_recipient",
                    retryable=False,
                )
            provider_id = f"<{message.idempotency_key[:16]}@{from_addr.split('@')[-1]}>"
            return SendReceipt(
                accepted=True,
                provider_message_id=provider_id,
                rfc_message_id=message.rfc_message_id,
            )
        except (TimeoutError, OSError) as exc:
            if isinstance(exc, TimeoutError) or "timed out" in str(exc).lower():
                raise TimeoutError(_sanitize(str(exc), self._credentials)) from exc
            return SendReceipt(
                accepted=False,
                rfc_message_id=message.rfc_message_id,
                error_code="connection_failed",
                retryable=True,
            )
        except smtplib.SMTPAuthenticationError:
            return SendReceipt(
                accepted=False,
                rfc_message_id=message.rfc_message_id,
                error_code="auth_failed",
                retryable=False,
            )
        except smtplib.SMTPRecipientsRefused:
            return SendReceipt(
                accepted=False,
                rfc_message_id=message.rfc_message_id,
                error_code="rejected_recipient",
                retryable=False,
            )
        except Exception as exc:  # noqa: BLE001 - sanitized error code
            return SendReceipt(
                accepted=False,
                rfc_message_id=message.rfc_message_id,
                error_code="invalid_message",
                retryable=False,
            )

    def fetch(self, cursor: str | None, limit: int) -> FetchPage:
        try:
            client = self._imap_connect()
        except Exception as exc:  # noqa: BLE001
            raise OutreachError(
                "connection_failed",
                _sanitize(f"{type(exc).__name__}: {exc}", self._credentials),
            ) from exc
        try:
            status, _ = client.select("INBOX", readonly=True)
            if status != "OK":
                raise OutreachError("connection_failed", "IMAP SELECT INBOX failed")
            uidvalidity = None
            try:
                _typ, data = client.response("UIDVALIDITY")
                if data:
                    uidvalidity = (
                        data[0].decode("utf-8", "ignore")
                        if isinstance(data[0], bytes)
                        else str(data[0])
                    )
            except Exception:
                uidvalidity = None
            last = 0
            if cursor:
                try:
                    last = int(cursor)
                except ValueError:
                    raise OutreachError("cursor_invalid", "IMAP cursor is not numeric")
            ids: list[bytes] = []
            if last == 0:
                _typ, data = client.uid("SEARCH", None, "ALL")
            else:
                _typ, data = client.uid("SEARCH", None, f"UID {last + 1}:*")
            if data and data[0]:
                ids = data[0].split()[: max(0, int(limit))]
            messages: list[FetchMessage] = []
            for raw_uid in ids:
                uid = int(raw_uid)
                # Read-only, BODYSTRUCTURE-guided: headers + text parts only;
                # attachment parts are never downloaded (no full-raw fetch).
                raw = fetch_message_raw_without_attachments(client, raw_uid)
                if raw is not None:
                    messages.append(FetchMessage(uid=uid, raw=raw))
            next_cursor = str(messages[-1].uid) if messages else str(last)
            return FetchPage(
                messages=messages, next_cursor=next_cursor, uidvalidity=uidvalidity
            )
        finally:
            try:
                client.logout()
            except Exception:
                pass
