"""Phase 2 config validation, fail-closed defaults and G1-G7 gate status tests."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import (  # noqa: E402
    configure_phase2,
    ensure_self_test,
    make_env,
    seed_phase2,
    update_phase2_config,
)

from axis_mcp.outreach import config as config_mod, gates, send  # noqa: E402


def test_missing_or_invalid_config_is_fail_closed(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    assert config_mod.load_send_config_state() == (None, "config_missing")
    assert config_mod.kill_switch_engaged(None) is True
    (env.outreach / "send-config.json").write_text("{broken", encoding="utf-8")
    assert config_mod.load_send_config_state() == (None, "config_invalid")
    assert config_mod.kill_switch_engaged(None) is True
    # KILL_SWITCH stat error is treated as engaged (fail-closed)
    monkeypatch.setattr(
        config_mod.os,
        "stat",
        lambda path: (_ for _ in ()).throw(PermissionError("denied")),
    )
    assert config_mod.kill_switch_file_engaged() is True


def test_validate_defaults_are_safe_when_fields_absent(tmp_path, monkeypatch):
    cleaned, problems = config_mod.validate_send_config(
        {
            "version": 1,
            "phase2": {},
            "gates": {},
            "mailbox": {
                "adapter": "none",
                "credential_source": "env",
                "from_address": None,
            },
        }
    )
    assert cleaned is not None and problems == []
    assert cleaned["phase2"]["send_enabled"] is False
    assert cleaned["phase2"]["receive_enabled"] is False
    assert cleaned["phase2"]["triage_enabled"] is False
    assert cleaned["phase2"]["kill_switch"]["engaged"] is True
    assert cleaned["phase2"]["caps"] == {
        "per_day_total": 10,
        "per_domain_per_day": 1,
        "per_approval_attempts": 1,
        "soft_bounce_limit": 2,
    }
    assert cleaned["phase2"]["quiet_hours"] == {
        "enabled": True,
        "start": "18:00",
        "end": "09:00",
        "tz": "Asia/Bangkok",
        "weekdays_only": True,
    }
    assert cleaned["phase2"]["approval_max_age_hours"] == 72
    assert cleaned["phase2"]["stale_send_minutes"] == 10


def test_validate_rejects_unknown_and_bad_fields(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    base = json.loads((env.outreach / "send-config.json").read_text())

    def check(mutator):
        doc = json.loads(json.dumps(base))
        mutator(doc)
        cleaned, problems = config_mod.validate_send_config(doc)
        assert cleaned is None and problems

    check(lambda d: d.__setitem__("bogus", 1))
    check(lambda d: d.__setitem__("version", 2))
    check(lambda d: d["phase2"].__setitem__("send_enabled", "yes"))
    check(lambda d: d["phase2"]["caps"].__setitem__("per_day_total", 0))
    check(lambda d: d["phase2"]["quiet_hours"].__setitem__("start", "25:00"))
    check(lambda d: d["phase2"]["quiet_hours"].__setitem__("tz", "Not/AZone"))
    check(lambda d: d["mailbox"].__setitem__("adapter", "gmail_api"))
    check(lambda d: d["mailbox"].__setitem__("from_address", "not-an-email"))
    check(lambda d: d["gates"].__setitem__("unknown_gate", "x"))
    cleaned, problems = config_mod.validate_send_config(base)
    assert cleaned is not None and problems == []


def test_quiet_hours_and_day_bounds():
    from datetime import datetime, timezone

    quiet = {
        "enabled": True,
        "start": "18:00",
        "end": "09:00",
        "tz": "Asia/Bangkok",
        "weekdays_only": True,
    }
    monday_10 = datetime(2026, 12, 21, 3, 0, tzinfo=timezone.utc)  # 10:00 ICT Mon
    monday_20 = datetime(2026, 12, 21, 13, 0, tzinfo=timezone.utc)  # 20:00 ICT Mon
    saturday_10 = datetime(2026, 12, 26, 3, 0, tzinfo=timezone.utc)
    assert config_mod.quiet_hours_blocked(monday_10, quiet) is False
    assert config_mod.quiet_hours_blocked(monday_20, quiet) is True
    assert config_mod.quiet_hours_blocked(saturday_10, quiet) is True
    start, end = config_mod.local_day_bounds(monday_10, "Asia/Bangkok")
    assert start.isoformat() == "2026-12-21T00:00:00+07:00"
    assert end.isoformat() == "2026-12-22T00:00:00+07:00"


def test_gates_status_all_pass_and_each_failure(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    ensure_self_test(env, monkeypatch)
    config = config_mod.load_send_config()
    summary = gates.gates_summary(config)
    assert summary["all_ok"] is True, summary
    assert [row["gate"] for row in summary["gates"]] == [
        "G1",
        "G2",
        "G3",
        "G4",
        "G5",
        "G6",
        "G7",
    ]

    def failing_code(mutator) -> str:
        doc = json.loads((env.outreach / "send-config.json").read_text())
        mutator(doc)
        cleaned, problems = config_mod.validate_send_config(doc)
        assert cleaned is not None, problems
        summary2 = gates.gates_summary(cleaned)
        return summary2["first_failure_code"] or ""

    assert (
        failing_code(lambda d: d["gates"].__setitem__("legal_counsel_ref", None))
        == "gate_g1_legal_counsel"
    )
    assert (
        failing_code(
            lambda d: d["gates"].__setitem__(
                "owner_email_source_attestation_ref", "/nonexistent"
            )
        )
        == "gate_g2_email_source"
    )
    assert (
        failing_code(lambda d: d["mailbox"].__setitem__("adapter", "none"))
        == "gate_g3_mailbox_auth"
    )
    assert (
        failing_code(lambda d: d["gates"].__setitem__("clean_room_signoff_ref", None))
        == "gate_g4_clean_room"
    )
    assert (
        failing_code(lambda d: d["gates"].__setitem__("anchor_key_id", "k9"))
        == "gate_g5_anchor_key"
    )
    assert (
        failing_code(lambda d: d["gates"].__setitem__("owner_self_test_send_id", None))
        == "gate_g6_owner_self_test"
    )
    assert (
        failing_code(lambda d: d["phase2"].__setitem__("allowed_operators", []))
        == "gate_g7_owner_opt_in"
    )


def test_gates_status_lists_ok_and_fail_with_codes(tmp_path, monkeypatch, capsys):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    assert send.main(["gates"], user=env.operator) == 0
    raw = capsys.readouterr().out
    assert "✅" in raw and "❌" in raw
    payload = json.loads(raw)
    data = payload["data"]
    assert data["all_gates_ok"] is False
    by_gate = {row["gate"]: row for row in data["gates"]}
    assert (
        by_gate["G6"]["ok"] is False
        and by_gate["G6"]["code"] == "gate_g6_owner_self_test"
    )
    assert by_gate["G1"]["ok"] is True
    # receive status uses G1/G3/G4/G7 only
    from axis_mcp.outreach import fetch

    payload2 = fetch.receive_status_payload()["data"]
    assert payload2["receive_all_ok"] is True


def test_gate_check_exception_is_fail_closed(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(config_mod, "resolve_ref", boom)
    config = config_mod.load_send_config()
    summary = gates.gates_summary(config)
    assert summary["all_ok"] is False
    assert summary["first_failure_code"] == "gate_check_error"


def test_allowed_recipients_and_domains_validation(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    configure_phase2(env, monkeypatch)
    base = json.loads((env.outreach / "send-config.json").read_text())
    for bad in (
        lambda d: d["phase2"].__setitem__("allowed_recipients", ["not-an-email"]),
        lambda d: d["phase2"].__setitem__("allowed_recipients", "buyer@acme.test"),
        lambda d: d["phase2"].__setitem__("allowed_domains", ["bad domain"]),
        lambda d: d["phase2"].__setitem__("allowed_domains", "acme.test"),
    ):
        doc = json.loads(json.dumps(base))
        bad(doc)
        cleaned, problems = config_mod.validate_send_config(doc)
        assert cleaned is None and problems
    cleaned, problems = config_mod.validate_send_config(
        {
            **base,
            "phase2": {
                **base["phase2"],
                "allowed_recipients": ["Buyer@Acme.Test"],
                "allowed_domains": ["Example.Test"],
            },
        }
    )
    assert cleaned is not None and problems == []
    assert cleaned["phase2"]["allowed_recipients"] == ["buyer@acme.test"]
    assert cleaned["phase2"]["allowed_domains"] == ["example.test"]
