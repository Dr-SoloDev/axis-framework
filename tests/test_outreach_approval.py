"""AXIS Outreach approval tests: pending-only tools, hash binding, human CLI, append-only chain."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import (  # noqa: E402
    BASE_BODY,
    make_env,
    seed_all,
)

from axis_mcp.outreach import cli, gate, store, tools  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _request_ok(env, approval_id="apr-001", draft_id="draft-001"):
    draft = seed_all(env, draft_id=draft_id)
    result = tools.outreach_request_approval(draft_id, approval_id)
    assert result["ok"], result
    return draft, result["data"]


def test_request_approval_writes_pending_only_and_snapshot(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    draft, approval_data = _request_ok(env)
    approval = approval_data["approval"]
    path = env.outreach / "approvals" / "apr-001.json"
    assert path.is_file()
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["decision"] == "pending"
    assert record["approved_by"] is None and record["decided_at"] is None
    assert record["draft_sha256"] == draft["draft_sha256"]
    assert record["gate"]["verdict"] == "pass"
    assert record["gate"]["gate_version"] == gate.GATE_VERSION
    assert approval_data["pending_only"] is True and approval_data["send"] is False
    # No decision file exists and the chain is still pending.
    assert sorted(p.name for p in (env.outreach / "approvals").glob("*.json")) == [
        "apr-001.json"
    ]
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False and "approval_invalid" in validity["reasons"]


def test_request_approval_refuses_blocked_gate(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, body="Hi Owner, missing suffix and opt out.")
    result = tools.outreach_request_approval("draft-001", "apr-001")
    assert result["ok"] is False and result["code"] == "gate_failed"
    assert not (env.outreach / "approvals").exists() or not list(
        (env.outreach / "approvals").glob("*.json")
    )


def test_request_approval_refuses_hash_mismatch(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    outbox = json.loads((env.outreach / "outbox.json").read_text())
    outbox["drafts"][0]["body"] += " tampered"
    (env.outreach / "outbox.json").write_text(json.dumps(outbox), encoding="utf-8")
    result = tools.outreach_request_approval("draft-001", "apr-001")
    assert result["ok"] is False and result["code"] == "hash_mismatch"


def test_human_cli_refuses_non_tty_direct(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    code = cli.main(["approve", "apr-001"], is_tty=False, user="human-tester")
    assert code == 2
    payload = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert payload["code"] == "human_required"
    assert not list((env.outreach / "approvals").glob("*.approved.*.json"))
    body = json.loads((env.outreach / "approvals" / "apr-001.json").read_text())
    assert body["decision"] == "pending"


def test_human_cli_refuses_piped_stdin_subprocess(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    env_vars = os.environ.copy()
    result = subprocess.run(
        [sys.executable, "scripts/outreach_approve.py", "approve", "apr-001"],
        cwd=str(ROOT),
        env=env_vars,
        input="y\n",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2, (result.stdout, result.stderr)
    assert "human_required" in result.stdout
    assert not list((env.outreach / "approvals").glob("*.approved.*.json"))


def test_human_cli_unknown_flag_refused(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    result = subprocess.run(
        [
            sys.executable,
            "scripts/outreach_approve.py",
            "approve",
            "apr-001",
            "--yes",
        ],
        cwd=str(ROOT),
        env=os.environ.copy(),
        input="",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert not list((env.outreach / "approvals").glob("*.approved.*.json"))


def test_human_cli_unconfirmed_cancels(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    code = cli.main(
        ["approve", "apr-001"],
        is_tty=True,
        user="human-tester",
        confirm=lambda: False,
    )
    assert code == 1
    assert "cancelled" in capsys.readouterr().out
    assert not list((env.outreach / "approvals").glob("*.approved.*.json"))


def test_human_cli_approve_writes_hash_bound_decision_and_evidence(
    tmp_path, monkeypatch, capsys
):
    env = make_env(tmp_path, monkeypatch)
    draft, _ = _request_ok(env)
    request_path = env.outreach / "approvals" / "apr-001.json"
    request_before = request_path.read_bytes()
    events_before = (env.outreach / "events.jsonl").read_bytes()

    code = cli.main(
        ["approve", "apr-001", "--note", "ok to use"],
        is_tty=True,
        user="human-tester",
        confirm=lambda: True,
    )
    assert code == 0
    out = capsys.readouterr().out
    payload = json.loads(out.splitlines()[-1])
    record = payload["data"]["approval"]
    assert record["decision"] == "approved"
    assert record["approved_by"] == "human-tester"
    assert record["draft_sha256"] == draft["draft_sha256"]
    assert record["note"] == "ok to use"
    assert record["decision_seq"] == 1
    decision_path = env.outreach / "approvals" / "apr-001.approved.1.json"
    assert decision_path.is_file()
    # Append-only: request untouched, events only grew.
    assert request_path.read_bytes() == request_before
    events_after = (env.outreach / "events.jsonl").read_bytes()
    assert events_after.startswith(events_before)
    new_events = [
        json.loads(line)
        for line in events_after[len(events_before) :].splitlines()
        if line.strip()
    ]
    assert [event["event"] for event in new_events] == ["approval_decided"]
    assert new_events[0]["ids"]["decision"] == "approved"

    validity = gate.check_approval("apr-001")
    assert validity["valid"] is True, validity
    assert validity["send"] is False
    # Approval never means sent.
    status = tools.outreach_campaign_status("camp-001")["data"]
    assert status["drafts"][0]["state"] == "approved"
    assert status["drafts"][0]["sent_externally"] is False
    assert 'sent_externally": true' not in json.dumps(status)

    evidence_dir = Path(payload["data"]["evidence_dir"])
    for name in (
        "MANIFEST.json",
        "gate.json",
        "decision.json",
        "SHA256SUMS",
        "verify.sh",
    ):
        assert (evidence_dir / name).is_file()
    manifest = json.loads((evidence_dir / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["who"] == "human-tester"
    assert manifest["contact_email_sha256"].startswith("sha256:")
    assert "human-tester" in manifest["what"] or manifest["who"] == "human-tester"
    # Evidence does not leak the full email address.
    all_text = "".join(
        (evidence_dir / name).read_text(encoding="utf-8")
        for name in ("MANIFEST.json", "decision.json", "gate.json")
    )
    assert "owner@acme.test" not in all_text
    verify_payload, verify_code = cli.verify_evidence(str(evidence_dir))
    assert verify_code == 0 and verify_payload["ok"] is True


def test_human_cli_maker_cannot_check(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    code = cli.main(
        ["approve", "apr-001"], is_tty=True, user="outreach-mcp", confirm=lambda: True
    )
    assert code == 1
    assert "maker_cannot_check" in capsys.readouterr().out
    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_all(env2)
    assert tools.outreach_request_approval(
        "draft-001", "apr-002", requested_by="agent-x"
    )["ok"]
    code = cli.main(
        ["approve", "apr-002"], is_tty=True, user="agent-x", confirm=lambda: True
    )
    assert code == 1
    assert "maker_cannot_check" in capsys.readouterr().out


def test_tamper_draft_after_approval_blocks_validity(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    assert gate.check_approval("apr-001")["valid"] is True
    outbox = json.loads((env.outreach / "outbox.json").read_text())
    outbox["drafts"][0]["body"] += " changed after approval"
    (env.outreach / "outbox.json").write_text(json.dumps(outbox), encoding="utf-8")
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False
    assert "hash_mismatch" in validity["reasons"]


def test_tamper_decision_record_breaks_chain(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    path = env.outreach / "approvals" / "apr-001.approved.1.json"
    record = json.loads(path.read_text())
    record["approved_by"] = "someone-else"
    path.write_text(json.dumps(record), encoding="utf-8")
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False
    assert "approval_chain_invalid" in validity["reasons"]


def test_tamper_decision_draft_sha_blocks(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    path = env.outreach / "approvals" / "apr-001.approved.1.json"
    record = json.loads(path.read_text())
    record["draft_sha256"] = "0" * 64
    path.write_text(json.dumps(record), encoding="utf-8")
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False
    assert "hash_mismatch" in validity["reasons"]


def test_decisions_append_only_and_revoke_creates_new_record(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    first_path = env.outreach / "approvals" / "apr-001.approved.1.json"
    first_bytes = first_path.read_bytes()
    code = cli.main(
        ["revoke", "apr-001", "--note", "changed mind"],
        is_tty=True,
        user="human-tester",
        confirm=lambda: True,
    )
    assert code == 0
    assert first_path.read_bytes() == first_bytes
    second_path = env.outreach / "approvals" / "apr-001.revoked.2.json"
    assert second_path.is_file()
    second = json.loads(second_path.read_text())
    assert second["decision_seq"] == 2
    assert second["previous_decision_sha256"] == hashlib.sha256(first_bytes).hexdigest()
    assert (
        second["request_sha256"]
        == hashlib.sha256(
            (env.outreach / "approvals" / "apr-001.json").read_bytes()
        ).hexdigest()
    )
    entry = store.get_approval("apr-001")
    assert entry["chain_ok"] is True
    assert entry["effective"]["decision"] == "revoked"
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False and "approval_invalid" in validity["reasons"]


def test_reject_then_cannot_approve(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["reject", "apr-001", "--note", "not now"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    payload = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert payload["data"]["approval"]["decision"] == "rejected"
    code = cli.main(
        ["approve", "apr-001"], is_tty=True, user="human-tester", confirm=lambda: True
    )
    assert code == 1
    out = capsys.readouterr().out
    assert "invalid_state" in out


def test_revoke_requires_approved(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    code = cli.main(
        ["revoke", "apr-001"], is_tty=True, user="human-tester", confirm=lambda: True
    )
    assert code == 1
    assert "invalid_state" in capsys.readouterr().out


def test_evidence_verify_detects_tamper(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    payload = json.loads(capsys.readouterr().out.splitlines()[-1])
    evidence_dir = Path(payload["data"]["evidence_dir"])
    manifest = evidence_dir / "MANIFEST.json"
    manifest.write_text(manifest.read_text(encoding="utf-8") + " ", encoding="utf-8")
    result, code = cli.verify_evidence(str(evidence_dir))
    assert code == 1 and result["ok"] is False
    assert result["error"]["details"]["mismatches"][0]["file"] == "MANIFEST.json"


def test_approval_for_superseded_or_archived_contact_is_blocked(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    outbox = json.loads((env.outreach / "outbox.json").read_text())
    sup = dict(outbox["drafts"][0])
    sup["draft_id"] = "draft-002"
    sup["supersedes"] = "draft-001"
    sup["subject"] = "New subject"
    sup["draft_sha256"] = store.draft_sha256(sup["subject"], sup["body"])
    outbox["drafts"].append(sup)
    (env.outreach / "outbox.json").write_text(json.dumps(outbox), encoding="utf-8")
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False and "draft_superseded" in validity["reasons"]

    # Suppression added after approval also invalidates.
    env2 = make_env(tmp_path / "b", monkeypatch)
    _request_ok(env2)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    assert tools.outreach_add_suppression("owner@acme.test", "email")["ok"]
    validity2 = gate.check_approval("apr-001")
    assert validity2["valid"] is False and "suppressed" in validity2["reasons"]


def _approve_then_revoke(env):
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    assert (
        cli.main(
            ["revoke", "apr-001", "--note", "revoked"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )


def test_deleted_revoked_decision_file_cannot_resurrect_approval(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _approve_then_revoke(env)
    before = gate.check_approval("apr-001")
    assert before["valid"] is False and "approval_invalid" in before["reasons"]
    (env.outreach / "approvals" / "apr-001.revoked.2.json").unlink()
    after = gate.check_approval("apr-001")
    assert after["valid"] is False
    assert "approval_chain_invalid" in after["reasons"]


def test_deleted_approval_decided_event_cannot_be_hidden(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _approve_then_revoke(env)
    events_path = env.outreach / "events.jsonl"
    kept = []
    for line in events_path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if (
            row.get("event") == "approval_decided"
            and row.get("ids", {}).get("decision") == "revoked"
        ):
            continue
        kept.append(line)
    events_path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False
    assert "approval_chain_invalid" in validity["reasons"]


def test_missing_or_corrupt_events_file_fails_closed(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    events_path = env.outreach / "events.jsonl"
    original = events_path.read_text(encoding="utf-8")
    events_path.write_text(original + "{broken\n", encoding="utf-8")
    corrupt = gate.check_approval("apr-001")
    assert corrupt["valid"] is False
    assert "approval_chain_invalid" in corrupt["reasons"]
    events_path.unlink()
    missing = gate.check_approval("apr-001")
    assert missing["valid"] is False
    assert "approval_chain_invalid" in missing["reasons"]


def test_forged_decision_with_recomputed_self_hash_is_rejected(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    assert (
        cli.main(
            ["approve", "apr-001"],
            is_tty=True,
            user="human-tester",
            confirm=lambda: True,
        )
        == 0
    )
    path = env.outreach / "approvals" / "apr-001.approved.1.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["approved_by"] = "forged-human"
    record["record_sha256"] = store.approval_record_hash(record)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False
    assert "approval_chain_invalid" in validity["reasons"]


def test_hand_forged_decision_without_event_is_rejected(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    _request_ok(env)
    request_path = env.outreach / "approvals" / "apr-001.json"
    request = json.loads(request_path.read_text(encoding="utf-8"))
    request_sha = hashlib.sha256(request_path.read_bytes()).hexdigest()
    record = {
        "approval_id": "apr-001",
        "campaign_id": request["campaign_id"],
        "draft_id": request["draft_id"],
        "draft_sha256": request["draft_sha256"],
        "decision": "approved",
        "requested_at": request["requested_at"],
        "requested_by": request["requested_by"],
        "gate": request["gate"],
        "decided_at": "2026-12-20T10:00:00+00:00",
        "approved_by": "forged-human",
        "note": "",
        "decision_seq": 1,
        "request_sha256": request_sha,
        "previous_decision_sha256": request_sha,
    }
    record["record_sha256"] = store.approval_record_hash(record)
    (env.outreach / "approvals" / "apr-001.approved.1.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    validity = gate.check_approval("apr-001")
    assert validity["valid"] is False
    assert "approval_chain_invalid" in validity["reasons"]
