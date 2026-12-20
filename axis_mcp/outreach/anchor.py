"""Keyed approval anchor (`hmac-sha256-v1`) — human CLI modules only.

Security boundary (ADR-045 D1 / design §3):
* Only human-only CLI code paths (``cli.py`` approve, ``anchor_cli.py``, send
  preflight) may import this module.  ``store.py`` / ``gate.py`` / ``tools.py``
  / ``server.py`` must never import it or read the key material.
* The HMAC key lives outside the repo: ``~/.config/solocorp/outreach/approval-keys.json``
  (0600) or env ``OUTREACH_APPROVAL_KEY`` (+ ``OUTREACH_APPROVAL_KEY_ID``).
* Stdlib only (``hmac`` + ``hashlib`` + ``json``), no network, no LLM.
* Key material is never printed, logged, stored in events/evidence or returned
  in error messages — errors name the field only.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from .. import paths
from . import store
from .store import OutreachError

ALG = "hmac-sha256-v1"
GENESIS_SHA256 = "0" * 64
ANCHOR_VERSION = 1
KEY_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_DECISION_FILE_RE = re.compile(
    r"^(?P<id>[a-z0-9][a-z0-9_-]{0,63})\.(?P<decision>approved|rejected|revoked)\.(?P<seq>\d+)\.json$"
)
ANCHOR_FIELDS = frozenset(
    {
        "v",
        "alg",
        "key_id",
        "chain_seq",
        "prev_anchor_sha256",
        "approval_id",
        "campaign_id",
        "draft_id",
        "draft_sha256",
        "decision",
        "decision_seq",
        "record_sha256",
        "decision_file_sha256",
        "anchored_at",
        "mac",
    }
)
HEAD_FIELDS = frozenset(
    {
        "v",
        "alg",
        "key_id",
        "chain_seq",
        "line_count",
        "anchor_sha256",
        "updated_at",
        "mac",
    }
)


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _key_bytes(value: Any) -> bytes:
    if not isinstance(value, str) or not HEX64_RE.match(value.strip()):
        raise OutreachError(
            "anchor_key_invalid", "approval key must be 64 hex characters"
        )
    return bytes.fromhex(value.strip())


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _forbidden_key_path(path: Path) -> bool:
    resolved = path.expanduser().resolve(strict=False)
    roots: list[Path] = [_repo_root()]
    try:
        checkout = paths.checkout_root()
        if checkout is not None:
            roots.append(checkout)
    except Exception:
        pass
    outreach_env = os.environ.get("SOLOCORP_OUTREACH_DIR", "").strip()
    if outreach_env:
        roots.append(Path(outreach_env).expanduser())
    else:
        roots.append(_repo_root() / "outreach")
    for root in roots:
        try:
            resolved.relative_to(root.resolve(strict=False))
            return True
        except ValueError:
            continue
    return False


def approval_keys_path() -> Path:
    return Path.home() / ".config" / "solocorp" / "outreach" / "approval-keys.json"


def _load_file_key_store(path: Path) -> dict[str, Any]:
    if _forbidden_key_path(path):
        raise OutreachError(
            "anchor_key_in_repo",
            "approval key file must live outside the repository and outreach data dir",
        )
    if not path.is_file():
        raise OutreachError("anchor_key_missing", "approval key file not found")
    try:
        mode = path.stat().st_mode & 0o777
    except OSError as exc:
        raise OutreachError(
            "anchor_key_invalid", f"approval key stat failed: {type(exc).__name__}"
        ) from exc
    if mode & 0o077:
        raise OutreachError(
            "anchor_key_permissions",
            "approval key file must be mode 0600 (no group/other bits)",
        )
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OutreachError(
            "anchor_key_invalid", f"approval key file unreadable: {type(exc).__name__}"
        ) from exc
    if not isinstance(document, dict) or document.get("v") != 1:
        raise OutreachError(
            "anchor_key_invalid", "approval key file must be {v:1, active_key_id, keys}"
        )
    raw_keys = document.get("keys")
    if not isinstance(raw_keys, dict) or not raw_keys:
        raise OutreachError("anchor_key_invalid", "approval key file has no keys")
    keys: dict[str, bytes] = {}
    for key_id, material in raw_keys.items():
        if not isinstance(key_id, str) or not KEY_ID_RE.match(key_id):
            raise OutreachError(
                "anchor_key_invalid", "approval key file has an invalid key_id"
            )
        keys[key_id] = _key_bytes(material)
    active = document.get("active_key_id")
    if not isinstance(active, str) or active not in keys:
        raise OutreachError(
            "anchor_key_invalid", "active_key_id missing or unknown in key file"
        )
    return {"active_key_id": active, "keys": keys, "source": "file", "path": str(path)}


def load_key_store(*, include_env: bool = True) -> dict[str, Any]:
    """Load key ring from file and/or env; fail-closed on any invalid source."""

    store_data: dict[str, Any] | None = None
    file_path = approval_keys_path()
    if file_path.exists():
        store_data = _load_file_key_store(file_path)
    env_material = (
        os.environ.get("OUTREACH_APPROVAL_KEY", "").strip() if include_env else ""
    )
    if env_material:
        env_key = _key_bytes(env_material)
        env_key_id = os.environ.get("OUTREACH_APPROVAL_KEY_ID", "").strip() or "k1"
        if not KEY_ID_RE.match(env_key_id):
            raise OutreachError(
                "anchor_key_invalid", "OUTREACH_APPROVAL_KEY_ID is not a valid id"
            )
        if store_data is not None:
            existing = store_data["keys"].get(env_key_id)
            if existing is not None and existing != env_key:
                raise OutreachError(
                    "anchor_key_conflict",
                    "key_id is reused with different key material",
                )
            store_data["keys"][env_key_id] = env_key
            store_data["active_key_id"] = env_key_id
            store_data["source"] = "file+env"
            return store_data
        return {
            "active_key_id": env_key_id,
            "keys": {env_key_id: env_key},
            "source": "env",
            "path": None,
        }
    if store_data is None:
        raise OutreachError(
            "anchor_key_missing",
            "no approval key: set OUTREACH_APPROVAL_KEY or create ~/.config/solocorp/outreach/approval-keys.json (0600)",
        )
    return store_data


def _mac(key: bytes, payload: dict[str, Any]) -> str:
    return hmac.new(
        key, canonical_json(payload).encode("utf-8"), hashlib.sha256
    ).hexdigest()


def anchor_sha256(anchor: dict[str, Any]) -> str:
    return _sha256_text(canonical_json(anchor))


def anchors_path() -> Path:
    return store.approvals_dir() / "anchors.jsonl"


def head_path() -> Path:
    return store.approvals_dir() / "anchor-head.json"


def evidence_head_path() -> Path:
    return paths.bus_dir() / "evidence" / "outreach" / "anchor-head.json"


def _read_anchor_lines() -> list[dict[str, Any]]:
    path = anchors_path()
    if not path.is_file():
        return []
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise OutreachError(
            "anchor_invalid", f"anchors.jsonl unreadable: {type(exc).__name__}"
        ) from exc
    anchors: list[dict[str, Any]] = []
    for lineno, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise OutreachError(
                "anchor_invalid", f"anchors.jsonl line {lineno}: invalid JSON"
            ) from exc
        if not isinstance(row, dict):
            raise OutreachError(
                "anchor_invalid", f"anchors.jsonl line {lineno}: not an object"
            )
        anchors.append(row)
    return anchors


def verify_anchor_record(anchor: dict[str, Any], key_store: dict[str, Any]) -> None:
    """Raise OutreachError if one anchor line is malformed or its MAC is bad."""

    if set(anchor) != ANCHOR_FIELDS:
        raise OutreachError(
            "anchor_invalid", "anchor record has missing/unknown fields"
        )
    if anchor.get("v") != ANCHOR_VERSION or anchor.get("alg") != ALG:
        raise OutreachError("anchor_invalid", "anchor version/alg unsupported")
    key_id = anchor.get("key_id")
    if not isinstance(key_id, str) or key_id not in key_store["keys"]:
        raise OutreachError("anchor_key_unknown", f"anchor references unknown key_id")
    for field in (
        "prev_anchor_sha256",
        "draft_sha256",
        "record_sha256",
        "decision_file_sha256",
        "mac",
    ):
        if not isinstance(anchor.get(field), str) or not HEX64_RE.match(anchor[field]):
            raise OutreachError(
                "anchor_invalid", f"anchor field '{field}' is not 64 hex"
            )
    for field in ("approval_id", "campaign_id", "draft_id"):
        if not store.is_valid_id(anchor.get(field)):
            raise OutreachError(
                "anchor_invalid", f"anchor field '{field}' is not a valid id"
            )
    if anchor.get("decision") not in ("approved", "rejected", "revoked"):
        raise OutreachError("anchor_invalid", "anchor decision invalid")
    for field in ("chain_seq", "decision_seq"):
        if (
            isinstance(anchor.get(field), bool)
            or not isinstance(anchor.get(field), int)
            or anchor[field] < 1
        ):
            raise OutreachError(
                "anchor_invalid", f"anchor field '{field}' must be a positive int"
            )
    if store.parse_timestamp(anchor.get("anchored_at")) is None:
        raise OutreachError(
            "anchor_invalid", "anchor anchored_at is not ISO-8601 with timezone"
        )
    unsigned = {key: value for key, value in anchor.items() if key != "mac"}
    expected = _mac(key_store["keys"][key_id], unsigned)
    if not hmac.compare_digest(anchor["mac"], expected):
        raise OutreachError("anchor_invalid", "anchor MAC verification failed")


def validate_head(head: dict[str, Any], key_store: dict[str, Any]) -> None:
    if set(head) != HEAD_FIELDS:
        raise OutreachError(
            "anchor_head_mismatch", "anchor head has missing/unknown fields"
        )
    if head.get("v") != ANCHOR_VERSION or head.get("alg") != ALG:
        raise OutreachError(
            "anchor_head_mismatch", "anchor head version/alg unsupported"
        )
    key_id = head.get("key_id")
    if not isinstance(key_id, str) or key_id not in key_store["keys"]:
        raise OutreachError(
            "anchor_key_unknown", "anchor head references unknown key_id"
        )
    if not isinstance(head.get("chain_seq"), int) or head["chain_seq"] < 1:
        raise OutreachError("anchor_head_mismatch", "anchor head chain_seq invalid")
    if (
        not isinstance(head.get("line_count"), int)
        or head["line_count"] != head["chain_seq"]
    ):
        raise OutreachError("anchor_head_mismatch", "anchor head line_count mismatch")
    if not isinstance(head.get("anchor_sha256"), str) or not HEX64_RE.match(
        head["anchor_sha256"]
    ):
        raise OutreachError("anchor_head_mismatch", "anchor head anchor_sha256 invalid")
    if store.parse_timestamp(head.get("updated_at")) is None:
        raise OutreachError("anchor_head_mismatch", "anchor head updated_at invalid")
    expected = _mac(
        key_store["keys"][key_id],
        {key: value for key, value in head.items() if key != "mac"},
    )
    if not hmac.compare_digest(str(head.get("mac", "")), expected):
        raise OutreachError(
            "anchor_head_mismatch", "anchor head MAC verification failed"
        )


def _read_head(path: Path, missing_code: str) -> dict[str, Any]:
    if not path.is_file():
        raise OutreachError(missing_code, f"anchor head missing: {path.name}")
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OutreachError(
            "anchor_head_mismatch", f"anchor head unreadable: {type(exc).__name__}"
        ) from exc
    if not isinstance(document, dict):
        raise OutreachError("anchor_head_mismatch", "anchor head is not an object")
    return document


def _decision_files() -> dict[tuple[str, str, int], Path]:
    directory = store.approvals_dir()
    out: dict[tuple[str, str, int], Path] = {}
    if not directory.is_dir():
        return out
    for path in sorted(directory.glob("*.json")):
        match = _DECISION_FILE_RE.match(path.name)
        if not match:
            continue
        out[(match.group("id"), match.group("decision"), int(match.group("seq")))] = (
            path
        )
    return out


def verify_anchors(
    *,
    require_all_decisions: bool = True,
    required_anchor: tuple[str, str, int] | None = None,
    check_evidence_head: bool = True,
) -> dict[str, Any]:
    """Verify anchor chain, heads, anchor→decision links (fail-closed)."""

    reasons: list[str] = []
    detail: dict[str, Any] = {"anchors": 0, "head": None, "unanchored_decisions": []}
    try:
        key_store = load_key_store()
        anchors = _read_anchor_lines()
    except OutreachError as exc:
        return {
            "valid": False,
            "reasons": [exc.code],
            "detail": {"error": exc.message},
            "anchor_count": 0,
        }

    details: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str, int]] = set()
    previous_sha = GENESIS_SHA256
    for index, anchor in enumerate(anchors, start=1):
        try:
            verify_anchor_record(anchor, key_store)
            if anchor["chain_seq"] != index:
                raise OutreachError(
                    "anchor_invalid", "anchor chain_seq is not contiguous"
                )
            if anchor["prev_anchor_sha256"] != previous_sha:
                raise OutreachError(
                    "anchor_invalid", "anchor prev_anchor_sha256 mismatch"
                )
            key = (anchor["approval_id"], anchor["decision"], anchor["decision_seq"])
            if key in seen_keys:
                raise OutreachError(
                    "anchor_mismatch", "duplicate anchor for a decision record"
                )
            seen_keys.add(key)
            previous_sha = anchor_sha256(anchor)
            details.append(anchor)
        except OutreachError as exc:
            if exc.code not in reasons:
                reasons.append(exc.code)
            return {
                "valid": False,
                "reasons": reasons,
                "detail": {"anchor_line": index, "message": exc.message},
                "anchor_count": len(anchors),
            }

    # If the target approval has no keyed anchor, report approval_unanchored
    # before head errors (MVP-0 unanchored approvals are never sendable).
    if required_anchor is not None and required_anchor not in seen_keys:
        return {
            "valid": False,
            "reasons": ["approval_unanchored"],
            "detail": detail,
            "anchor_count": len(anchors),
        }

    head: dict[str, Any] | None = None
    try:
        head = _read_head(head_path(), "anchor_head_missing")
        validate_head(head, key_store)
        if not details:
            raise OutreachError(
                "anchor_head_mismatch", "anchor head exists without anchors"
            )
        if (
            head["chain_seq"] != len(details)
            or head["line_count"] != len(details)
            or head["anchor_sha256"] != previous_sha
        ):
            raise OutreachError(
                "anchor_head_mismatch", "anchor head does not match last anchor"
            )
        if check_evidence_head:
            evidence_path = evidence_head_path()
            if not evidence_path.is_file():
                raise OutreachError(
                    "anchor_head_missing", "evidence anchor-head.json copy missing"
                )
            try:
                evidence_head = json.loads(evidence_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise OutreachError(
                    "anchor_head_mismatch", "evidence anchor-head.json unreadable"
                ) from exc
            if canonical_json(evidence_head) != canonical_json(head):
                raise OutreachError(
                    "anchor_head_mismatch",
                    "evidence anchor-head.json differs from head",
                )
        detail["head"] = {
            "key_id": head["key_id"],
            "chain_seq": head["chain_seq"],
            "anchor_sha256": head["anchor_sha256"],
        }
    except OutreachError as exc:
        if (
            not details
            and not anchors
            and required_anchor is None
            and not check_evidence_head
        ):
            pass
        else:
            if exc.code not in reasons:
                reasons.append(exc.code)
            return {
                "valid": False,
                "reasons": reasons,
                "detail": {"message": exc.message},
                "anchor_count": len(anchors),
            }

    # Anchor -> decision record integrity
    decision_files = _decision_files()
    for anchor in details:
        key = (anchor["approval_id"], anchor["decision"], anchor["decision_seq"])
        path = decision_files.get(key)
        if path is None:
            if "anchor_mismatch" not in reasons:
                reasons.append("anchor_mismatch")
            detail.setdefault("missing_decisions", []).append(
                f"{anchor['approval_id']}.{anchor['decision']}.{anchor['decision_seq']}"
            )
            continue
        try:
            file_sha = _sha256_bytes(path.read_bytes())
            if file_sha != anchor["decision_file_sha256"]:
                raise OutreachError(
                    "anchor_invalid", "decision file bytes do not match anchor"
                )
            decision = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(decision, dict):
                raise OutreachError(
                    "anchor_invalid", "decision record is not an object"
                )
            if store.approval_record_hash(decision) != decision.get("record_sha256"):
                raise OutreachError(
                    "anchor_invalid", "decision record self-hash mismatch"
                )
            for field in (
                "approval_id",
                "campaign_id",
                "draft_id",
                "draft_sha256",
                "decision",
                "decision_seq",
            ):
                if decision.get(field) != anchor.get(field):
                    raise OutreachError(
                        "anchor_invalid",
                        f"decision field '{field}' does not match anchor",
                    )
            if decision.get("record_sha256") != anchor["record_sha256"]:
                raise OutreachError(
                    "anchor_invalid", "decision record_sha256 does not match anchor"
                )
        except OutreachError as exc:
            if exc.code not in reasons:
                reasons.append(exc.code)
            detail.setdefault("decision_errors", []).append(
                {"record": path.name, "reason": exc.code, "message": exc.message}
            )
        except (OSError, UnicodeError, json.JSONDecodeError):
            if "anchor_invalid" not in reasons:
                reasons.append("anchor_invalid")

    unanchored: list[str] = []
    for key in sorted(decision_files):
        if key not in seen_keys:
            unanchored.append(f"{key[0]}.{key[1]}.{key[2]}")
    detail["unanchored_decisions"] = unanchored
    if unanchored and require_all_decisions and "approval_unanchored" not in reasons:
        reasons.append("approval_unanchored")

    if required_anchor is not None and required_anchor not in seen_keys:
        if "approval_unanchored" not in reasons:
            reasons.append("approval_unanchored")

    if (
        not anchors
        and "anchor_head_missing" not in reasons
        and (require_all_decisions or required_anchor)
    ):
        reasons.append("anchor_head_missing")

    unique: list[str] = []
    for reason in reasons:
        if reason not in unique:
            unique.append(reason)
    return {
        "valid": not unique,
        "reasons": unique,
        "detail": detail,
        "anchor_count": len(anchors),
        "head": detail.get("head"),
    }


def verify_approval_anchor(approval_id: str) -> dict[str, Any]:
    """Full anchor-chain/head verify + require an anchor for this approval's decision."""

    try:
        entry = store.get_approval(approval_id)
    except OutreachError as exc:
        return {
            "valid": False,
            "reasons": [exc.code],
            "detail": {"message": exc.message},
        }
    effective = entry.get("effective") or {}
    decision = effective.get("decision")
    seq = effective.get("decision_seq")
    if (
        decision not in ("approved", "rejected", "revoked")
        or not isinstance(seq, int)
        or seq < 1
    ):
        return {
            "valid": False,
            "reasons": ["approval_unanchored"],
            "detail": {"message": "approval has no anchored decision"},
        }
    return verify_anchors(
        require_all_decisions=False,
        required_anchor=(approval_id, decision, seq),
    )


