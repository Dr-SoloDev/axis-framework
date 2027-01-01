"""Human-only approval CLI for AXIS Outreach (MVP-0).

This is the ONLY code path that writes ``approved`` / ``rejected`` / ``revoked``
decisions.  It refuses to run without an interactive TTY, has no ``--yes``
flag, no env bypass and no batch mode.  Decisions are appended as new immutable
records bound to ``draft_sha256`` with a hash chain to the request record and
the previous decision.

Usage:
  python scripts/outreach_approve.py approve <approval_id> --note "..." [--tty]
  python scripts/outreach_approve.py reject  <approval_id> --note "..."
  python scripts/outreach_approve.py revoke  <approval_id> --note "..."
  python scripts/outreach_approve.py status  <approval_id>
  python scripts/outreach_approve.py verify  <evidence_dir>
"""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable

from .. import paths
from . import anchor, gate, store
from .store import OutreachError

DECISION_ACTIONS = ("approve", "reject", "revoke")
_ACTION_TO_DECISION = {"approve": "approved", "reject": "rejected", "revoke": "revoked"}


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
        os_user = os.getuid()
        import pwd  # local OS account lookup only

        return pwd.getpwuid(os_user).pw_name.strip()
    except Exception:
        return ""


def _evidence_bundle(
    record: dict[str, Any],
    request: dict[str, Any],
    gate_snapshot: dict[str, Any],
    prepared_anchor: dict[str, Any] | None = None,
) -> Path:
    decided_at = str(record.get("decided_at") or "")
    day = (
        decided_at[:10]
        if re.match(r"^\d{4}-\d{2}-\d{2}", decided_at)
        else "unknown-date"
    )
    root = paths.bus_dir() / "evidence" / "outreach" / day
    approval_id = str(record["approval_id"])
    target = root / approval_id
    if target.exists():
        target = root / f"{approval_id}-{record['decision']}-{record['decision_seq']}"
    target.mkdir(parents=True, exist_ok=True)

    contact_email_sha256 = None
    signals_summary: list[dict[str, Any]] = []
    try:
        outbox = store.load_outbox()
        draft = outbox["by_id"].get(record["draft_id"])
        if draft is not None:
            companies = store.load_companies()
            contacts = store.load_contacts(companies["by_id"])
            contact = contacts["by_id"].get(draft["contact_id"])
            if contact is not None:
                contact_email_sha256 = (
                    "sha256:" + store.sha256_text(contact["email"])[:12]
                )
            catalog = store.load_catalog()
            signals = store.load_signals(companies["by_id"], catalog)
            for row in sorted(signals["items"], key=lambda item: item["id"]):
                if row["company_id"] == (contact or {}).get("company_id"):
                    signals_summary.append(
                        {
                            "id": row["id"],
                            "code": row.get("code"),
                            "source_url": row["source_url"],
                            "observed_at": row["observed_at"],
                        }
                    )
    except OutreachError:
        pass

    manifest = {
        "what": "AXIS Outreach human approval decision",
        "approval_id": approval_id,
        "decision": record["decision"],
        "decision_seq": record["decision_seq"],
        "who": record["approved_by"],
        "decided_at": record["decided_at"],
        "requested_at": request.get("requested_at"),
        "campaign_id": record["campaign_id"],
        "draft_id": record["draft_id"],
        "draft_sha256": record["draft_sha256"],
        "contact_email_sha256": contact_email_sha256,
        "signals": signals_summary,
        "gate": {
            "verdict": gate_snapshot.get("verdict"),
            "gate_version": gate_snapshot.get("gate_version"),
            "reasons": gate_snapshot.get("reasons", []),
            "checks": [
                {
                    "name": check.get("name"),
                    "severity": check.get("severity"),
                    "passed": check.get("passed"),
                    "reason_code": check.get("reason_code"),
                }
                for check in gate_snapshot.get("checks", [])
            ],
        },
        "exit_codes": {record["decision"]: 0},
        "sends": False,
    }
    if prepared_anchor is not None:
        manifest["anchor"] = {
            "alg": prepared_anchor["anchor"]["alg"],
            "key_id": prepared_anchor["anchor"]["key_id"],
            "chain_seq": prepared_anchor["anchor"]["chain_seq"],
            "anchor_sha256": prepared_anchor["anchor_sha256"],
            "mac": prepared_anchor["anchor"]["mac"],
        }
    files = {
        "MANIFEST.json": json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        "gate.json": json.dumps(gate_snapshot, ensure_ascii=False, indent=2) + "\n",
        "decision.json": json.dumps(record, ensure_ascii=False, indent=2) + "\n",
    }
    for name, text in files.items():
        (target / name).write_text(text, encoding="utf-8")
    sum_lines = [
        f"{hashlib.sha256(files[name].encode('utf-8')).hexdigest()}  {name}"
        for name in sorted(files)
    ]
    (target / "SHA256SUMS").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")
    verify_sh = '#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\nsha256sum -c SHA256SUMS\n'
    verify_path = target / "verify.sh"
    verify_path.write_text(verify_sh, encoding="utf-8")
    verify_path.chmod(0o755)
    return target


