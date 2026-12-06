"""Web3 department MCP — offline review, never a wallet.

The Web3 department answers on-chain questions from files a human confirmed.
It has no private keys, no RPC client, no signer and no broadcaster: every
response says so and every output requires human review. Preflight is an
advisory decision about a proposed transaction, never a transaction.

Hard stops (D1 §4): no keys or seed phrases, no signing, no broadcasting, no
network, no custody, no deployment, no investment advice, no invented numbers.

Tools: department info, address check, approval review, transaction preflight,
contract checklist, protocol risk, append-only review log.
"""

from __future__ import annotations

import json
import math
import os
import re
import unicodedata
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..bus_store import as_json
from .. import paths
from ..runtime_freshness import freshness

ROOT = Path(__file__).resolve().parent.parent.parent

mcp = MCPServer(
    "web3",
    instructions=(
        "SoloCorp Web3 (อัยวา) — offline on-chain review. Reads web3/config.json, "
        "accounts.json, approvals.json and protocols.json; writes an append-only "
        "review log. It never holds keys, signs, broadcasts, calls an RPC, moves "
        "funds or gives investment advice. Every answer requires human review."
    ),
)

CHAINS = {"evm", "base58"}
DECISIONS = {"allow", "warn", "block"}
ADMIN_KEY_TYPES = {"multisig", "single", "none", "unknown"}
UNLIMITED = {"unlimited", "max", "uint256_max", "infinite"}
STALE_DAYS = 90
LOW_LIQUIDITY_USD = 100_000
MAX_NOTE = 500
MAX_SUBJECT = 200
_EVM_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
_SELECTOR_RE = re.compile(r"^0x[0-9a-fA-F]{8}$")
_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


class Web3Error(ValueError):
    def __init__(self, code: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = extra


def _now() -> datetime:
    override = os.environ.get("SOLOCORP_WEB3_NOW")
    if override:
        parsed = _parse_ts(override)
        if parsed is not None:
            return parsed
    return datetime.now(timezone.utc)


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _web3_dir() -> Path:
    override = os.environ.get("SOLOCORP_WEB3_DIR")
    if override:
        return Path(override)
    return paths.ensure_workspace_dir("web3")


def _read_json(name: str) -> dict[str, Any]:
    path = _web3_dir() / name
    if not path.is_file():
        raise Web3Error("missing_data", paths.missing_data_message(path))
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise Web3Error("invalid_data", f"{name}: {type(exc).__name__}") from exc
    if not isinstance(document, dict):
        raise Web3Error("invalid_data", f"{name} must be a JSON object")
    return document


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], int]:
    if not path.is_file():
        return [], 0
    rows: list[dict[str, Any]] = []
    bad = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if isinstance(record, dict):
            rows.append(record)
        else:
            bad += 1
    return rows, bad


def _error(code: str, message: str, **extra: Any) -> str:
    return as_json({"status": "error", "error": code, "message": message, **extra})