def _existing_chain_for_append() -> tuple[list[dict[str, Any]], str]:
    anchors = _read_anchor_lines()
    if not anchors:
        if head_path().exists() or evidence_head_path().exists():
            raise OutreachError(
                "anchor_head_mismatch", "anchor head exists without anchor chain"
            )
        return [], GENESIS_SHA256
    result = verify_anchors(
        require_all_decisions=False,
        required_anchor=None,
        check_evidence_head=True,
    )
    if not result["valid"]:
        raise OutreachError(
            result["reasons"][0], "existing anchor chain does not verify"
        )
    previous = anchor_sha256(anchors[-1])
    return anchors, previous


def prepare_anchor(
    record: dict[str, Any], decision_file_bytes: bytes
) -> dict[str, Any]:
    """Validate key+existing chain and build a signed anchor + head (no writes)."""

    key_store = load_key_store()
    active = key_store["active_key_id"]
    anchors, previous_sha = _existing_chain_for_append()
    chain_seq = len(anchors) + 1
    anchored_at = store.iso_ts(store.now())
    anchor: dict[str, Any] = {
        "v": ANCHOR_VERSION,
        "alg": ALG,
        "key_id": active,
        "chain_seq": chain_seq,
        "prev_anchor_sha256": previous_sha,
        "approval_id": record["approval_id"],
        "campaign_id": record["campaign_id"],
        "draft_id": record["draft_id"],
        "draft_sha256": record["draft_sha256"],
        "decision": record["decision"],
        "decision_seq": record["decision_seq"],
        "record_sha256": record["record_sha256"],
        "decision_file_sha256": _sha256_bytes(decision_file_bytes),
        "anchored_at": anchored_at,
    }
    anchor["mac"] = _mac(key_store["keys"][active], anchor)
    anchor_file_sha = anchor_sha256(anchor)
    head: dict[str, Any] = {
        "v": ANCHOR_VERSION,
        "alg": ALG,
        "key_id": active,
        "chain_seq": chain_seq,
        "line_count": chain_seq,
        "anchor_sha256": anchor_file_sha,
        "updated_at": anchored_at,
    }
    head["mac"] = _mac(key_store["keys"][active], head)
    head_bytes = (json.dumps(head, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return {
        "anchor": anchor,
        "anchor_sha256": anchor_file_sha,
        "head": head,
        "head_bytes": head_bytes,
        "key_id": active,
    }


def append_anchor_line(prepared: dict[str, Any]) -> Path:
    path = anchors_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(
        prepared["anchor"], ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    return path


def write_head(prepared: dict[str, Any]) -> tuple[Path, Path]:
    data = prepared["head_bytes"]
    target = head_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".anchor-head-", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_name, target)
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
    evidence = evidence_head_path()
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_bytes(data)
    return target, evidence


# ---------------------------------------------------------------------------
# Key management (CLI only)
# ---------------------------------------------------------------------------


def _write_key_file(path: Path, keys: dict[str, str], active_key_id: str) -> None:
    if _forbidden_key_path(path):
        raise OutreachError(
            "anchor_key_in_repo", "approval key file must live outside the repo"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass
    document = {"v": 1, "active_key_id": active_key_id, "keys": keys}
    data = (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".approval-keys-", dir=str(path.parent))
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_name, path)
        path.chmod(0o600)
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


def _read_key_file_raw(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"v": 1, "active_key_id": "", "keys": {}}
    if _forbidden_key_path(path):
        raise OutreachError(
            "anchor_key_in_repo", "approval key file must live outside the repo"
        )
    mode = path.stat().st_mode & 0o777
    if mode & 0o077:
        raise OutreachError(
            "anchor_key_permissions", "approval key file must be mode 0600"
        )
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OutreachError(
            "anchor_key_invalid", f"approval key file unreadable: {type(exc).__name__}"
        ) from exc
    if not isinstance(document, dict) or not isinstance(document.get("keys"), dict):
        raise OutreachError("anchor_key_invalid", "approval key file malformed")
    return document


def keygen(key_id: str) -> dict[str, Any]:
    if not isinstance(key_id, str) or not KEY_ID_RE.match(key_id):
        raise OutreachError("anchor_key_invalid", "key_id is not a valid id")
    path = approval_keys_path()
    document = _read_key_file_raw(path)
    keys = document.get("keys", {})
    material = os.urandom(32).hex()
    if key_id in keys:
        existing = keys[key_id]
        if not isinstance(existing, str) or existing.lower() != material:
            if not isinstance(existing, str) or not HEX64_RE.match(existing):
                raise OutreachError(
                    "anchor_key_invalid", "existing key material invalid"
                )
            raise OutreachError(
                "anchor_key_conflict",
                "key_id already exists with different key material",
            )
    keys[key_id] = material
    active = document.get("active_key_id") or key_id
    if active not in keys:
        active = key_id
    _write_key_file(path, keys, active)
    return {
        "key_id": key_id,
        "active_key_id": active,
        "key_ids": sorted(keys),
        "path": str(path),
        "written": True,
    }


def rotate(to_key_id: str) -> dict[str, Any]:
    if not isinstance(to_key_id, str) or not KEY_ID_RE.match(to_key_id):
        raise OutreachError("anchor_key_invalid", "key_id is not a valid id")
    path = approval_keys_path()
    document = _read_key_file_raw(path)
    keys = document.get("keys", {})
    if to_key_id not in keys:
        raise OutreachError(
            "anchor_key_unknown", "rotation target key_id is not in the key file"
        )
    _write_key_file(path, keys, to_key_id)
    return {
        "active_key_id": to_key_id,
        "key_ids": sorted(keys),
        "path": str(path),
        "rotated": True,
    }


def key_status() -> dict[str, Any]:
    path = approval_keys_path()
    file_present = path.is_file()
    mode = None
    if file_present:
        try:
            mode = oct(path.stat().st_mode & 0o777)
        except OSError:
            mode = None
    try:
        key_store = load_key_store()
        result: dict[str, Any] = {
            "ok": True,
            "source": key_store["source"],
            "active_key_id": key_store["active_key_id"],
            "key_ids": sorted(key_store["keys"]),
            "file_present": file_present,
            "key_file_mode": mode,
            "path": key_store.get("path"),
        }
    except OutreachError as exc:
        result = {
            "ok": False,
            "code": exc.code,
            "message": exc.message,
            "file_present": file_present,
            "key_file_mode": mode,
            "path": str(path),
        }
    try:
        verify = verify_anchors(require_all_decisions=False)
        result["anchor_verify"] = {
            "valid": verify["valid"],
            "reasons": verify["reasons"],
            "anchor_count": verify.get("anchor_count", 0),
            "head": verify.get("head"),
        }
    except Exception as exc:  # fail-closed status
        result["anchor_verify"] = {
            "valid": False,
            "reasons": ["anchor_invalid"],
            "error": type(exc).__name__,
        }
    return result