def decide(
    approval_id: str,
    decision: str,
    note: str,
    approved_by: str,
) -> tuple[dict[str, Any], int]:
    """Append a human decision record (only called after TTY check)."""

    if decision not in ("approved", "rejected", "revoked"):
        return _error(
            "invalid_data", "decision must be approved, rejected or revoked"
        ), 1
    if not str(approved_by or "").strip():
        return _error(
            "human_required", "approved_by must be a non-empty human handle"
        ), 2
    approved_by = approved_by.strip()
    if approved_by == "outreach-mcp":
        return _error(
            "maker_cannot_check", "the module actor cannot approve its own draft"
        ), 1
    if not isinstance(note, str) or len(note) > 1000:
        return _error("invalid_data", "note must be a string up to 1000 chars"), 1
    try:
        entry = store.get_approval(approval_id)
    except OutreachError as exc:
        return _error(exc.code, exc.message), 1
    request = entry.get("request")
    if not isinstance(request, dict):
        return _error("missing_data", "approval request record missing"), 1
    effective = entry.get("effective") or {}
    current = effective.get("decision") or request.get("decision")
    if decision in ("approved", "rejected") and current != "pending":
        return _error(
            "invalid_state",
            f"cannot {decision}; current decision is '{current}'",
        ), 1
    if decision == "revoked" and current != "approved":
        return _error("invalid_state", "revoke requires a current approved decision"), 1
    if not entry.get("chain_ok"):
        return _error("approval_chain_invalid", "approval record chain is broken"), 1
    if approved_by == str(request.get("requested_by") or ""):
        return _error("maker_cannot_check", "approver must differ from requester"), 1

    draft_id = request.get("draft_id")
    request_hash = request.get("draft_sha256")
    gate_snapshot = gate.gate(draft_id) if isinstance(draft_id, str) else {}
    if decision == "approved":
        try:
            outbox = store.load_outbox()
        except OutreachError as exc:
            return _error(exc.code, exc.message), 1
        draft = outbox["by_id"].get(draft_id)
        if draft is None:
            return _error("missing_data", f"draft '{draft_id}' not found"), 1
        computed = store.draft_sha256(draft["subject"], draft["body"])
        if (
            draft.get("draft_sha256") != computed
            or computed != request_hash
            or gate_snapshot.get("draft_sha256") != request_hash
        ):
            return _error(
                "hash_mismatch", "draft hash does not match the request record"
            ), 1
        if draft_id in outbox["superseded"]:
            return _error("draft_superseded", "draft has been superseded"), 1
        if gate_snapshot.get("verdict") != "pass":
            return _error(
                "gate_failed",
                "gate re-evaluation did not pass",
                {"gate": gate_snapshot},
            ), 1

    seq = int(entry.get("decision_seq") or 0) + 1
    decisions = entry.get("decisions") or []
    previous_hash = (
        decisions[-1]["file_sha256"] if decisions else entry.get("request_sha256")
    )
    decided_at = store.iso_ts(store.now())
    record = {
        "approval_id": approval_id,
        "campaign_id": request.get("campaign_id"),
        "draft_id": draft_id,
        "draft_sha256": request_hash,
        "decision": decision,
        "requested_at": request.get("requested_at"),
        "requested_by": request.get("requested_by"),
        "gate": {
            "verdict": gate_snapshot.get("verdict"),
            "checks": gate_snapshot.get("checks", []),
            "reasons": gate_snapshot.get("reasons", []),
            "warnings": gate_snapshot.get("warnings", []),
            "gate_version": gate_snapshot.get("gate_version", gate.GATE_VERSION),
            "evaluated_at": gate_snapshot.get("evaluated_at"),
        },
        "decided_at": decided_at,
        "approved_by": approved_by,
        "note": note or "",
        "decision_seq": seq,
        "request_sha256": entry.get("request_sha256"),
        "previous_decision_sha256": previous_hash,
    }
    record["record_sha256"] = store.approval_record_hash(record)
    decision_bytes = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode(
        "utf-8"
    )
    try:
        prepared_anchor = anchor.prepare_anchor(record, decision_bytes)
    except OutreachError as exc:
        return _error(exc.code, exc.message), 1
    directory = store.approvals_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{approval_id}.{decision}.{seq}.json"
    try:
        with path.open("xb") as handle:
            handle.write(decision_bytes)
    except FileExistsError:
        return _error(
            "already_exists", f"decision record already exists: {path.name}"
        ), 1

    store.append_event(
        "approval_decided",
        ids={
            "approval_id": approval_id,
            "draft_id": draft_id,
            "decision": decision,
            "decision_seq": seq,
            "record_sha256": record["record_sha256"],
            "anchor_sha256": prepared_anchor["anchor_sha256"],
        },
        draft_sha256=str(request_hash or ""),
        actor=approved_by,
    )
    anchor.append_anchor_line(prepared_anchor)
    anchor.write_head(prepared_anchor)
    evidence_dir = _evidence_bundle(record, request, gate_snapshot, prepared_anchor)
    return _ok(
        {
            "approval": record,
            "record_path": str(path),
            "anchor_sha256": prepared_anchor["anchor_sha256"],
            "anchor_key_id": prepared_anchor["key_id"],
            "evidence_dir": str(evidence_dir),
            "human_decided": True,
            "sends": False,
        }
    ), 0


