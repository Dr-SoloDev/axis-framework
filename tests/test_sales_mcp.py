"""Sales MCP — pipeline answers from the sales contract, activity append-only."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from axis_mcp.departments import sales_mcp

REFERENCE = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _iso(moment: datetime) -> str:
    return moment.isoformat()


@pytest.fixture
def sales_dir(tmp_path, monkeypatch):
    directory = tmp_path / "sales"
    directory.mkdir()
    (directory / "pipeline.json").write_text(
        json.dumps(
            {
                "deals": [
                    {"deal_id": "D-1", "account": "Acme", "stage": "lead", "amount_usd": 1000,
                     "owner": "sales", "next_step": "", "email_status": "verified",
                     "updated_at": _iso(REFERENCE)},
                    {"deal_id": "D-2", "account": "Beta", "stage": "proposal", "amount_usd": 2000,
                     "owner": "sales", "next_step": "send quote", "email_status": "guess",
                     "updated_at": _iso(REFERENCE - timedelta(days=20))},
                    {"deal_id": "D-3", "account": "Gamma", "stage": "won", "amount_usd": 500,
                     "owner": "founder", "next_step": "onboard",
                     "updated_at": _iso(REFERENCE - timedelta(days=60))},
                ]
            }
        ),
        encoding="utf-8",
    )
    (directory / "targets.json").write_text(
        json.dumps({"monthly_target_usd": 5000}), encoding="utf-8"
    )
    (directory / "activities.jsonl").write_text(
        json.dumps({"ts": _iso(REFERENCE - timedelta(days=70)), "deal_id": "D-3",
                    "kind": "note", "note": "seeded"}) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SOLOCORP_SALES_DIR", str(directory))
    monkeypatch.setenv("SOLOCORP_SALES_NOW", _iso(REFERENCE))
    return directory


def _payload(text: str) -> dict:
    return json.loads(text)


def test_department_info_has_head_and_three_specialists(sales_dir) -> None:
    data = _payload(sales_mcp.sales_department_info())
    assert data["department"] == "sales" and data["head"]["id"] == "sales"
    assert len(data["specialists"]) == 3


def test_pipeline_summary_numbers(sales_dir) -> None:
    data = _payload(sales_mcp.sales_pipeline_summary())
    assert data["deals"] == 3 and data["open_deals"] == 2
    assert data["total_amount_usd"] == 3500
    assert data["weighted_amount_usd"] == 1600  # 100 + 1000 + 500
    assert data["won_amount_usd"] == 500
    assert data["by_stage"]["proposal"]["count"] == 1


def test_deal_health_flags_missing_next_step(sales_dir) -> None:
    data = _payload(sales_mcp.sales_deal_health("D-1"))
    assert "no_next_step" in data["flags"]
    assert data["idle_days"] == 0


def test_deal_health_flags_stale(sales_dir) -> None:
    data = _payload(sales_mcp.sales_deal_health("D-2"))
    assert "stale" in data["flags"] and data["idle_days"] == 20


def test_unknown_deal_is_refused(sales_dir) -> None:
    assert _payload(sales_mcp.sales_deal_health("nope"))["error"] == "deal_not_found"


def test_stale_list_only_open_deals(sales_dir) -> None:
    data = _payload(sales_mcp.sales_stale_deals(14))
    assert data["count"] == 1 and data["deals"][0]["deal_id"] == "D-2"


def test_log_activity_appends_and_resets_staleness(sales_dir) -> None:
    logged = _payload(sales_mcp.sales_log_activity("D-2", "call", "spoke to buyer"))
    assert logged["logged"] is True
    lines = (sales_dir / "activities.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["note"] == "seeded"  # history preserved
    assert json.loads(lines[1])["kind"] == "call"
    assert _payload(sales_mcp.sales_stale_deals(14))["count"] == 0


def test_log_activity_validates(sales_dir) -> None:
    assert _payload(sales_mcp.sales_log_activity("D-1", "fax", "x"))["error"] == "invalid_kind"
    assert _payload(sales_mcp.sales_log_activity("D-1", "call", " "))["error"] == "missing_note"
    assert _payload(sales_mcp.sales_log_activity("nope", "call", "x"))["error"] == "deal_not_found"


def test_forecast_uses_weighted_open_and_target(sales_dir) -> None:
    data = _payload(sales_mcp.sales_forecast())
    assert data["target_usd"] == 5000
    assert data["weighted_open_usd"] == 1100  # 100 + 1000
    assert data["won_usd"] == 500
    assert data["gap_usd"] == 3400
    assert data["coverage"] == 0.22


def test_forecast_without_target_is_honest(sales_dir) -> None:
    (sales_dir / "targets.json").write_text(json.dumps({"monthly_target_usd": 0}))
    data = _payload(sales_mcp.sales_forecast())
    assert data["coverage"] is None and "target is 0" in data["note"]


def test_missing_pipeline_is_missing_data(sales_dir) -> None:
    (sales_dir / "pipeline.json").unlink()
    assert _payload(sales_mcp.sales_pipeline_summary())["error"] == "missing_data"


def test_invalid_stage_is_refused(sales_dir) -> None:
    document = json.loads((sales_dir / "pipeline.json").read_text())
    document["deals"][0]["stage"] = "maybe"
    (sales_dir / "pipeline.json").write_text(json.dumps(document))
    assert _payload(sales_mcp.sales_pipeline_summary())["error"] == "invalid_stage"


def test_duplicate_and_negative_deals_are_refused(sales_dir) -> None:
    document = json.loads((sales_dir / "pipeline.json").read_text())
    duplicate = json.loads(json.dumps(document))
    duplicate["deals"].append(dict(duplicate["deals"][0]))
    (sales_dir / "pipeline.json").write_text(json.dumps(duplicate))
    assert _payload(sales_mcp.sales_pipeline_summary())["error"] == "duplicate_deal_id"

    negative = json.loads(json.dumps(document))
    negative["deals"][0]["amount_usd"] = -1
    (sales_dir / "pipeline.json").write_text(json.dumps(negative))
    assert _payload(sales_mcp.sales_pipeline_summary())["error"] == "invalid_amount"


def test_bad_activity_line_is_counted(sales_dir) -> None:
    (sales_dir / "activities.jsonl").write_text("{not json\n", encoding="utf-8")
    assert _payload(sales_mcp.sales_pipeline_summary())["bad_activity_lines"] == 1


def test_summary_counts_email_status(sales_dir) -> None:
    data = _payload(sales_mcp.sales_pipeline_summary())
    assert data["by_email_status"]["verified"] == 1
    assert data["by_email_status"]["guess"] == 1
    assert data["by_email_status"]["unknown"] == 1


def test_pre_send_check_passes_a_clean_verified_email(sales_dir) -> None:
    data = _payload(
        sales_mcp.sales_pre_send_check(
            "D-1",
            "Quick question about Acme",
            "Hi there, saw your site. Reply stop to opt out.",
        )
    )
    assert data["ok"] is True and data["issues"] == [] and data["send"] is False


def test_pre_send_check_blocks_unverified_and_bad_copy(sales_dir) -> None:
    unverified = _payload(sales_mcp.sales_pre_send_check("D-2", "Hi", "Body. unsubscribe"))
    assert "email_verified" in unverified["issues"]

    merge_tag = _payload(
        sales_mcp.sales_pre_send_check("D-1", "Hi {{first_name}}", "Body. unsubscribe")
    )
    assert "merge_tags_filled" in merge_tag["issues"]

    banned = _payload(
        sales_mcp.sales_pre_send_check("D-1", "Guarantee results", "Body. unsubscribe")
    )
    assert "no_banned_phrases" in banned["issues"]

    links = _payload(
        sales_mcp.sales_pre_send_check(
            "D-1", "Hi", "https://a https://b https://c unsubscribe"
        )
    )
    assert "links_bounded" in links["issues"]

    no_optout = _payload(sales_mcp.sales_pre_send_check("D-1", "Hi", "Just a body"))
    assert "opt_out_present" in no_optout["issues"]


def test_invalid_email_status_is_refused(sales_dir) -> None:
    document = json.loads((sales_dir / "pipeline.json").read_text())
    document["deals"][0]["email_status"] = "maybe"
    (sales_dir / "pipeline.json").write_text(json.dumps(document))
    assert _payload(sales_mcp.sales_pipeline_summary())["error"] == "invalid_email_status"


def test_signals_catalog_is_read_only(sales_dir) -> None:
    (sales_dir / "signals.json").write_text(
        json.dumps({"signals": [{"id": "s1", "name": "One", "confirmed": False}]})
    )
    data = _payload(sales_mcp.sales_signals())
    assert data["count"] == 1 and data["confirmed_count"] == 0
    before = (sales_dir / "signals.json").read_text()
    _payload(sales_mcp.sales_signals())
    assert (sales_dir / "signals.json").read_text() == before


def test_pre_send_blocks_dnc_email_and_domain(sales_dir) -> None:
    document = json.loads((sales_dir / "pipeline.json").read_text())
    document["deals"][0]["email"] = "Owner@Acme.Test"
    (sales_dir / "pipeline.json").write_text(json.dumps(document))

    (sales_dir / "suppressions.json").write_text(
        json.dumps({"emails": ["owner@acme.test"]})
    )
    by_email = _payload(
        sales_mcp.sales_pre_send_check("D-1", "Hi", "Body. unsubscribe")
    )
    assert "not_on_dnc_list" in by_email["issues"]

    (sales_dir / "suppressions.json").write_text(
        json.dumps({"domains": ["acme.test"]})
    )
    by_domain = _payload(
        sales_mcp.sales_pre_send_check("D-1", "Hi", "Body. unsubscribe")
    )
    assert "not_on_dnc_list" in by_domain["issues"]

    (sales_dir / "suppressions.json").unlink()
    clear = _payload(sales_mcp.sales_pre_send_check("D-1", "Hi", "Body. unsubscribe"))
    assert "not_on_dnc_list" not in clear["issues"]
    assert clear["ok"] is True


def test_pre_send_merge_tag_variants_and_link_cap(sales_dir) -> None:
    single = _payload(
        sales_mcp.sales_pre_send_check("D-1", "Hi {first_name}", "Body. unsubscribe")
    )
    assert "merge_tags_filled" in single["issues"]

    two_links = _payload(
        sales_mcp.sales_pre_send_check("D-1", "Hi", "https://a https://b unsubscribe")
    )
    assert "links_bounded" in two_links["issues"]


def test_pre_send_blocks_multi_line_subject(sales_dir) -> None:
    data = _payload(
        sales_mcp.sales_pre_send_check("D-1", "Hi\nthere", "Body. unsubscribe")
    )
    assert "subject_single_line" in data["issues"]


def test_pre_send_warns_but_does_not_block_style(sales_dir) -> None:
    data = _payload(
        sales_mcp.sales_pre_send_check(
            "D-1", "Hi\u200b", "Wow! " + "word " * 230 + "unsubscribe"
        )
    )
    assert data["ok"] is True
    assert "no_invisible_chars" in data["warnings"]
    assert "no_exclamation" in data["warnings"]
    assert "body_word_count" in data["warnings"]


def test_signals_schema_v2_reports_invalid_rows(sales_dir) -> None:
    (sales_dir / "signals.json").write_text(
        json.dumps(
            {
                "signals": [
                    {
                        "id": "s1",
                        "name": "One",
                        "confirmed": True,
                        "code": "HIRING_ROLE",
                        "observed_at": "2026-12-07T00:00:00+00:00",
                        "source_url": "https://x.test",
                    },
                    {
                        "id": "",
                        "confirmed": "yes",
                        "code": "bad code",
                        "observed_at": "not-a-date",
                        "source_url": "ftp://x",
                    },
                    {"id": "s3", "confirmed": False},
                    "not-an-object",
                ]
            }
        )
    )
    data = _payload(sales_mcp.sales_signals())
    assert data["schema_version"] == 2
    assert data["count"] == 3
    assert data["confirmed_count"] == 1
    assert data["with_code"] == 1
    assert data["observed_count"] == 1
    assert data["latest_observed_at"].startswith("2026-12-07")
    assert data["invalid_count"] == 2
    problems = " ".join(problem for row in data["invalid"] for problem in row["problems"])
    for expected in ("id is required", "UPPER_SNAKE", "ISO-8601", "http(s)", "boolean"):
        assert expected in problems, expected