def _chains(config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    chains = config.get("chains")
    if not isinstance(chains, dict) or not chains:
        raise Web3Error(
            "invalid_data", "config.json: chains must be a non-empty object"
        )
    normalized: dict[str, dict[str, Any]] = {}
    for name, entry in chains.items():
        if not isinstance(entry, dict):
            raise Web3Error(
                "invalid_data", f"config.json: chains.{name} must be an object"
            )
        fmt = entry.get("format")
        if fmt not in CHAINS:
            raise Web3Error(
                "invalid_data",
                f"config.json: chains.{name}.format must be evm or base58",
            )
        chain_id = entry.get("chain_id")
        if chain_id is not None and (
            isinstance(chain_id, bool) or not isinstance(chain_id, int)
        ):
            raise Web3Error(
                "invalid_data",
                f"config.json: chains.{name}.chain_id must be an integer",
            )
        normalized[str(name).strip().lower()] = {"chain_id": chain_id, "format": fmt}
    return normalized


def _visible_text(text: str) -> str:
    """Drop format/control and combining marks, then apply NFKC.

    A key pasted with a zero-width space, a BOM or a combining accent is still
    a key. Marks are removed before NFKC so an accent cannot compose with the
    preceding character and hide one base58/hex symbol.
    """

    raw = str(text or "")

    def strip_cm(value: str) -> str:
        return "".join(
            ch for ch in value if unicodedata.category(ch)[0] not in {"C", "M"}
        )

    return strip_cm(unicodedata.normalize("NFKC", strip_cm(raw)))


def _secret_like(text: str) -> bool:
    visible = _visible_text(text)
    lowered = visible.strip().strip("\"'`").lower()
    if lowered.startswith(("private", "privkey", "seed", "mnemonic", "secret")):
        return True
    words = re.findall(r"[A-Za-z]+", visible)
    if len(words) in {12, 15, 18, 21, 24}:
        return True
    array = re.fullmatch(r"\[\s*\d{1,3}(?:\s*,\s*\d{1,3}){63}\s*\]", visible.strip())
    if array and all(
        0 <= int(value) <= 255 for value in re.findall(r"\d{1,3}", visible)
    ):
        return True

    # A key stays a key when wrappers, separators or invisible marks are
    # inserted. Slide a window over the text and reduce it to its hex and
    # base58 characters: a window that is mostly one alphabet with a 64+
    # hex run (or a 64-byte base58 decode) fails closed. Prose cannot reach
    # 64 hex characters inside 140 characters, so ordinary notes still pass.
    from itertools import accumulate

    chars = visible
    size = len(chars)
    hex_flags = [1 if ch in "0123456789abcdefABCDEF" else 0 for ch in chars]
    b58_flags = [1 if ch in _B58_ALPHABET else 0 for ch in chars]
    ws_flags = [1 if ch.isspace() else 0 for ch in chars]
    hex_prefix = [0, *accumulate(hex_flags)]
    b58_prefix = [0, *accumulate(b58_flags)]
    ws_prefix = [0, *accumulate(ws_flags)]
    b58_set = set(_B58_ALPHABET)

    for start in range(size):
        for end in range(start + 64, min(start + 140, size) + 1):
            length = end - start
            hex_count = hex_prefix[end] - hex_prefix[start]
            if hex_count >= 64 and length - hex_count <= 64:
                return True
            if ws_prefix[end] - ws_prefix[start] > 8:
                continue
            b58_count = b58_prefix[end] - b58_prefix[start]
            if 64 <= b58_count <= 100 and length - b58_count <= 40:
                candidate = "".join(ch for ch in chars[start:end] if ch in b58_set)
                for sub_len in range(64, min(100, len(candidate)) + 1):
                    for sub_start in range(len(candidate) - sub_len + 1):
                        decoded = _b58decode(
                            candidate[sub_start : sub_start + sub_len]
                        )
                        if decoded is not None and len(decoded) == 64:
                            return True
    return False


def _b58decode(text: str) -> bytes | None:
    number = 0
    for character in text:
        index = _B58_ALPHABET.find(character)
        if index < 0:
            return None
        number = number * 58 + index
    raw = number.to_bytes((number.bit_length() + 7) // 8, "big") if number else b""
    padding = len(text) - len(text.lstrip("1"))
    return b"\x00" * padding + raw


def _validate_address(address: str, fmt: str) -> tuple[bool, str]:
    text = address.strip()
    if fmt == "evm":
        if not _EVM_RE.fullmatch(text):
            return False, "evm address must be 0x followed by 40 hex characters"
        if text == text.lower() or text == text.upper():
            return True, "unchecksummed (EIP-55 not applied)"
        return (
            True,
            "mixed-case checksum notation present, not verified (no keccak in stdlib)",
        )
    decoded = _b58decode(text)
    if decoded is None:
        return False, "base58 alphabet violation"
    if len(decoded) != 32:
        return False, f"solana address decodes to {len(decoded)} bytes, expected 32"
    return True, "base58 decodes to 32 bytes"


@mcp.tool()
def web3_department_info() -> str:
    """Head, the four specialists and the hard stops."""

    return as_json(
        {
            "status": "ok",
            "department": "web3",
            "runtime": freshness(),
            "head": {
                "id": "web3-aywa",
                "name": "อัยวา (Aywa)",
                "role": "Head of Web3 & DeFi",
                "profile": "profiles/14-web3/SOUL.md",
            },
            "specialists": [
                {
                    "id": "smart-contract-engineer",
                    "role": "contract review, selectors, gas",
                },
                {
                    "id": "blockchain-security-auditor",
                    "role": "address/approval/preflight refusals",
                },
                {
                    "id": "defi-protocol-analyst",
                    "role": "protocol risk, tokenomics, liquidity",
                },
                {"id": "solana-developer", "role": "Solana addresses and program ids"},
            ],
            "scope": "offline on-chain review — addresses, approvals, preflight, protocol risk",
            "data_root": "web3/",
            "hard_stops": [
                "no private keys or seed phrases",
                "no signing and no broadcasting",
                "no RPC or network calls",
                "no custody and no transfers",
                "no deployment",
                "no investment advice — flags are information",
            ],
            "requires_human_review": True,
            "control_rule": (
                "ทบทวนจากไฟล์ที่มนุษย์ยืนยัน · ไม่เซ็น · ไม่ส่ง · ไม่ต่อ RPC · "
                "ไม่ถือกุญแจ · ทุกคำตอบต้องมีคนตรวจ"
            ),
        }
    )


@mcp.tool()
def web3_address_check(address: str, chain: str = "ethereum") -> str:
    """Validate an address format; refuse anything that looks like a secret."""

    try:
        raw = str(address or "").strip()
        if not raw:
            raise Web3Error("missing_address", "address is required")
        if _secret_like(raw):
            # Never echo the value: a pasted key must not travel back or be logged.
            raise Web3Error(
                "secret_refused",
                "input looks like a private key or seed phrase — never paste it here",
            )
        config = _read_json("config.json")
        chains = _chains(config)
        name = str(chain or "").strip().lower()
        if name not in chains:
            raise Web3Error(
                "unknown_chain", f"chain must be one of: {', '.join(sorted(chains))}"
            )
        valid, note = _validate_address(raw, chains[name]["format"])
        return as_json(
            {
                "status": "ok",
                "chain": name,
                "format": chains[name]["format"],
                "valid": valid,
                "note": note,
                "address_length": len(raw),
                "requires_human_review": True,
                "runtime": freshness(),
            }
        )
    except Web3Error as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def web3_approval_review() -> str:
    """Review exported token approvals; flag unlimited, unknown and stale ones."""

    try:
        config = _read_json("config.json")
        chains = _chains(config)
        allowlist = config.get("spender_allowlist") or []
        if not isinstance(allowlist, list) or not all(
            isinstance(x, str) for x in allowlist
        ):
            raise Web3Error(
                "invalid_data",
                "config.json: spender_allowlist must be a list of strings",
            )
        allowed = {item.strip().lower() for item in allowlist}
        document = _read_json("approvals.json")
        rows = document.get("approvals")
        if not isinstance(rows, list):
            raise Web3Error("invalid_data", "approvals.json: approvals must be a list")

        now = _now()
        seen: set[tuple[str, str, str]] = set()
        items: list[dict[str, Any]] = []
        totals = {
            "approvals": 0,
            "unlimited": 0,
            "unknown_spender": 0,
            "stale": 0,
            "zero": 0,
        }
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise Web3Error("invalid_data", f"approvals[{index}] must be an object")
            chain = str(row.get("chain") or "").strip().lower()
            if chain not in chains:
                raise Web3Error(
                    "invalid_data", f"approvals[{index}]: unknown chain {chain!r}"
                )
            token = str(row.get("token") or "").strip()
            token_address = str(row.get("token_address") or "").strip()
            spender = str(row.get("spender") or "").strip()
            if not token or not token_address or not spender:
                raise Web3Error(
                    "invalid_data",
                    f"approvals[{index}]: token, token_address and spender are required",
                )
            ok, note = _validate_address(token_address, chains[chain]["format"])
            if not ok:
                raise Web3Error(
                    "invalid_data", f"approvals[{index}].token_address: {note}"
                )
            ok, note = _validate_address(spender, chains[chain]["format"])
            if not ok:
                raise Web3Error("invalid_data", f"approvals[{index}].spender: {note}")
            key = (chain, token_address.lower(), spender.lower())
            if key in seen:
                raise Web3Error(
                    "invalid_data",
                    f"approvals[{index}]: duplicate approval for {token}",
                )
            seen.add(key)

            allowance = row.get("allowance")
            unlimited = False
            amount: int | None
            if isinstance(allowance, str) and allowance.strip().lower() in UNLIMITED:
                unlimited = True
                amount = None
            else:
                if isinstance(allowance, bool) or not isinstance(allowance, (int, str)):
                    raise Web3Error(
                        "invalid_data", f"approvals[{index}].allowance is invalid"
                    )
                try:
                    amount = int(str(allowance).strip())
                except ValueError as exc:
                    raise Web3Error(
                        "invalid_data", f"approvals[{index}].allowance is invalid"
                    ) from exc
                if amount < 0:
                    raise Web3Error(
                        "invalid_data", f"approvals[{index}].allowance is negative"
                    )
                if amount == 0:
                    totals["zero"] += 1

            updated = _parse_ts(row.get("updated_at"))
            if updated is None:
                raise Web3Error(
                    "invalid_data", f"approvals[{index}].updated_at is invalid"
                )
            stale = now - updated > timedelta(days=STALE_DAYS)
            flags: list[str] = []
            if unlimited:
                flags.append("unlimited_allowance")
                totals["unlimited"] += 1
            if spender.strip().lower() not in allowed:
                flags.append("unknown_spender")
                totals["unknown_spender"] += 1
            if stale:
                flags.append("stale")
                totals["stale"] += 1
            totals["approvals"] += 1
            items.append(
                {
                    "chain": chain,
                    "token": token,
                    "spender_label": str(row.get("spender_label") or ""),
                    "allowance": "unlimited" if unlimited else amount,
                    "updated_at": updated.isoformat(),
                    "flags": flags,
                }
            )
        return as_json(
            {
                "status": "ok",
                "approvals": items,
                "totals": totals,
                "stale_after_days": STALE_DAYS,
                "requires_human_review": True,
                "runtime": freshness(),
            }
        )
    except Web3Error as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def web3_transaction_preflight(
    chain: str,
    to: str,
    value_usd: str = "0",
    selector: str = "",
    spender: str = "",
) -> str:
    """Advisory preflight of a proposed transaction — never signs or broadcasts."""

    try:
        config = _read_json("config.json")
        chains = _chains(config)
        name = str(chain or "").strip().lower()
        if name not in chains:
            raise Web3Error(
                "unknown_chain", f"chain must be one of: {', '.join(sorted(chains))}"
            )
        fmt = chains[name]["format"]
        target = str(to or "").strip()
        if not target:
            raise Web3Error("missing_to", "to is required")
        if _secret_like(target):
            raise Web3Error(
                "secret_refused", "input looks like a private key or seed phrase"
            )
        ok, note = _validate_address(target, fmt)
        if not ok:
            raise Web3Error("invalid_address", f"to: {note}")

        try:
            value = float(str(value_usd).strip() or "0")
        except ValueError as exc:
            raise Web3Error("invalid_value", "value_usd must be a number") from exc
        if not math.isfinite(value) or value < 0:
            raise Web3Error(
                "invalid_value", "value_usd must be finite and non-negative"
            )

        cap = config.get("max_value_usd", 0)
        if (
            isinstance(cap, bool)
            or not isinstance(cap, (int, float))
            or not math.isfinite(cap)
            or cap < 0
        ):
            raise Web3Error(
                "invalid_data",
                "config.json: max_value_usd must be a finite non-negative number",
            )

        blocked = config.get("blocked_selectors") or {}
        known = config.get("known_selectors") or {}
        for label, table in (
            ("blocked_selectors", blocked),
            ("known_selectors", known),
        ):
            if not isinstance(table, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in table.items()
            ):
                raise Web3Error(
                    "invalid_data", f"config.json: {label} must map strings to strings"
                )

        reasons: list[str] = []
        decision = "allow"
        if value > cap:
            decision = "block"
            reasons.append(
                f"value {value:g} USD exceeds the {cap:g} USD per-transaction cap"
            )

        chosen = str(selector or "").strip().lower()
        if chosen:
            if not _SELECTOR_RE.fullmatch(chosen):
                raise Web3Error(
                    "invalid_selector", "selector must be 0x plus 8 hex characters"
                )
            if chosen in {key.lower() for key in blocked}:
                decision = "block"
                reasons.append(f"blocked selector {chosen}")
            elif chosen not in {key.lower() for key in known}:
                if decision != "block":
                    decision = "warn"
                reasons.append(f"unknown selector {chosen}")

        spender_text = str(spender or "").strip()
        if spender_text:
            if _secret_like(spender_text):
                raise Web3Error(
                    "secret_refused", "input looks like a private key or seed phrase"
                )
            ok, note = _validate_address(spender_text, fmt)
            if not ok:
                raise Web3Error("invalid_address", f"spender: {note}")
            allowlist = config.get("spender_allowlist") or []
            if not isinstance(allowlist, list):
                raise Web3Error(
                    "invalid_data", "config.json: spender_allowlist must be a list"
                )
            allowed = {str(item).strip().lower() for item in allowlist}
            if spender_text.lower() not in allowed:
                if decision != "block":
                    decision = "warn"
                reasons.append("spender is not on the allowlist")

        return as_json(
            {
                "status": "ok",
                "chain": name,
                "decision": decision,
                "reasons": reasons or ["no blocking rule matched"],
                "value_usd": value,
                "cap_usd": cap,
                "signed": False,
                "broadcast": False,
                "requires_human_review": True,
                "runtime": freshness(),
            }
        )
    except Web3Error as exc:
        return _error(exc.code, exc.message, signed=False, broadcast=False, **exc.extra)


@mcp.tool()
def web3_contract_checklist() -> str:
    """An audit-preparation checklist (advisory; nothing is deployed)."""

    return as_json(
        {
            "status": "ok",
            "note": "preparation for a real audit — this is not an audit",
            "sections": {
                "immutability": [
                    "เก็บ source + compiler settings + constructor args ที่ reproduce ได้",
                    "ตรวจ storage layout ถ้าใช้ proxy",
                    "ยืนยันว่า upgrade admin เป็น multisig หรือ timelock",
                ],
                "access": [
                    "แจกแจง role ทั้งหมด (owner/admin/minter/pauser)",
                    "ตรวจว่า role สำคัญไม่ใช่ EOA เดี่ยว",
                    "ตรวจ renounce/transfer flow ก่อน deploy",
                ],
                "upgrade": [
                    "ถ้า upgradeable: ตรวจ initializer และ storage gap",
                    "ถ้า immutable: ประกาศชัดว่าไม่มีทางแก้",
                    "ตรวจ pause/emergency plan",
                ],
                "audit": [
                    "independent audit ก่อน deploy (ไม่มีข้อยกเว้น)",
                    "แก้ findings ทุกตัวหรือบันทึกเหตุผลที่รับความเสี่ยง",
                    "เผยแพร่ audit report + commit hash ที่ตรวจ",
                ],
            },
            "requires_human_review": True,
            "runtime": freshness(),
        }
    )


@mcp.tool()
def web3_protocol_risk() -> str:
    """Risk flags per protocol from web3/protocols.json (facts a human confirmed)."""

    try:
        config = _read_json("config.json")
        chains = _chains(config)
        document = _read_json("protocols.json")
        rows = document.get("protocols")
        if not isinstance(rows, list):
            raise Web3Error("invalid_data", "protocols.json: protocols must be a list")

        items: list[dict[str, Any]] = []
        seen: set[str] = set()
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise Web3Error("invalid_data", f"protocols[{index}] must be an object")
            name = str(row.get("name") or "").strip()
            if not name:
                raise Web3Error("invalid_data", f"protocols[{index}].name is required")
            if name.lower() in seen:
                raise Web3Error("invalid_data", f"duplicate protocol {name}")
            seen.add(name.lower())
            chain = str(row.get("chain") or "").strip().lower()
            if chain not in chains:
                raise Web3Error(
                    "invalid_data", f"protocols[{index}]: unknown chain {chain!r}"
                )
            tvl = row.get("tvl_usd", 0)
            if isinstance(tvl, bool) or not isinstance(tvl, (int, float)):
                raise Web3Error(
                    "invalid_data", f"protocols[{index}].tvl_usd must be a number"
                )
            if not math.isfinite(tvl) or tvl < 0:
                raise Web3Error(
                    "invalid_data",
                    f"protocols[{index}].tvl_usd must be finite and non-negative",
                )
            audits = row.get("audits", [])
            if not isinstance(audits, list) or not all(
                isinstance(a, dict) for a in audits
            ):
                raise Web3Error(
                    "invalid_data",
                    f"protocols[{index}].audits must be a list of objects",
                )
            admin = row.get("admin_key_type", "unknown")
            if admin not in ADMIN_KEY_TYPES:
                raise Web3Error(
                    "invalid_data",
                    f"protocols[{index}].admin_key_type must be one of: {', '.join(sorted(ADMIN_KEY_TYPES))}",
                )
            upgradeable = row.get("upgradeable", False)
            locked = row.get("liquidity_locked", False)
            if not isinstance(upgradeable, bool) or not isinstance(locked, bool):
                raise Web3Error(
                    "invalid_data",
                    f"protocols[{index}]: upgradeable/liquidity_locked must be booleans",
                )

            flags: list[str] = []
            if not audits:
                flags.append("no_audit")
            if admin == "single":
                flags.append("single_admin_key")
            elif admin == "unknown":
                flags.append("unknown_admin_key")
            if upgradeable:
                flags.append("upgradeable")
            if tvl < LOW_LIQUIDITY_USD:
                flags.append("low_liquidity")
            if not locked:
                flags.append("liquidity_unlocked")
            if "no_audit" in flags or "single_admin_key" in flags:
                level = "high"
            elif flags:
                level = "medium"
            else:
                level = "low"
            items.append(
                {
                    "name": name,
                    "chain": chain,
                    "tvl_usd": tvl,
                    "audit_count": len(audits),
                    "admin_key_type": admin,
                    "upgradeable": upgradeable,
                    "liquidity_locked": locked,
                    "risk_flags": flags,
                    "risk_level": level,
                }
            )
        return as_json(
            {
                "status": "ok",
                "protocols": items,
                "count": len(items),
                "requires_human_review": True,
                "runtime": freshness(),
            }
        )
    except Web3Error as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def web3_review_log(decision: str, subject: str, note: str = "") -> str:
    """Append one review decision (history is never edited)."""

    try:
        decision = str(decision or "").strip().lower()
        subject = str(subject or "").strip()
        note = str(note or "").strip()
        if not subject:
            raise Web3Error("missing_subject", "subject is required")
        if len(subject) > MAX_SUBJECT:
            raise Web3Error(
                "subject_too_long", f"subject exceeds {MAX_SUBJECT} characters"
            )
        if len(note) > MAX_NOTE:
            raise Web3Error("note_too_long", f"note exceeds {MAX_NOTE} characters")
        if _secret_like(subject) or _secret_like(note):
            # A secret pasted into a review field must not be echoed or stored.
            raise Web3Error(
                "secret_refused",
                "subject or note looks like a private key or seed phrase — never paste it here",
            )
        if decision not in DECISIONS:
            raise Web3Error(
                "invalid_decision",
                f"decision must be one of: {', '.join(sorted(DECISIONS))}",
            )
        record = {
            "ts": _now().isoformat(),
            "decision": decision,
            "subject": subject,
            "note": note,
            "requires_human_review": True,
        }
        root = _web3_dir().resolve()
        path = _web3_dir() / "reviews.jsonl"
        if not path.resolve().is_relative_to(root):
            raise Web3Error("invalid_path", "reviews.jsonl escapes the web3 root")
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("a", encoding="utf-8") as handle:
                handle.write(
                    json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
                )
        except OSError as exc:
            raise Web3Error(
                "write_failed", f"reviews.jsonl: {type(exc).__name__}"
            ) from exc
        rows, bad = _read_jsonl(path)
        return as_json(
            {
                "status": "ok",
                "logged": True,
                "review_id": f"rev-{uuid.uuid4().hex[:10]}",
                "record": record,
                "total_reviews": len(rows) - 1,
                "bad_lines": bad,
                "requires_human_review": True,
            }
        )
    except Web3Error as exc:
        return _error(exc.code, exc.message, **exc.extra)


if __name__ == "__main__":
    mcp.run()
