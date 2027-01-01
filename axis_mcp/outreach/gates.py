"""Phase 2 enablement gates G1–G7 (fail-closed, human CLI status only)."""

from __future__ import annotations

from typing import Any

from . import anchor, config as config_module, mailbox, store
from .store import OutreachError

GATE_DEFINITIONS = (
    ("G1", "legal_counsel"),
    ("G2", "owner_email_source"),
    ("G3", "mailbox_auth"),
    ("G4", "clean_room"),
    ("G5", "anchor_key"),
    ("G6", "owner_self_test"),
    ("G7", "owner_opt_in"),
)


def _ref_gate(gate_id: str, label: str, ref: str | None, code: str) -> dict[str, Any]:
    path = config_module.resolve_ref(ref)
    if path is None:
        return {
            "gate": gate_id,
            "name": label,
            "ok": False,
            "code": code,
            "detail": "reference missing or file empty",
        }
    return {
        "gate": gate_id,
        "name": label,
        "ok": True,
        "code": None,
        "detail": "reference present",
    }


def _load_sends() -> list[dict[str, Any]]:
    path = store.outreach_dir() / "sends.jsonl"
    if not path.is_file():
        return []
    rows, problems = store.read_jsonl(path)
    if problems:
        raise OutreachError("invalid_data", "sends.jsonl has invalid rows")
    return [item["row"] for item in rows]


def _g6_ok(config: dict[str, Any]) -> tuple[bool, str, str]:
    ref = config.get("gates", {}).get("owner_self_test_send_id")
    if not isinstance(ref, str) or not ref.strip():
        return False, "gate_g6_owner_self_test", "owner_self_test_send_id missing"
    from_address = (config.get("mailbox", {}).get("from_address") or "").strip().lower()
    owner_hash = store.sha256_text(from_address) if from_address else None
    try:
        rows = _load_sends()
    except OutreachError:
        return False, "gate_g6_owner_self_test", "sends.jsonl unreadable"
    for row in rows:
        if row.get("event") != "send_accepted" or row.get("send_id") != ref.strip():
            continue
        if row.get("self_test") is True or (
            owner_hash is not None and row.get("recipient_hash") == owner_hash
        ):
            return True, "", "self-test accepted to Owner address"
    return False, "gate_g6_owner_self_test", "self-test send not recorded for ref"


def evaluate_gates(config: dict[str, Any]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    gates = config.get("gates", {})
    phase2 = config.get("phase2", {})
    mailbox_cfg = config.get("mailbox", {})

    def run(gate_id: str, label: str, fn) -> None:
        try:
            ok, code, detail = fn()
            results.append(
                {
                    "gate": gate_id,
                    "name": label,
                    "ok": bool(ok),
                    "mark": "✅" if ok else "❌",
                    "code": code or None,
                    "detail": detail,
                }
            )
        except Exception as exc:  # fail-closed on any error
            results.append(
                {
                    "gate": gate_id,
                    "name": label,
                    "ok": False,
                    "mark": "❌",
                    "code": "gate_check_error",
                    "detail": type(exc).__name__,
                }
            )

    run(
        "G1",
        "legal_counsel",
        lambda: (
            (
                r := _ref_gate(
                    "G1",
                    "legal_counsel",
                    gates.get("legal_counsel_ref"),
                    "gate_g1_legal_counsel",
                )
            )["ok"],
            r["code"],
            r["detail"],
        ),
    )
    run(
        "G2",
        "owner_email_source",
        lambda: (
            (
                r := _ref_gate(
                    "G2",
                    "owner_email_source",
                    gates.get("owner_email_source_attestation_ref"),
                    "gate_g2_email_source",
                )
            )["ok"],
            r["code"],
            r["detail"],
        ),
    )

    def check_g3() -> tuple[bool, str, str]:
        from_address = mailbox_cfg.get("from_address")
        if not from_address or not config_module.EMAIL_RE.match(from_address):
            return (
                False,
                "gate_g3_mailbox_auth",
                "mailbox.from_address missing or invalid",
            )
        presence = mailbox.credential_presence(config)
        if not presence["ok"]:
            return (
                False,
                "gate_g3_mailbox_auth",
                f"{presence.get('code')}: mailbox credentials unavailable",
            )
        return True, "", "mailbox sender + credential presence ok"

    run("G3", "mailbox_auth", check_g3)
    run(
        "G4",
        "clean_room",
        lambda: (
            (
                r := _ref_gate(
                    "G4",
                    "clean_room",
                    gates.get("clean_room_signoff_ref"),
                    "gate_g4_clean_room",
                )
            )["ok"],
            r["code"],
            r["detail"],
        ),
    )

    def check_g5() -> tuple[bool, str, str]:
        key_id = gates.get("anchor_key_id")
        if not isinstance(key_id, str) or not key_id.strip():
            return False, "gate_g5_anchor_key", "gates.anchor_key_id missing"
        try:
            key_store = anchor.load_key_store()
        except OutreachError as exc:
            return False, "gate_g5_anchor_key", exc.code
        if key_id not in key_store["keys"]:
            return False, "gate_g5_anchor_key", "anchor_key_id not present in key store"
        if key_id != key_store["active_key_id"]:
            return False, "gate_g5_anchor_key", "anchor_key_id is not the active key"
        return True, "", "approval key active and present"

    run("G5", "anchor_key", check_g5)
    run("G6", "owner_self_test", lambda: _g6_ok(config))

    def check_g7() -> tuple[bool, str, str]:
        ref = phase2.get("owner_opt_in_ref")
        if config_module.resolve_ref(ref) is None:
            return (
                False,
                "gate_g7_owner_opt_in",
                "phase2.owner_opt_in_ref missing or file empty",
            )
        operators = phase2.get("allowed_operators") or []
        if not operators:
            return False, "gate_g7_owner_opt_in", "phase2.allowed_operators is empty"
        return True, "", "owner opt-in reference + operator allowlist present"

    run("G7", "owner_opt_in", check_g7)
    return results


def gates_summary(config: dict[str, Any]) -> dict[str, Any]:
    gate_rows = evaluate_gates(config)
    failing = [row for row in gate_rows if not row["ok"]]
    return {
        "all_ok": not failing,
        "first_failure_code": failing[0]["code"] if failing else None,
        "gates": gate_rows,
        "receive_required": ["G1", "G3", "G4", "G7"],
    }


def first_failure(
    gate_rows: list[dict[str, Any]], required_ids: tuple[str, ...]
) -> str | None:
    by_id = {row["gate"]: row for row in gate_rows}
    for gate_id in required_ids:
        row = by_id.get(gate_id)
        if row is None:
            return "gate_check_error"
        if not row["ok"]:
            return row["code"] or "gate_failed"
    return None
