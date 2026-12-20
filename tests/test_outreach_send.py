"""Phase 2 send path tests (S1-S21, fake mailbox, no network)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import (  # noqa: E402
    BASE_BODY,
    BASE_SUBJECT,
    configure_phase2,
    contact_row,
    ensure_self_test,
    make_env,
    seed_phase2,
    set_now,
    update_phase2_config,
)

from axis_mcp.outreach import config as config_mod, gate, send, tools  # noqa: E402


def _seed_self(env):
    return seed_phase2(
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


def _last_json(text: str) -> dict:
    return json.loads(text.strip().splitlines()[-1])


def _sends_rows(env) -> list[dict]:
    path = env.outreach / "sends.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _append_sends_row(
    env, approval_id: str, event: str, ts: str, send_id: str = "snd-x", **extra
):
    row = {
        "ts": ts,
        "send_id": send_id,
        "event": event,
        "state": event.replace("send_", ""),
        "approval_id": approval_id,
        "draft_id": extra.pop("draft_id", "draft-001"),
        "draft_sha256": extra.pop("draft_sha256", "0" * 64),
        "idempotency_key": extra.pop("idempotency_key", "0" * 64),
        "attempt": 1,
        "gate_version": gate.GATE_VERSION,
        "operator": "human-tester",
        "recipient_hash": extra.pop("recipient_hash", "0" * 64),
        "domain_sha256": extra.pop("domain_sha256", "0" * 64),
    }
    row.update(extra)
    path = env.outreach / "sends.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def test_send_cli_happy_path_exact_bytes_and_privacy(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    rc = send.main(
        ["send", "apr-001"],
        is_tty=True,
        confirm=lambda: True,
        user=env.operator,
    )
    assert rc == 0
    payload = _last_json(capsys.readouterr().out)
    assert payload["ok"] is True and payload["data"]["state"] == "sent"
    sent_file = env.mailbox_dir / "sent.jsonl"
    assert sent_file.is_file()
    sent_rows = [json.loads(line) for line in sent_file.read_text().splitlines()]
    assert len(sent_rows) == 1
    assert sent_rows[0]["to"] == env.from_address
    assert sent_rows[0]["subject"] == BASE_SUBJECT
    assert sent_rows[0]["body"] == BASE_BODY  # exact approved bytes, no rewrite
    rows = _sends_rows(env)
    assert [row["event"] for row in rows] == [
        "send_queued",
        "send_started",
        "send_accepted",
    ]
    assert rows[-1]["state"] == "sent" and rows[-1]["self_test"] is True
    events = (env.outreach / "events.jsonl").read_text()
    for event_name in ("send_queued", "send_started", "send_accepted"):
        assert f'"event": "{event_name}"' in events
    # no subject/body/full email in sends/events
    combined = (env.outreach / "sends.jsonl").read_text() + events
    assert BASE_BODY not in combined
    assert BASE_SUBJECT not in combined
    assert env.from_address not in combined
    assert "a" * 64 not in combined


def test_send_disabled_config_missing_or_false(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch, send_enabled=False)
    _seed_self(env)
    result = send.preflight_send("apr-001", env.operator)
    assert result["ok"] is False and result["code"] == "send_disabled"
    assert not (env.outreach / "sends.jsonl").exists()
    assert not (env.mailbox_dir / "sent.jsonl").exists()
    (env.outreach / "send-config.json").unlink()
    result2 = send.preflight_send("apr-001", env.operator)
    assert result2["ok"] is False and result2["code"] == "send_disabled"
    (env.outreach / "send-config.json").write_text("{broken", encoding="utf-8")
    result3 = send.preflight_send("apr-001", env.operator)
    assert result3["ok"] is False and result3["code"] == "send_disabled"


def test_kill_switch_file_config_and_cli(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    config_mod.kill_switch_path().write_text("stop\n", encoding="utf-8")
    result = send.preflight_send("apr-001", env.operator)
    assert result["ok"] is False and result["code"] == "kill_switch_engaged"
    config_mod.kill_switch_path().unlink()
    update_phase2_config(
        env, lambda cfg: cfg["phase2"]["kill_switch"].__setitem__("engaged", True)
    )
    result2 = send.preflight_send("apr-001", env.operator)
    assert result2["ok"] is False and result2["code"] == "kill_switch_engaged"

    # engage works immediately even when config JSON is broken
    (env.outreach / "send-config.json").write_text("{broken", encoding="utf-8")
    rc = send.main(["kill", "engage"], user=env.operator)
    assert rc == 0 and config_mod.kill_switch_path().exists()
    result3 = send.preflight_send("apr-001", env.operator)
    assert result3["ok"] is False and result3["code"] == "kill_switch_engaged"

    # disengage refuses non-TTY and wrong operator
    assert send.main(["kill", "disengage"], is_tty=False, user=env.operator) == 2
    assert config_mod.kill_switch_path().exists()
    # restore valid config with engaged true to test disengage path
    configure_phase2(env, monkeypatch)
    config_mod.kill_switch_path().write_text("stop\n", encoding="utf-8")
    assert (
        send.main(
            ["kill", "disengage"], is_tty=True, confirm=lambda: True, user="intruder"
        )
        == 1
    )
    assert config_mod.kill_switch_path().exists()
    assert (
        send.main(
            ["kill", "disengage"], is_tty=True, confirm=lambda: True, user=env.operator
        )
        == 0
    )
    assert not config_mod.kill_switch_path().exists()
    cfg = json.loads((env.outreach / "send-config.json").read_text())
    assert cfg["phase2"]["kill_switch"]["engaged"] is False


def test_operator_allowlist_enforced(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    result = send.preflight_send("apr-001", "someone-else")
    assert result["ok"] is False and result["code"] == "operator_not_allowed"


def test_non_tty_declined_confirm_and_unknown_flag(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    assert send.main(["send", "apr-001"], is_tty=False, user=env.operator) == 2
    assert "human_required" in capsys.readouterr().out
    assert (
        send.main(
            ["send", "apr-001"], is_tty=True, confirm=lambda: False, user=env.operator
        )
        == 1
    )
    assert "cancelled" in capsys.readouterr().out
    with pytest.raises(SystemExit) as exc:
        send.main(["send", "apr-001", "--yes"], is_tty=True, user=env.operator)
    assert exc.value.code == 2
    assert not (env.outreach / "sends.jsonl").exists()


def test_approval_state_pending_rejected_revoked_and_expired(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001", approve=False)
    assert send.preflight_send("apr-001", env.operator)["code"] == "approval_invalid"

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    seed_phase2(env2, approval_id="apr-001", approve=False)
    from axis_mcp.outreach import cli

    assert cli.decide("apr-001", "rejected", "", "human-approver")[1] == 0
    assert send.preflight_send("apr-001", env2.operator)["code"] == "approval_invalid"

    env3 = make_env(tmp_path / "c", monkeypatch)
    configure_phase2(env3, monkeypatch)
    seed_phase2(env3, approval_id="apr-001", approve=True)
    assert cli.decide("apr-001", "revoked", "", "human-approver")[1] == 0
    assert send.preflight_send("apr-001", env3.operator)["code"] == "approval_invalid"

    env4 = make_env(tmp_path / "d", monkeypatch)
    configure_phase2(env4, monkeypatch)
    seed_phase2(env4, approval_id="apr-001", approve=True)
    set_now(monkeypatch, "2026-12-24T04:00:00+00:00")  # +73h
    assert send.preflight_send("apr-001", env4.operator)["code"] == "approval_expired"


def test_hash_superseded_archived_and_gate_revalidation_failures(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    outbox = json.loads((env.outreach / "outbox.json").read_text())
    outbox["drafts"][0]["body"] += " tampered"
    (env.outreach / "outbox.json").write_text(json.dumps(outbox))
    assert send.preflight_send("apr-001", env.operator)["code"] == "hash_mismatch"

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    _seed_self(env2)
    res = tools.outreach_draft_message(
        "camp-self",
        "p-self",
        "New subject",
        BASE_BODY,
        draft_id="draft-002",
        supersedes="draft-001",
    )
    assert res["ok"]
    assert send.preflight_send("apr-001", env2.operator)["code"] == "draft_superseded"

    env3 = make_env(tmp_path / "c", monkeypatch)
    configure_phase2(env3, monkeypatch)
    _seed_self(env3)
    doc = json.loads((env3.outreach / "campaigns.json").read_text())
    archived = dict(doc["campaigns"][0])
    archived["status"] = "archived"
    doc["campaigns"].append(archived)
    (env3.outreach / "campaigns.json").write_text(json.dumps(doc))
    assert send.preflight_send("apr-001", env3.operator)["code"] == "campaign_archived"

    env4 = make_env(tmp_path / "d", monkeypatch)
    configure_phase2(env4, monkeypatch)
    _seed_self(env4)
    brand_path = env4.workspace / "marketing" / "brand.json"
    brand = json.loads(brand_path.read_text())
    brand["voice"]["avoid"].append("phone only")
    brand_path.write_text(json.dumps(brand))
    assert send.preflight_send("apr-001", env4.operator)["code"] == "gate_failed"

    env5 = make_env(tmp_path / "e", monkeypatch)
    configure_phase2(env5, monkeypatch)
    _seed_self(env5)
    doc = json.loads((env5.outreach / "campaigns.json").read_text())
    stripped = dict(doc["campaigns"][0])
    stripped.pop("sender_name", None)
    stripped.pop("sender_reply_to", None)
    stripped.pop("opt_out_text", None)
    doc["campaigns"].append(stripped)
    (env5.outreach / "campaigns.json").write_text(json.dumps(doc))
    assert (
        send.preflight_send("apr-001", env5.operator)["code"]
        == "sender_identity_missing"
    )


def test_suppression_fail_closed_and_email_verified(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    assert tools.outreach_add_suppression("buyer@acme.test", "email")["ok"]
    assert send.preflight_send("apr-001", env.operator)["code"] == "suppressed"

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    seed_phase2(env2, approval_id="apr-001", email="buyer@sub.acme.test")
    assert tools.outreach_add_suppression("acme.test", "domain")["ok"]
    assert send.preflight_send("apr-001", env2.operator)["code"] == "suppressed"

    env3 = make_env(tmp_path / "c", monkeypatch)
    configure_phase2(env3, monkeypatch)
    seed_phase2(env3, approval_id="apr-001")
    (env3.outreach / "suppressions.json").unlink()
    assert send.preflight_send("apr-001", env3.operator)["code"] == "missing_data"
    (env3.outreach / "suppressions.json").write_text("{broken", encoding="utf-8")
    assert send.preflight_send("apr-001", env3.operator)["code"] == "invalid_data"
    (env3.outreach / "suppressions.json").write_text(
        json.dumps({"entries": [{"value": "x", "kind": "bogus"}]})
    )
    assert send.preflight_send("apr-001", env3.operator)["code"] == "invalid_data"

    env4 = make_env(tmp_path / "d", monkeypatch)
    configure_phase2(env4, monkeypatch)
    seed_phase2(env4, approval_id="apr-001")
    row = contact_row(
        contact_id="p-buyer",
        company_id="c-acme",
        email="buyer@acme.test",
        status="unknown",
    )
    tools.outreach_import_contacts([row])
    assert send.preflight_send("apr-001", env4.operator)["code"] == "email_not_verified"


def test_caps_per_day_total_and_attempts(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(
        env,
        monkeypatch,
        caps={
            "per_day_total": 1,
            "per_domain_per_day": 5,
            "per_approval_attempts": 1,
            "soft_bounce_limit": 2,
        },
    )
    _seed_self(env)
    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 0 and payload["ok"]
    seed_phase2(
        env,
        company_id="c-b",
        company_name="B",
        domain="b.test",
        contact_id="p-b",
        email="buyer@b.test",
        campaign_id="camp-002",
        draft_id="draft-002",
        approval_id="apr-002",
    )
    assert send.preflight_send("apr-002", env.operator)["code"] == "cap_day_total"


def test_caps_per_domain_per_day_and_next_calendar_day(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(
        env,
        monkeypatch,
        caps={
            "per_day_total": 10,
            "per_domain_per_day": 1,
            "per_approval_attempts": 1,
            "soft_bounce_limit": 2,
        },
        allowed_domains=["acme.test"],
    )
    ensure_self_test(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 0 and payload["ok"], payload
    seed_phase2(
        env,
        campaign_id="camp-002",
        draft_id="draft-002",
        approval_id="apr-002",
        body=BASE_BODY,
    )
    assert send.preflight_send("apr-002", env.operator)["code"] == "cap_domain_day"
    set_now(monkeypatch, "2026-12-22T03:00:00+00:00")  # next weekday
    result = send.preflight_send("apr-002", env.operator)
    assert result["ok"] is True, result


def test_quiet_hours_window_weekend_and_allowed_time(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    assert send.preflight_send("apr-001", env.operator)["ok"] is True
    set_now(monkeypatch, "2026-12-21T13:00:00+00:00")  # Mon 20:00 Bangkok
    assert send.preflight_send("apr-001", env.operator)["code"] == "quiet_hours"

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(
        env2, monkeypatch, now="2026-12-26T03:00:00+00:00"
    )  # Sat 10:00 ICT
    _seed_self(env2)
    assert send.preflight_send("apr-001", env2.operator)["code"] == "quiet_hours"


def test_idempotency_states_and_stale_sends(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    _append_sends_row(env, "apr-001", "send_queued", "2026-12-21T03:00:00+00:00")
    assert send.preflight_send("apr-001", env.operator)["code"] == "send_in_progress"

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    _seed_self(env2)
    _append_sends_row(env2, "apr-001", "send_unknown", "2026-12-21T03:00:00+00:00")
    assert (
        send.preflight_send("apr-001", env2.operator)["code"]
        == "send_unknown_unresolved"
    )

    env3 = make_env(tmp_path / "c", monkeypatch)
    configure_phase2(env3, monkeypatch)
    _seed_self(env3)
    _append_sends_row(env3, "apr-001", "send_started", "2026-12-21T02:40:00+00:00")
    assert (
        send.preflight_send("apr-001", env3.operator)["code"]
        == "send_unknown_unresolved"
    )

    env4 = make_env(tmp_path / "d", monkeypatch)
    configure_phase2(env4, monkeypatch)
    _seed_self(env4)
    _append_sends_row(env4, "apr-001", "send_queued", "2026-12-21T02:40:00+00:00")
    assert (
        send.preflight_send("apr-001", env4.operator)["code"]
        == "send_unknown_unresolved"
    )


def test_adapter_failure_records_failed_and_no_auto_retry(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    (env.mailbox_dir / "fake-behavior.json").write_text(
        json.dumps(
            {
                "send": {
                    "mode": "fail",
                    "error_code": "rejected_recipient",
                    "retryable": False,
                }
            }
        )
    )
    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 1 and payload["code"] == "send_failed"
    rows = _sends_rows(env)
    assert [row["event"] for row in rows] == [
        "send_queued",
        "send_started",
        "send_failed",
    ]
    assert rows[-1]["error_code"] == "rejected_recipient"
    result = send.preflight_send("apr-001", env.operator)
    assert result["code"] == "attempts_exhausted"


def test_adapter_timeout_unknown_and_human_resolution(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    (env.mailbox_dir / "fake-behavior.json").write_text(
        json.dumps({"send": {"mode": "timeout"}})
    )
    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 1 and payload["code"] == "send_unknown"
    send_id = payload["error"]["details"]["send_id"]
    rows = _sends_rows(env)
    assert rows[-1]["event"] == "send_unknown" and rows[-1]["state"] == "unknown"
    assert (
        send.preflight_send("apr-001", env.operator)["code"]
        == "send_unknown_unresolved"
    )
    rc = send.main(
        ["resolve", send_id, "not-sent", "--note", "confirmed absent"],
        is_tty=True,
        confirm=lambda: True,
        user=env.operator,
    )
    assert rc == 0
    rows = _sends_rows(env)
    assert (
        rows[-1]["event"] == "send_resolved"
        and rows[-1]["state"] == "resolved_not_sent"
    )
    assert send.preflight_send("apr-001", env.operator)["code"] == "attempts_exhausted"

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    _seed_self(env2)
    (env2.mailbox_dir / "fake-behavior.json").write_text(
        json.dumps({"send": {"mode": "timeout"}})
    )
    payload2, _ = send.execute_send("apr-001", env2.operator)
    send_id2 = payload2["error"]["details"]["send_id"]
    assert (
        send.main(
            ["resolve", send_id2, "sent", "--note", "found in sent"],
            is_tty=True,
            confirm=lambda: True,
            user=env2.operator,
        )
        == 0
    )
    assert send.preflight_send("apr-001", env2.operator)["code"] == "already_sent"


def test_already_sent_idempotency(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 0 and payload["ok"]
    assert send.preflight_send("apr-001", env.operator)["code"] == "already_sent"


def test_hard_bounce_suppression_and_soft_bounce_limit(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(
        env,
        monkeypatch,
        caps={
            "per_day_total": 10,
            "per_domain_per_day": 5,
            "per_approval_attempts": 1,
            "soft_bounce_limit": 2,
        },
        allowed_domains=["acme.test"],
    )
    ensure_self_test(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 0 and payload["ok"]
    send_id = payload["data"]["send_id"]
    # soft bounce twice -> limit blocks next send to same contact
    for _ in range(2):
        soft_payload, soft_code = send.record_bounce(send_id, "soft", env.operator)
        assert soft_code == 0 and soft_payload["ok"]
    seed_phase2(
        env,
        campaign_id="camp-002",
        draft_id="draft-002",
        approval_id="apr-002",
        body=BASE_BODY,
    )
    assert send.preflight_send("apr-002", env.operator)["code"] == "soft_bounce_limit"
    # hard bounce appends suppression immediately (fail-safe)
    hard_payload, hard_code = send.record_bounce(send_id, "hard", env.operator)
    assert hard_code == 0 and hard_payload["ok"]
    entries = json.loads((env.outreach / "suppressions.json").read_text())["entries"]
    assert any(
        row["value"] == "buyer@acme.test" and row.get("reason") == "hard_bounce"
        for row in entries
    )
    assert any(
        '"event": "suppression_added"' in line
        for line in (env.outreach / "events.jsonl").read_text().splitlines()
    )
    assert send.preflight_send("apr-002", env.operator)["code"] == "suppressed"


def test_bounce_cli_requires_tty_operator_and_confirm(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    ensure_self_test(env, monkeypatch)
    send_id = env.self_test_send_id
    assert send.main(["bounce", send_id, "soft"], is_tty=False, user=env.operator) == 2
    assert (
        send.main(
            ["bounce", send_id, "soft"],
            is_tty=True,
            confirm=lambda: False,
            user=env.operator,
        )
        == 1
    )
    assert (
        send.main(
            ["bounce", send_id, "soft"],
            is_tty=True,
            confirm=lambda: True,
            user="intruder",
        )
        == 1
    )
    assert (
        send.main(
            ["bounce", send_id, "soft"],
            is_tty=True,
            confirm=lambda: True,
            user=env.operator,
        )
        == 0
    )


def test_plan_status_gates_and_missing_gate_ref(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    assert send.main(["gates"], user=env.operator) == 0
    gates_payload = _last_json(capsys.readouterr().out)
    by_gate = {row["gate"]: row for row in gates_payload["data"]["gates"]}
    assert by_gate["G1"]["ok"] and by_gate["G5"]["ok"] and by_gate["G7"]["ok"]
    assert by_gate["G6"]["ok"] is False  # self-test not yet recorded

    assert send.main(["plan", "apr-001"], user=env.operator) == 0
    plan_payload = _last_json(capsys.readouterr().out)
    assert plan_payload["ok"] is True

    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 0 and payload["ok"], payload
    update_phase2_config(
        env,
        lambda cfg: cfg["gates"].__setitem__(
            "owner_self_test_send_id", payload["data"]["send_id"]
        ),
    )
    assert send.main(["status", "--gates"], user=env.operator) == 0
    status_payload = _last_json(capsys.readouterr().out)
    assert status_payload["data"]["all_gates_ok"] is True

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch)
    _seed_self(env2)
    env2.phase2_refs["legal"].unlink()
    assert (
        send.preflight_send("apr-001", env2.operator)["code"] == "gate_g1_legal_counsel"
    )
    env3 = make_env(tmp_path / "c", monkeypatch)
    configure_phase2(env3, monkeypatch)
    _seed_self(env3)
    env3.phase2_refs["clean"].unlink()
    assert send.preflight_send("apr-001", env3.operator)["code"] == "gate_g4_clean_room"


def test_adapter_none_and_live_opt_in_refusals(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch, adapter="none")
    _seed_self(env)
    assert send.preflight_send("apr-001", env.operator)["code"] == "adapter_disabled"
    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch, adapter="imap_smtp")
    _seed_self(env2)
    monkeypatch.delenv("SOLOCORP_OUTREACH_LIVE", raising=False)
    assert send.preflight_send("apr-001", env2.operator)["code"] == "live_disabled"


def test_send_lock_prevents_overlapping_double_send(tmp_path, monkeypatch):
    import threading
    import time
    from axis_mcp.outreach import mailbox

    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    calls = []
    original = mailbox.FakeAdapter.send

    def slow_send(self, message):
        calls.append(message.to_address)
        time.sleep(0.25)
        return original(self, message)

    monkeypatch.setattr(mailbox.FakeAdapter, "send", slow_send)
    barrier = threading.Barrier(2)
    results = []

    def worker():
        barrier.wait()
        results.append(send.execute_send("apr-001", env.operator))

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    codes = sorted(code for _payload, code in results)
    assert codes == [0, 1]
    assert len(calls) == 1, "overlapping send invoked adapter more than once"
    accepted = [row for row in _sends_rows(env) if row["event"] == "send_accepted"]
    assert len(accepted) == 1
    failed_payload = next(payload for payload, code in results if code == 1)
    assert failed_payload["code"] == "already_sent"


def test_recipient_allowlist_default_owner_only_and_explicit_allow(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    ensure_self_test(env, monkeypatch)
    seed_phase2(env, approval_id="apr-001")
    result = send.preflight_send("apr-001", env.operator)
    assert result["code"] == "recipient_not_allowed"

    env2 = make_env(tmp_path / "b", monkeypatch)
    configure_phase2(env2, monkeypatch, allowed_recipients=["buyer@acme.test"])
    ensure_self_test(env2, monkeypatch)
    seed_phase2(env2, approval_id="apr-001")
    assert send.preflight_send("apr-001", env2.operator)["ok"] is True

    env3 = make_env(tmp_path / "c", monkeypatch)
    configure_phase2(env3, monkeypatch, allowed_domains=["acme.test"])
    ensure_self_test(env3, monkeypatch)
    seed_phase2(env3, approval_id="apr-001", email="buyer@sub.acme.test")
    assert send.preflight_send("apr-001", env3.operator)["ok"] is True


def test_send_evidence_bundle_verify_and_tamper(tmp_path, monkeypatch):
    import subprocess

    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    _seed_self(env)
    payload, code = send.execute_send("apr-001", env.operator)
    assert code == 0 and payload["ok"]
    evidence_dir = Path(payload["data"]["evidence_dir"])
    for name in ("MANIFEST.json", "result.json", "SHA256SUMS", "verify.sh"):
        assert (evidence_dir / name).is_file()
    assert str(evidence_dir).startswith(str(env.bus / "evidence" / "outreach"))
    bundle_text = "".join(
        path.read_text(encoding="utf-8")
        for path in evidence_dir.iterdir()
        if path.name != "verify.sh"
    )
    assert env.from_address not in bundle_text
    assert BASE_BODY not in bundle_text
    assert BASE_SUBJECT not in bundle_text
    verified = subprocess.run(["sh", "verify.sh"], cwd=str(evidence_dir), capture_output=True, text=True)
    assert verified.returncode == 0, verified.stderr
    (evidence_dir / "result.json").write_text(
        (evidence_dir / "result.json").read_text() + " ", encoding="utf-8"
    )
    tampered = subprocess.run(["sh", "verify.sh"], cwd=str(evidence_dir), capture_output=True, text=True)
    assert tampered.returncode != 0


def test_suppression_evidence_bundle_verify_and_tamper(tmp_path, monkeypatch):
    import subprocess

    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    result = tools.outreach_add_suppression("buyer@acme.test", "email", "requested")
    assert result["ok"]
    evidence_dir = Path(result["data"]["evidence_dir"])
    for name in ("MANIFEST.json", "result.json", "SHA256SUMS", "verify.sh"):
        assert (evidence_dir / name).is_file()
    bundle_text = "".join(
        path.read_text(encoding="utf-8")
        for path in evidence_dir.iterdir()
        if path.name != "verify.sh"
    )
    assert "buyer@acme.test" not in bundle_text
    assert "value_sha256" in bundle_text
    verified = subprocess.run(["sh", "verify.sh"], cwd=str(evidence_dir), capture_output=True, text=True)
    assert verified.returncode == 0, verified.stderr
    (evidence_dir / "MANIFEST.json").write_text(
        (evidence_dir / "MANIFEST.json").read_text() + " ", encoding="utf-8"
    )
    tampered = subprocess.run(["sh", "verify.sh"], cwd=str(evidence_dir), capture_output=True, text=True)
    assert tampered.returncode != 0


def test_resolve_uses_configured_stale_send_minutes(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch, stale_send_minutes=1)
    _append_sends_row(
        env,
        "apr-001",
        "send_queued",
        "2026-12-21T02:58:00+00:00",  # 2 minutes old > 1-minute config
        send_id="snd-stale",
    )
    rc = send.main(
        ["resolve", "snd-stale", "not-sent", "--note", "stale"],
        is_tty=True,
        confirm=lambda: True,
        user=env.operator,
    )
    assert rc == 0
    _append_sends_row(
        env,
        "apr-001",
        "send_queued",
        "2026-12-21T02:59:30+00:00",  # 30 seconds old < threshold
        send_id="snd-fresh",
    )
    rc2 = send.main(
        ["resolve", "snd-fresh", "not-sent", "--note", "fresh"],
        is_tty=True,
        confirm=lambda: True,
        user=env.operator,
    )
    assert rc2 == 1
