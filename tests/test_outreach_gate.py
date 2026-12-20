"""AXIS Outreach deterministic pre-send gate tests: every block rule + fail-closed."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import (  # noqa: E402
    BASE_BODY,
    BASE_SUBJECT,
    campaign_row,
    make_env,
    seed_all,
    seed_company,
    seed_contact,
    seed_draft,
)

from axis_mcp.outreach import gate, store, tools  # noqa: E402

SUFFIX = " Pre-release: E1 outside test not passed yet. Reply STOP to opt out."


def _with_body(main: str) -> str:
    return main + SUFFIX


def _assert_blocked(result: dict, reason: str) -> None:
    assert result["verdict"] == "blocked", result
    assert reason in result["reasons"], result["reasons"]
    assert result["send"] is False


def test_valid_draft_passes_and_is_deterministic(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    first = gate.gate("draft-001")
    second = gate.gate("draft-001")
    assert first["verdict"] == "pass", first
    assert first["reasons"] == []
    assert first["send"] is False
    assert first == second
    assert first["gate_version"] == gate.GATE_VERSION
    assert first["checks"]
    assert all(check["gate_version"] == gate.GATE_VERSION for check in first["checks"])
    assert "brief_unavailable" in first["warnings"]


def test_gate_version_bump_guard():
    assert gate.GATE_VERSION == "1.1.0"


def test_missing_suppressions_file_blocks_fail_closed(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    (env.outreach / "suppressions.json").unlink()
    result = gate.gate("draft-001")
    _assert_blocked(result, "missing_data")
    assert result["checks"][0]["name"] == "data_integrity"


def test_invalid_suppressions_blocks_fail_closed(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    (env.outreach / "suppressions.json").write_text("{broken", encoding="utf-8")
    _assert_blocked(gate.gate("draft-001"), "invalid_data")


def test_invalid_row_in_suppressions_blocks_fail_closed(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    (env.outreach / "suppressions.json").write_text(
        json.dumps({"entries": [{"value": "x", "kind": "bogus"}]}), encoding="utf-8"
    )
    result = gate.gate("draft-001")
    _assert_blocked(result, "invalid_data")


def test_missing_or_invalid_brand_blocks(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    brand_path = env.workspace / "marketing" / "brand.json"
    brand_path.unlink()
    _assert_blocked(gate.gate("draft-001"), "missing_data")
    brand_path.write_text(
        json.dumps({"voice": {"avoid": "not-a-list"}}), encoding="utf-8"
    )
    _assert_blocked(gate.gate("draft-001"), "invalid_data")


def test_missing_draft_blocks(tmp_path, monkeypatch):
    make_env(tmp_path, monkeypatch)
    _assert_blocked(gate.gate("draft-missing"), "missing_data")


def test_tampered_draft_hash_blocks_hash_mismatch(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    outbox = json.loads((env.outreach / "outbox.json").read_text())
    outbox["drafts"][0]["body"] = outbox["drafts"][0]["body"] + " Tampered."
    (env.outreach / "outbox.json").write_text(json.dumps(outbox), encoding="utf-8")
    _assert_blocked(gate.gate("draft-001"), "hash_mismatch")


def test_superseded_draft_blocks(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    tools.outreach_draft_message(
        "camp-001",
        "p-acme-1",
        "New subject",
        BASE_BODY,
        draft_id="draft-002",
        supersedes="draft-001",
    )
    _assert_blocked(gate.gate("draft-001"), "draft_superseded")


def test_archived_campaign_blocks(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    doc = json.loads((env.outreach / "campaigns.json").read_text())
    archived = dict(doc["campaigns"][0])
    archived["status"] = "archived"
    doc["campaigns"].append(archived)
    (env.outreach / "campaigns.json").write_text(json.dumps(doc), encoding="utf-8")
    _assert_blocked(gate.gate("draft-001"), "campaign_archived")


@pytest.mark.parametrize("status", ["risky", "guess", "invalid", "unknown"])
def test_non_verified_email_blocks(tmp_path, monkeypatch, status):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, contact_extra={"status": status})
    _assert_blocked(gate.gate("draft-001"), "email_not_verified")


def test_verified_without_source_blocks(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, contact_extra={"status": "verified", "with_verification": False})
    _assert_blocked(gate.gate("draft-001"), "email_not_verified")


def test_suppression_email_exact_blocks(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    assert tools.outreach_add_suppression("owner@acme.test", "email")["ok"]
    _assert_blocked(gate.gate("draft-001"), "suppressed")


def test_suppression_domain_exact_and_subdomain_blocks(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    assert tools.outreach_add_suppression("acme.test", "domain")["ok"]
    _assert_blocked(gate.gate("draft-001"), "suppressed")

    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_company(env2)
    seed_contact(env2, email="owner@sub.acme.test")
    from outreach_support import campaign_row as camp

    tools.outreach_create_campaign(camp())
    seed_draft(env2)
    assert tools.outreach_add_suppression("acme.test", "domain")["ok"]
    _assert_blocked(gate.gate("draft-001"), "suppressed")


def test_non_matching_suppression_passes(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)
    assert tools.outreach_add_suppression("other.test", "domain")["ok"]
    assert tools.outreach_add_suppression("someone@acme.test", "email")["ok"]
    assert gate.gate("draft-001")["verdict"] == "pass"


@pytest.mark.parametrize(
    "subject,reason",
    [
        ("", "subject_empty"),
        ("Line one\nLine two", "subject_multiline"),
        ("x" * 81, "subject_too_long"),
    ],
)
def test_subject_rules(tmp_path, monkeypatch, subject, reason):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, subject=subject)
    _assert_blocked(gate.gate("draft-001"), reason)


def test_body_rules_empty_too_long_and_word_cap(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, body="")
    _assert_blocked(gate.gate("draft-001"), "body_empty")

    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_all(env2, body=_with_body("word " * 220))
    result = gate.gate("draft-001")
    _assert_blocked(result, "too_many_words")

    env3 = make_env(tmp_path / "c", monkeypatch)
    seed_all(env3, body=_with_body("a" * 1201))
    _assert_blocked(gate.gate("draft-001"), "body_too_long")


@pytest.mark.parametrize(
    "token",
    [
        "{miss\u200bing}",
        "{{miss\u200bing}}",
        "%miss\u200bing%",
        "｛｛missing｝｝",
        "［［missing］］",
        "％missing％",
    ],
)
def test_merge_tag_zwsp_and_fullwidth_variants_are_normalized_before_matching(
    tmp_path, monkeypatch, token
):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, body=_with_body(f"Hello {token} this is Acme."))
    result = gate.gate("draft-001")
    _assert_blocked(result, "unresolved_merge_tag")
    check = next(item for item in result["checks"] if item["name"] == "merge_tags")
    assert check["passed"] is False


@pytest.mark.parametrize(
    "token",
    ["{{missing_field}}", "{missing_field}", "%missing_field%", "[[missing_field]]"],
)
def test_merge_tag_variants_unresolved_block(tmp_path, monkeypatch, token):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, body=_with_body(f"Hello {token} this is Acme."))
    result = gate.gate("draft-001")
    _assert_blocked(result, "unresolved_merge_tag")
    check = next(item for item in result["checks"] if item["name"] == "merge_tags")
    assert check["detail"][0]["field"] == "missing_field"


def test_merge_tag_allowed_field_passes_and_empty_value_blocks(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(
        env, body=_with_body("Hello {{name}}, Acme may take bookings by phone only.")
    )
    assert gate.gate("draft-001")["verdict"] == "pass"

    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_all(
        env2, body=_with_body("Hello {{role}}, Acme may take bookings by phone only.")
    )
    # role is set to Owner in the fixture; use an allowed field with no value instead.
    from outreach_support import contact_row, company_row

    env3 = make_env(tmp_path / "c", monkeypatch)
    seed_company(env3)
    contact = contact_row()
    contact["name"] = ""
    contact["role"] = ""
    tools.outreach_import_contacts([contact])
    tools.outreach_create_campaign(campaign_row())
    seed_draft(
        env3, body=_with_body("Hello {{name}}, Acme may take bookings by phone only.")
    )
    _assert_blocked(gate.gate("draft-001"), "unresolved_merge_tag")


def test_banned_thai_claim_and_brand_phrase_block(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(
        env, body=_with_body("This cream รักษาโรค and Acme takes bookings by phone.")
    )
    _assert_blocked(gate.gate("draft-001"), "banned_phrase")

    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_all(env2, body=_with_body("This is forbidden brand phrase content."))
    _assert_blocked(gate.gate("draft-001"), "banned_phrase")


def test_nfkc_normalization_catches_fullwidth_banned_phrase(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, body=_with_body("This is ｐｒｏｄｕｃｔｉｏｎ ready copy."))
    _assert_blocked(gate.gate("draft-001"), "banned_phrase")


def test_links_count_and_scheme_rules(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, body=_with_body("See https://a.test and https://b.test now."))
    _assert_blocked(gate.gate("draft-001"), "too_many_links")

    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_all(env2, body=_with_body("Download ftp://files.test/x now."))
    _assert_blocked(gate.gate("draft-001"), "invalid_link_scheme")

    env3 = make_env(tmp_path / "c", monkeypatch)
    seed_all(
        env3,
        body=_with_body("See https://acme.test/ and mailto:stop@acme.test to opt out."),
    )
    assert gate.gate("draft-001")["verdict"] == "pass"

    env4 = make_env(tmp_path / "d", monkeypatch)
    seed_all(env4, body=_with_body("No links at all here."))
    assert gate.gate("draft-001")["verdict"] == "pass"


def test_opt_out_default_and_campaign_opt_out_text(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(
        env,
        body="Hi Owner, Acme may take bookings by phone only. Pre-release: E1 not passed yet.",
    )
    _assert_blocked(gate.gate("draft-001"), "missing_opt_out")

    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_all(
        env2,
        campaign_extra={"opt_out_text": "Reply CANCEL to stop messages"},
        body=_with_body("Hi Owner, Acme may take bookings by phone only."),
    )
    _assert_blocked(gate.gate("draft-001"), "missing_opt_out")

    env3 = make_env(tmp_path / "c", monkeypatch)
    seed_all(
        env3,
        campaign_extra={"opt_out_text": "Reply CANCEL to stop messages"},
        body="Hi Owner, Acme may take bookings by phone only. Pre-release: E1 not passed yet. Reply CANCEL to stop messages.",
    )
    assert gate.gate("draft-001")["verdict"] == "pass"


def test_honesty_suffix_required(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env, body="Hi Owner, Acme takes bookings by phone. Reply STOP to opt out.")
    _assert_blocked(gate.gate("draft-001"), "missing_honesty_suffix")

    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_all(
        env2,
        body="Hi Owner, Acme may take bookings by phone. E1 ยังไม่ผ่าน Reply STOP to opt out.",
    )
    assert gate.gate("draft-001")["verdict"] == "pass"


def test_warnings_never_flip_verdict(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    # ZWSP is legitimate Thai text; warning only. Exclamation also warning only.
    body = "Hi Owner,\u200b Acme may take bookings by phone only!" + SUFFIX
    seed_all(env, body=body)
    result = gate.gate("draft-001")
    assert result["verdict"] == "pass", result
    assert "invisible_chars" in result["warnings"]
    assert "exclamation_marks" in result["warnings"]


def test_claims_warning_unmatched_and_skipped_brief(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    env.write_brief("marketing/briefs/b1.md", "We book 2 demos and keep files local.")
    seed_all(
        env,
        campaign_extra={"brief_ref": "marketing/briefs/b1.md"},
        body=_with_body("Hi Owner, Acme may book 14 demos by phone only."),
    )
    result = gate.gate("draft-001")
    assert result["verdict"] == "pass", result
    assert "claims_unmatched" in result["warnings"]
    claim_check = next(item for item in result["checks"] if item["name"] == "claims")
    assert "14" in claim_check["detail"]

    env2 = make_env(tmp_path / "b", monkeypatch)
    env2.write_brief("marketing/briefs/missing.md", "brief placeholder 2")
    seed_all(env2, campaign_extra={"brief_ref": "marketing/briefs/missing.md"})
    (env2.workspace / "marketing" / "briefs" / "missing.md").unlink()
    result2 = gate.gate("draft-001")
    assert result2["verdict"] == "pass"
    assert "brief_unavailable" in result2["warnings"]
    claim_check2 = next(item for item in result2["checks"] if item["name"] == "claims")
    assert claim_check2["detail"]["skipped"] == "brief_unavailable"


def test_erroring_check_blocks_with_check_error(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_all(env)

    def explode(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(gate, "_banned_matches", explode)
    result = gate.gate("draft-001")
    _assert_blocked(result, "check_error")
    check = next(item for item in result["checks"] if item["name"] == "banned_phrases")
    assert check["reason_code"] == "check_error" and "RuntimeError" in check["detail"]