def verify_evidence(directory: str) -> tuple[dict[str, Any], int]:
    root = Path(directory)
    if not root.is_dir():
        return _error("missing_data", f"evidence directory not found: {directory}"), 1
    sums = root / "SHA256SUMS"
    if not sums.is_file():
        return _error("missing_data", f"SHA256SUMS not found in {directory}"), 1
    lines = [
        line for line in sums.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    if not lines:
        return _error("invalid_data", "SHA256SUMS is empty"), 1
    verified: list[str] = []
    mismatches: list[dict[str, str]] = []
    for line in lines:
        parts = line.split("  ", 1)
        if len(parts) != 2 or not re.match(r"^[0-9a-f]{64}$", parts[0]):
            mismatches.append({"file": line, "reason": "invalid_line"})
            continue
        expected, name = parts[0], parts[1].strip()
        if not name or "/" in name or "\\" in name or ".." in name:
            mismatches.append({"file": name, "reason": "unsafe_name"})
            continue
        target = root / name
        if not target.is_file():
            mismatches.append({"file": name, "reason": "missing"})
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != expected:
            mismatches.append({"file": name, "reason": "hash_mismatch"})
        else:
            verified.append(name)
    if mismatches:
        return _error(
            "verification_failed",
            "evidence hashes do not match",
            {"mismatches": mismatches, "verified": verified},
        ), 1
    return _ok({"verified": len(verified), "files": verified, "dir": str(root)}), 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="outreach_approve",
        description="Human-only AXIS Outreach approval CLI (TTY required).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for action in DECISION_ACTIONS:
        child = sub.add_parser(action)
        child.add_argument("approval_id")
        child.add_argument("--note", default="")
    status_cmd = sub.add_parser("status")
    status_cmd.add_argument("approval_id")
    verify_cmd = sub.add_parser("verify")
    verify_cmd.add_argument("evidence_dir")
    anchor_cmd = sub.add_parser("verify-anchor")
    anchor_cmd.add_argument("approval_id", nargs="?", default=None)
    return parser


def main(
    argv: list[str] | None = None,
    *,
    is_tty: bool | None = None,
    confirm: Callable[[], bool] | None = None,
    user: str | None = None,
) -> int:
    parser = _build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.command in DECISION_ACTIONS:
        tty = sys.stdin.isatty() if is_tty is None else bool(is_tty)
        if not tty:
            _print(
                _error(
                    "human_required",
                    "approval decisions require an interactive TTY (no --yes, no env bypass, no batch)",
                )
            )
            return 2
        handle = user if user is not None else _os_user()
        if not handle or not handle.strip():
            _print(_error("human_required", "a non-empty OS human handle is required"))
            return 2
        try:
            entry = store.get_approval(args.approval_id)
            effective = entry.get("effective") or {}
            summary = (
                f"{args.command.upper()} {args.approval_id} "
                f"draft={effective.get('draft_id') or (entry.get('request') or {}).get('draft_id')} "
                f"sha256={effective.get('draft_sha256') or (entry.get('request') or {}).get('draft_sha256')} "
                f"as={handle.strip()}"
            )
        except OutreachError as exc:
            _print(_error(exc.code, exc.message))
            return 1
        print(summary)
        if confirm is not None:
            proceed = bool(confirm())
        else:
            try:
                answer = input("Type y to confirm: ").strip().lower()
            except EOFError:
                answer = ""
            proceed = answer in ("y", "yes")
        if not proceed:
            _print(_error("cancelled", "human did not confirm"))
            return 1
        payload, code = decide(
            args.approval_id, _ACTION_TO_DECISION[args.command], args.note, handle
        )
        _print(payload)
        return code
    if args.command == "verify":
        payload, code = verify_evidence(args.evidence_dir)
        _print(payload)
        return code
    if args.command == "verify-anchor":
        if args.approval_id:
            result = anchor.verify_approval_anchor(args.approval_id)
        else:
            result = anchor.verify_anchors(
                require_all_decisions=True,
                required_anchor=None,
            )
        _print(
            _ok(result)
            if result["valid"]
            else _error(
                result["reasons"][0] if result["reasons"] else "anchor_invalid",
                "anchor verification failed",
                result,
            )
        )
        return 0 if result["valid"] else 1
    if args.command == "status":
        try:
            entry = store.get_approval(args.approval_id)
        except OutreachError as exc:
            _print(_error(exc.code, exc.message))
            return 1
        validity = gate.check_approval(args.approval_id)
        _print(
            _ok(
                {
                    "approval_id": args.approval_id,
                    "effective": entry.get("effective"),
                    "chain_ok": entry.get("chain_ok"),
                    "decision_seq": entry.get("decision_seq"),
                    "validity": validity,
                }
            )
        )
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
