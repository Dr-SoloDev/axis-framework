"""AXIS Outreach store, validation, dedupe/DNC and append-only tests."""

from __future__ import annotations

import hashlib
import json
import sys
import unicodedata
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import (  # noqa: E402
    BASE_BODY,
    BASE_SUBJECT,
    campaign_row,
    company_row,
    contact_row,
    make_env,
    seed_all,
    seed_campaign,
    seed_company,
    seed_contact,
    signal_row,
)

from axis_mcp.outreach import store, tools  # noqa: E402


def test_id_rejects_traversal_and_uppercase(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    for bad_id in ("../escape", "UPPER", "has space", "a/b", ""):
        row = company_row(company_id=bad_id)
        result = tools.outreach_import_companies([row])
        assert result["ok"] is True
        assert result["data"]["accepted"] == 0
        assert result["data"]["rejected"][0]["reason_code"] in (
            "invalid_id",
            "missing_field",
        )
    assert not (env.outreach / "companies.jsonl").exists()


def test_source_url_required_and_http_only(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    row = company_row()
    del row["source_url"]
    result = tools.outreach_import_companies([row])
    assert result["data"]["rejected"][0]["reason_code"] == "missing_source"
    row = company_row()
    row["source_url"] = "ftp://acme.test/file"
    result = tools.outreach_import_companies([row])
    assert result["data"]["rejected"][0]["reason_code"] == "invalid_source_url"
    assert not (env.outreach / "companies.jsonl").exists()


def test_buddhist_era_timestamp_is_converted(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    row = company_row()
    row["observed_at"] = "2569-12-20T09:00:00+07:00"
    result = tools.outreach_import_companies([row])
    assert result["data"]["accepted"] == 1
    stored = json.loads((env.outreach / "companies.jsonl").read_text().splitlines()[0])
    assert stored["observed_at"].startswith("2026-12-20T02:00:00")
    assert store.parse_timestamp("2569-12-20T09:00:00+07:00").year == 2026
    assert store.parse_timestamp("2026-12-20T09:00:00") is None


def test_secret_key_rejected_on_import_and_load(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    row = company_row()
    row["password"] = "hunter2"
    result = tools.outreach_import_companies([row])
    assert result["data"]["rejected"][0]["reason_code"] == "secret_field"
    (env.outreach / "companies.jsonl").write_text(
        json.dumps(company_row()) + "\n", encoding="utf-8"
    )
    # Simulate a file with a secret key inserted later: loader must refuse it.
    rows = [company_row()]
    rows[0]["api_key"] = "sk-test-1234567890"
    (env.outreach / "companies.jsonl").write_text(
        json.dumps(rows[0]) + "\n", encoding="utf-8"
    )
    with pytest.raises(store.OutreachError) as exc:
        store.load_companies()
    assert exc.value.code == "invalid_data"


def test_mixed_import_rejects_bad_rows_without_silent_drop(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    bad = company_row(company_id="c-bad")
    bad["name"] = ""
    good = company_row(company_id="c-good", domain="good.test")
    result = tools.outreach_import_companies([bad, good, "not-a-dict"])
    data = result["data"]
    assert data["accepted"] == 1
    assert [item["row"] for item in data["rejected"]] == [0, 2]
    assert data["rejected"][0]["reason_code"] == "missing_field"
    assert data["rejected"][1]["reason_code"] == "invalid_row"
    lines = (env.outreach / "companies.jsonl").read_text().strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["id"] == "c-good"


def test_duplicate_id_supersedes_and_append_only(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    companies_path = env.outreach / "companies.jsonl"
    before = companies_path.read_bytes()
    update = company_row(name="Acme Renamed")
    result = tools.outreach_import_companies([update])
    assert result["data"]["accepted"] == 1
    raw = companies_path.read_bytes()
    assert raw[: len(before)] == before
    assert len(raw) > len(before)
    listed = tools.outreach_list_companies()["data"]["companies"]
    assert len(listed) == 1 and listed[0]["name"] == "Acme Renamed"


def test_duplicate_domain_rejected_for_other_id(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    result = tools.outreach_import_companies(
        [company_row(company_id="c-other", name="Other", domain="acme.test")]
    )
    assert result["data"]["accepted"] == 0
    assert result["data"]["rejected"][0]["reason_code"] == "duplicate_domain"


def test_contact_requires_known_company_and_lowercases_email(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    result = tools.outreach_import_contacts([contact_row()])
    assert result["ok"] is False and result["code"] == "missing_data"
    seed_company(env)
    bad = contact_row(contact_id="p-bad", company_id="c-missing")
    good = contact_row(email="Owner@Acme.Test")
    result = tools.outreach_import_contacts([bad, good])
    assert result["data"]["accepted"] == 1
    assert result["data"]["rejected"][0]["reason_code"] == "unknown_company"
    stored = json.loads((env.outreach / "contacts.jsonl").read_text().splitlines()[0])
    assert stored["email"] == "owner@acme.test"


def test_contact_duplicate_email_rejected_and_same_id_supersedes(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    seed_contact(env)
    dup = contact_row(contact_id="p-acme-2", email="owner@acme.test")
    result = tools.outreach_import_contacts([dup])
    assert result["data"]["rejected"][0]["reason_code"] == "duplicate_contact"
    same = contact_row(contact_id="p-acme-1", name="Owner Updated")
    result = tools.outreach_import_contacts([same])
    assert result["data"]["accepted"] == 1
    items = tools.outreach_list_contacts()["data"]["contacts"]
    assert len(items) == 1 and items[0]["name"] == "Owner Updated"


def test_suppressed_contact_skipped_and_never_stored(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    assert tools.outreach_add_suppression("owner@acme.test", "email", "asked to stop")[
        "ok"
    ]
    result = tools.outreach_import_contacts([contact_row()])
    data = result["data"]
    assert data["accepted"] == 0 and data["suppressed"] == 1
    assert data["rejected"][0]["reason_code"] == "suppressed"
    assert not (env.outreach / "contacts.jsonl").exists()


def test_suppressed_subdomain_at_import(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    assert tools.outreach_add_suppression("acme.test", "domain", "company DNC")["ok"]
    result = tools.outreach_import_contacts([contact_row(email="owner@sub.acme.test")])
    assert result["data"]["accepted"] == 0 and result["data"]["suppressed"] == 1


def test_contact_import_fail_closed_when_suppressions_missing(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    (env.outreach / "suppressions.json").unlink()
    result = tools.outreach_import_contacts([contact_row()])
    assert result["ok"] is False and result["code"] == "missing_data"


def test_verified_without_source_is_downgraded_to_unknown(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    row = contact_row()
    del row["verified_source"]
    result = tools.outreach_import_contacts([row])
    assert result["data"]["accepted"] == 1
    assert result["data"]["warnings"][0]["code"] == "verification_downgraded"
    stored = tools.outreach_list_contacts()["data"]["contacts"][0]
    assert stored["email_status"] == "unknown"


def test_failed_write_does_not_append_anything(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    result = tools.outreach_import_companies([company_row(company_id="BAD ID")])
    assert result["data"]["accepted"] == 0
    assert not (env.outreach / "companies.jsonl").exists()
    assert not (env.outreach / "events.jsonl").exists()


def test_signal_unknown_code_and_forced_false(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    bad = tools.outreach_record_signal(signal_row(code="NOT_IN_CATALOG"))
    assert bad["ok"] is False
    assert bad["code"] == "invalid_data"
    assert bad["error"]["details"]["reason_code"] == "unknown_signal_code"
    ok = tools.outreach_record_signal(signal_row(confirmed=True))
    assert ok["ok"] is True
    assert ok["data"]["signal"]["confirmed"] is False
    assert ok["data"]["warnings"][0]["code"] == "confirmed_forced_false"
    stored = tools.outreach_list_signals()["data"]["signals"]
    assert stored[0]["confirmed"] is False


def test_signal_missing_source_or_time_rejected(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    row = signal_row()
    row["source_url"] = ""
    bad = tools.outreach_record_signal(row)
    assert bad["error"]["details"]["reason_code"] == "missing_source"
    row = signal_row()
    row["observed_at"] = "2026-12-20T09:00:00"  # no timezone
    bad = tools.outreach_record_signal(row)
    assert bad["error"]["details"]["reason_code"] == "invalid_timestamp"


def test_record_signal_missing_catalog_is_missing_data(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    (env.workspace / "sales" / "signals.json").unlink()
    result = tools.outreach_record_signal(signal_row())
    assert result["ok"] is False and result["code"] == "missing_data"


def test_campaign_channel_and_brief_validation(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    result = tools.outreach_create_campaign(campaign_row(channel="sms"))
    assert result["ok"] is False and result["code"] == "unsupported_channel"
    result = tools.outreach_create_campaign(
        campaign_row(brief_ref="marketing/briefs/missing.md")
    )
    assert result["ok"] is False and result["code"] == "missing_data"
    result = tools.outreach_create_campaign(campaign_row(status="active"))
    assert result["ok"] is False and result["code"] == "invalid_status"


def test_campaign_accepts_delta_fields_and_never_copies_brief(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    env.write_brief("marketing/briefs/b1.md", "SECRET BRIEF BODY with claim 42")
    result = tools.outreach_create_campaign(
        campaign_row(
            brief_ref="marketing/briefs/b1.md",
            opt_out_text="Reply STOP to opt out",
            sender_name="AXIS Team",
            sender_reply_to="hello@axis.test",
        )
    )
    assert result["ok"] is True
    campaign = result["data"]["campaign"]
    assert campaign["opt_out_text"] == "Reply STOP to opt out"
    raw = (env.outreach / "campaigns.json").read_text(encoding="utf-8")
    assert "SECRET BRIEF BODY" not in raw


def test_draft_hash_formula_and_nfc(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    stored = json.loads((env.outreach / "outbox.json").read_text())["drafts"][0]
    outbox = store.load_outbox()["by_id"][stored["draft_id"]]
    # NFC: decomposed accent in subject/body hashes the same as composed.
    subject = unicodedata.normalize("NFD", "Café idea")
    body = BASE_BODY
    expected = hashlib.sha256(
        (
            unicodedata.normalize("NFC", subject)
            + "\n"
            + unicodedata.normalize("NFC", body)
        ).encode("utf-8")
    ).hexdigest()
    assert store.draft_sha256(subject, body) == expected
    assert outbox["draft_sha256"] == store.draft_sha256(BASE_SUBJECT, BASE_BODY)


def test_draft_supersedes_and_duplicate_active(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    dup = tools.outreach_draft_message(
        "camp-001", "p-acme-1", "Another subject", BASE_BODY, draft_id="draft-002"
    )
    assert dup["ok"] is False and dup["code"] == "already_exists"
    new = tools.outreach_draft_message(
        "camp-001",
        "p-acme-1",
        "Better subject",
        BASE_BODY,
        draft_id="draft-002",
        supersedes="draft-001",
    )
    assert new["ok"] is True
    status = tools.outreach_campaign_status("camp-001")["data"]["drafts"]
    states = {item["draft_id"]: item["state"] for item in status}
    assert states["draft-001"] == "superseded"
    assert states["draft-002"] in ("draft", "gate_blocked")
    # First draft row is untouched (append-only).
    lines = json.loads((env.outreach / "outbox.json").read_text())["drafts"]
    assert lines[0]["subject"] == BASE_SUBJECT and lines[0]["supersedes"] is None


def test_events_contain_no_email_or_body(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    draft = seed_all(env)
    events = (env.outreach / "events.jsonl").read_text(encoding="utf-8")
    assert "owner@acme.test" not in events
    assert BASE_BODY[:20] not in events
    assert draft["draft_sha256"] in events
    rows = [json.loads(line) for line in events.splitlines()]
    assert [row["event"] for row in rows] == [
        "company_imported",
        "contact_imported",
        "campaign_created",
        "draft_created",
    ]
    assert all(row["bus_forwarded"] is False for row in rows)


def test_event_ids_reject_email_key(tmp_path, monkeypatch):
    make_env(tmp_path, monkeypatch)
    with pytest.raises(store.OutreachError) as exc:
        store.append_event("company_imported", ids={"email": "owner@acme.test"})
    assert exc.value.code == "invalid_data"


def test_add_suppression_validation_and_duplicate(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    bad = tools.outreach_add_suppression("not-an-email", "email")
    assert bad["ok"] is False and bad["code"] == "invalid_email"
    bad_kind = tools.outreach_add_suppression("acme.test", "phone")
    assert bad_kind["ok"] is False and bad_kind["code"] == "invalid_kind"
    ok = tools.outreach_add_suppression("ACME.TEST", "domain", "asked")
    assert ok["ok"] is True and ok["data"]["suppression"]["value"] == "acme.test"
    dup = tools.outreach_add_suppression("acme.test", "domain", "again")
    assert dup["ok"] is False and dup["code"] == "already_exists"
    events = (env.outreach / "events.jsonl").read_text()
    assert "acme.test" not in events


def test_no_delete_or_remove_tool_exists():
    names = tools.TOOL_NAMES
    assert len(names) == 14
    for forbidden in ("remove", "delete", "send", "approve", "reject", "inbox"):
        for name in names:
            if name == "outreach_pre_send_gate" and forbidden == "send":
                continue
            assert forbidden not in name


def test_campaign_status_states_and_pending_queue_masks_email(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    draft = seed_all(env)
    status = tools.outreach_campaign_status("camp-001")["data"]
    assert status["campaigns"][0]["status"] == "draft"
    item = status["drafts"][0]
    assert item["state"] == "draft"
    assert item["gate"]["verdict"] == "pass"
    requested = tools.outreach_request_approval(draft["draft_id"], "apr-001")
    assert requested["ok"] is True
    status = tools.outreach_campaign_status("camp-001")["data"]
    assert status["drafts"][0]["state"] == "pending_approval"
    pending = status["pending_approval"]
    assert len(pending) == 1
    assert pending[0]["approval_id"] == "apr-001"
    assert pending[0]["contact_masked"] == "o***@acme.test"
    assert "owner@acme.test" not in json.dumps(status)
    assert pending[0]["age_seconds"] == 0
    assert status["drafts"][0]["sent_externally"] is False


def test_list_tools_report_invalid_rows(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    bad_line = json.dumps(company_row(company_id="BAD ID")) + "\n"
    with (env.outreach / "companies.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(bad_line)
        handle.write("{not json}\n")
    listed = tools.outreach_list_companies()["data"]
    assert listed["count"] == 1
    assert listed["validation"]["invalid_count"] == 2
    codes = {row["reason_code"] for row in listed["validation"]["invalid_rows"]}
    assert "invalid_id" in codes and "invalid_json" in codes


def test_missing_collection_is_missing_data(tmp_path, monkeypatch):
    make_env(tmp_path, monkeypatch)
    result = tools.outreach_list_companies()
    assert result["ok"] is False and result["code"] == "missing_data"
    result = tools.outreach_list_contacts()
    assert result["ok"] is False and result["code"] == "missing_data"
