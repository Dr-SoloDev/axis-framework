"""Phase 2 keyed approval anchor tests (hmac-sha256-v1, CLI-only signing)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import (  # noqa: E402
    configure_phase2,
    make_env,
    seed_phase2,
)

from axis_mcp.outreach import anchor, anchor_cli, cli, config as config_mod, send, store  # noqa: E402


def _unset_env_key(monkeypatch):
    monkeypatch.delenv("OUTREACH_APPROVAL_KEY", raising=False)
    monkeypatch.delenv("OUTREACH_APPROVAL_KEY_ID", raising=False)


def _write_key_file(home: Path, keys: dict, active: str, mode: int = 0o600) -> Path:
    path = home / ".config" / "solocorp" / "outreach" / "approval-keys.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"v": 1, "active_key_id": active, "keys": keys}), encoding="utf-8"
    )
    path.chmod(mode)
    return path


def test_approve_writes_anchor_chain_head_and_evidence_copy(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    result = anchor.verify_anchors(require_all_decisions=True)
    assert result["valid"] is True, result
    anchors = anchor._read_anchor_lines()
    assert len(anchors) == 1
    row = anchors[0]
    assert row["alg"] == "hmac-sha256-v1" and row["key_id"] == "k1"
    assert row["chain_seq"] == 1 and row["prev_anchor_sha256"] == "0" * 64
    assert row["decision"] == "approved" and row["approval_id"] == "apr-001"
    assert anchor.head_path().is_file()
    assert anchor.evidence_head_path().is_file()
    head = json.loads(anchor.head_path().read_text())
    assert head["chain_seq"] == 1 and head["line_count"] == 1
    assert head["anchor_sha256"] == anchor.anchor_sha256(row)
    events = (env.outreach / "events.jsonl").read_text(encoding="utf-8")
    assert '"anchor_sha256"' in events
    # key material never appears in runtime files
    assert "a" * 64 not in events
    assert "a" * 64 not in anchor.anchors_path().read_text(encoding="utf-8")


def test_reject_and_revoke_are_anchored_and_chain_contiguous(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001", approve=False)
    payload, code = cli.decide("apr-001", "rejected", "no", "human-approver")
    assert code == 0, payload
    assert len(anchor._read_anchor_lines()) == 1
    assert anchor.verify_anchors(require_all_decisions=True)["valid"] is True

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    seed_phase2(env2, approval_id="apr-001", approve=True)
    payload, code = cli.decide("apr-001", "revoked", "changed mind", "human-approver")
    assert code == 0, payload
    anchors = anchor._read_anchor_lines()
    assert [row["decision"] for row in anchors] == ["approved", "revoked"]
    assert [row["chain_seq"] for row in anchors] == [1, 2]
    result = anchor.verify_anchors(require_all_decisions=True)
    assert result["valid"] is True, result


def test_missing_key_refuses_decision_before_writing(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001", approve=False)
    _unset_env_key(monkeypatch)
    payload, code = cli.decide("apr-001", "approved", "", "human-approver")
    assert code == 1 and payload["code"] == "anchor_key_missing"
    assert not (env.outreach / "approvals" / "apr-001.approved.1.json").exists()
    assert not anchor.anchors_path().exists()


def test_key_file_inside_repo_or_outreach_data_dir_refused(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _unset_env_key(monkeypatch)
    outreach_home = env.outreach / "home"
    monkeypatch.setenv("HOME", str(outreach_home))
    path = _write_key_file(outreach_home, {"k1": "b" * 64}, "k1")
    with pytest.raises(store.OutreachError) as exc:
        anchor.load_key_store()
    assert exc.value.code == "anchor_key_in_repo"


def test_key_file_mode_0644_refused(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _unset_env_key(monkeypatch)
    home = env.home
    _write_key_file(home, {"k1": "b" * 64}, "k1", mode=0o644)
    with pytest.raises(store.OutreachError) as exc:
        anchor.load_key_store()
    assert exc.value.code == "anchor_key_permissions"


def test_invalid_material_unknown_active_and_conflict_refused(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _unset_env_key(monkeypatch)
    monkeypatch.setenv("OUTREACH_APPROVAL_KEY", "not-hex")
    with pytest.raises(store.OutreachError) as exc:
        anchor.load_key_store()
    assert exc.value.code == "anchor_key_invalid"
    monkeypatch.delenv("OUTREACH_APPROVAL_KEY")
    _write_key_file(env.home, {"k1": "b" * 64}, "k9")
    with pytest.raises(store.OutreachError) as exc:
        anchor.load_key_store()
    assert exc.value.code == "anchor_key_invalid"
    _write_key_file(env.home, {"k1": "b" * 64}, "k1")
    with pytest.raises(store.OutreachError) as exc:
        anchor.keygen("k1")
    assert exc.value.code == "anchor_key_conflict"
    with pytest.raises(store.OutreachError) as exc:
        anchor.rotate("k-unknown")
    assert exc.value.code == "anchor_key_unknown"


def test_tampered_decision_or_anchor_fails_verification(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    decision_path = env.outreach / "approvals" / "apr-001.approved.1.json"
    decision = json.loads(decision_path.read_text())
    decision["note"] = "tampered"
    decision_path.write_text(json.dumps(decision, ensure_ascii=False, indent=2) + "\n")
    result = anchor.verify_anchors(require_all_decisions=True)
    assert result["valid"] is False and "anchor_invalid" in result["reasons"]

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    seed_phase2(env2, approval_id="apr-001")
    anchors = anchor._read_anchor_lines()
    anchors[0]["mac"] = "0" * 64
    anchor.anchors_path().write_text(
        "".join(json.dumps(row) + "\n" for row in anchors), encoding="utf-8"
    )
    result2 = anchor.verify_anchors(require_all_decisions=True)
    assert result2["valid"] is False and "anchor_invalid" in result2["reasons"]


def test_deleted_anchor_tail_detected_by_head(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    # second anchored decision on a separate campaign/draft/contact
    seed_phase2(
        env,
        company_id="c-acme2",
        company_name="Acme2",
        domain="acme2.test",
        contact_id="p-buyer2",
        email="buyer@acme2.test",
        campaign_id="camp-002",
        draft_id="draft-002",
        approval_id="apr-002",
    )
    lines = anchor.anchors_path().read_text().splitlines()
    assert len(lines) == 2
    anchor.anchors_path().write_text(lines[0] + "\n", encoding="utf-8")
    result = anchor.verify_anchors(require_all_decisions=True)
    assert result["valid"] is False
    assert (
        "anchor_head_mismatch" in result["reasons"]
        or "anchor_invalid" in result["reasons"]
    )


def test_deleted_decision_with_anchor_present_is_anchor_mismatch(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    (env.outreach / "approvals" / "apr-001.approved.1.json").unlink()
    result = anchor.verify_anchors(require_all_decisions=True)
    assert result["valid"] is False
    assert "anchor_mismatch" in result["reasons"]


def test_rewritten_decision_without_key_breaks_anchor(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    decision_path = env.outreach / "approvals" / "apr-001.approved.1.json"
    decision = json.loads(decision_path.read_text())
    decision["approved_by"] = "forged-human"
    decision["record_sha256"] = store.approval_record_hash(decision)
    decision_path.write_text(json.dumps(decision, ensure_ascii=False, indent=2) + "\n")
    result = anchor.verify_anchors(require_all_decisions=True)
    assert result["valid"] is False and "anchor_invalid" in result["reasons"]


def test_missing_or_altered_anchor_head_and_evidence_copy(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    anchor.evidence_head_path().write_text(
        json.dumps({"v": 1, "fake": True}), encoding="utf-8"
    )
    result = anchor.verify_anchors(require_all_decisions=True)
    assert result["valid"] is False and "anchor_head_mismatch" in result["reasons"]
    anchor.evidence_head_path().unlink()
    result2 = anchor.verify_anchors(require_all_decisions=True)
    assert result2["valid"] is False and "anchor_head_missing" in result2["reasons"]


def test_key_rotation_keeps_old_anchors_verifiable_and_signs_new_with_new_key(
    tmp_path, monkeypatch
):
    env = make_env(tmp_path, monkeypatch)
    _unset_env_key(monkeypatch)
    configure_phase2(env, monkeypatch)
    assert (
        anchor_cli.main(["keygen", "--key-id", "k1"], is_tty=True, confirm=lambda: True)
        == 0
    )
    seed_phase2(env, approval_id="apr-001")
    assert anchor.verify_anchors(require_all_decisions=True)["valid"] is True
    assert (
        anchor_cli.main(["keygen", "--key-id", "k2"], is_tty=True, confirm=lambda: True)
        == 0
    )
    assert (
        anchor_cli.main(["rotate", "--to", "k2"], is_tty=True, confirm=lambda: True)
        == 0
    )
    # old approval still verifies under retained old key
    assert anchor.verify_anchors(require_all_decisions=True)["valid"] is True
    seed_phase2(
        env,
        company_id="c-acme2",
        company_name="Acme2",
        domain="acme2.test",
        contact_id="p-buyer2",
        email="buyer@acme2.test",
        campaign_id="camp-002",
        draft_id="draft-002",
        approval_id="apr-002",
    )
    anchors = anchor._read_anchor_lines()
    assert [row["key_id"] for row in anchors] == ["k1", "k2"]
    head = json.loads(anchor.head_path().read_text())
    assert head["key_id"] == "k2"
    assert anchor.verify_anchors(require_all_decisions=True)["valid"] is True


def test_unanchored_mvp0_approval_is_refused_for_send(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001", approve=False)
    # Build an unanchored MVP-0 style approval decision + event manually.
    entry = store.get_approval("apr-001")
    request = entry["request"]
    record = {
        "approval_id": "apr-001",
        "campaign_id": request["campaign_id"],
        "draft_id": request["draft_id"],
        "draft_sha256": request["draft_sha256"],
        "decision": "approved",
        "requested_at": request["requested_at"],
        "requested_by": request["requested_by"],
        "gate": request["gate"],
        "decided_at": store.iso_ts(store.now()),
        "approved_by": "legacy-human",
        "note": "",
        "decision_seq": 1,
        "request_sha256": entry["request_sha256"],
        "previous_decision_sha256": entry["request_sha256"],
    }
    record["record_sha256"] = store.approval_record_hash(record)
    path = env.outreach / "approvals" / "apr-001.approved.1.json"
    path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    store.append_event(
        "approval_decided",
        ids={
            "approval_id": "apr-001",
            "draft_id": request["draft_id"],
            "decision": "approved",
            "decision_seq": 1,
            "record_sha256": record["record_sha256"],
        },
        draft_sha256=request["draft_sha256"],
        actor="legacy-human",
    )
    result = send.preflight_send("apr-001", env.operator)
    assert result["ok"] is False
    assert result["code"] == "approval_unanchored"


def test_anchor_cli_non_tty_refuses_keygen_and_rotate(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _unset_env_key(monkeypatch)
    code = anchor_cli.main(["keygen", "--key-id", "k1"], is_tty=False)
    assert code == 2
    assert not anchor.approval_keys_path().exists()
    code = anchor_cli.main(["rotate", "--to", "k1"], is_tty=False)
    assert code == 2


def test_cli_verify_anchor_command(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    code = cli.main(["verify-anchor"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert payload["ok"] is True
    assert payload["data"]["valid"] is True


def test_anchor_cli_verify_approval_full_chain_head_not_presence_only(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    assert anchor_cli.main(["verify", "apr-001"]) == 0
    head_path = anchor.head_path()
    head = json.loads(head_path.read_text())
    head["mac"] = "0" * 64
    head_path.write_text(json.dumps(head), encoding="utf-8")
    assert anchor_cli.main(["verify", "apr-001"]) == 1
    # restore head file/evidence missing still fails full verify
    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    seed_phase2(env2, approval_id="apr-001")
    anchor.evidence_head_path().unlink()
    assert anchor_cli.main(["verify", "apr-001"]) == 1
