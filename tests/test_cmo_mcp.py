"""CMO MCP — direction and briefs from the marketing contract, never production."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from axis_mcp.departments import cmo_mcp


@pytest.fixture
def marketing(tmp_path, monkeypatch):
    directory = tmp_path / "marketing"
    (directory / "briefs").mkdir(parents=True)
    (directory / "brand.json").write_text(
        json.dumps(
            {
                "name": "SoloCorp OS",
                "positioning": "AI-run organization",
                "value_props": ["one CEO, many departments"],
                "voice": {"attributes": ["clear", "direct"], "avoid": ["hype"]},
                "links": [],
            }
        ),
        encoding="utf-8",
    )
    (directory / "metrics.json").write_text(
        json.dumps(
            {
                "channels": [
                    {"name": "seo", "reach": 1000, "engagement": 50, "leads": 10,
                     "spend_usd": 0, "revenue_usd": 0},
                    {"name": "paid", "reach": 2000, "engagement": 100, "leads": 20,
                     "spend_usd": 100, "revenue_usd": 300},
                ]
            }
        ),
        encoding="utf-8",
    )
    (directory / "experiments.jsonl").write_text("", encoding="utf-8")
    monkeypatch.setenv("SOLOCORP_MARKETING_DIR", str(directory))
    monkeypatch.setenv("SOLOCORP_MARKETING_NOW", "2026-11-30T12:00:00+00:00")
    return directory


def _payload(text: str) -> dict:
    return json.loads(text)


def test_department_info_has_eight_specialists(marketing) -> None:
    data = _payload(cmo_mcp.cmo_department_info())
    assert data["head"]["id"] == "cmo-mark"
    assert len(data["specialists"]) == 8
    ids = {item["id"] for item in data["specialists"]}
    assert "audience-insight" in ids
    assert not any("psych" in item.lower() for item in ids)


def test_brand_guide_reports_configured(marketing) -> None:
    data = _payload(cmo_mcp.cmo_brand_guide())
    assert data["configured"] is True and data["positioning"]
    assert data["voice"]["attributes"] == ["clear", "direct"]


def test_brand_guide_empty_is_not_configured(marketing) -> None:
    (marketing / "brand.json").write_text(
        json.dumps({"name": "X", "positioning": "", "value_props": []}), encoding="utf-8"
    )
    data = _payload(cmo_mcp.cmo_brand_guide())
    assert data["configured"] is False and "not filled" in data["note"]


def test_brand_missing_is_missing_data(marketing) -> None:
    (marketing / "brand.json").unlink()
    assert _payload(cmo_mcp.cmo_brand_guide())["error"] == "missing_data"


def test_brief_requires_all_four_insight_fields(marketing) -> None:
    data = _payload(
        cmo_mcp.cmo_content_brief(
            "Launch teaser", "solo devs", "clip",
            state="", resistance="price", proof="demo", angle="speed",
        )
    )
    assert data["error"] == "missing_insight"
    assert data["missing"] == ["state"]


def test_brief_writes_a_file_with_the_insight(marketing) -> None:
    data = _payload(
        cmo_mcp.cmo_content_brief(
            "Launch teaser", "solo devs", "clip",
            state="knows the pain", resistance="price",
            proof="3-minute demo", angle="one person, many departments",
        )
    )
    assert data["status"] == "ok"
    path = Path(data["path"]) if Path(data["path"]).is_absolute() else Path(marketing).parent / data["path"]
    text = path.read_text(encoding="utf-8")
    assert "Audience insight" in text and "one person, many departments" in text
    assert data["sha256"] == hashlib.sha256(text.encode()).hexdigest()
    assert "Content produces" in text


def test_brief_rejects_bad_format_and_slug(marketing) -> None:
    bad_format = _payload(
        cmo_mcp.cmo_content_brief(
            "X", "Y", "billboard", state="s", resistance="r", proof="p", angle="a"
        )
    )
    assert bad_format["error"] == "invalid_format"

    bad_slug = _payload(
        cmo_mcp.cmo_content_brief(
            "!!!", "Y", "clip", state="s", resistance="r", proof="p", angle="a"
        )
    )
    assert bad_slug["error"] == "invalid_slug"


def test_campaign_plan_has_channels_and_budget_note(marketing) -> None:
    data = _payload(cmo_mcp.cmo_campaign_plan("launch", "solo devs", "seo, paid"))
    assert [c["name"] for c in data["channels"]] == ["seo", "paid"]
    assert "CFO" in data["budget_request"]
    assert len(data["phases"]) == 5


def test_channel_health_ratios_and_nulls(marketing) -> None:
    data = _payload(cmo_mcp.cmo_channel_health())
    seo = next(c for c in data["channels"] if c["name"] == "seo")
    paid = next(c for c in data["channels"] if c["name"] == "paid")
    assert seo["cost_per_lead_usd"] == 0 and seo["roi"] is None
    assert paid["cost_per_lead_usd"] == 5.0 and paid["roi"] == 2.0
    assert data["totals"]["leads"] == 30


def test_channel_health_rejects_negative(marketing) -> None:
    document = json.loads((marketing / "metrics.json").read_text())
    document["channels"][0]["reach"] = -1
    (marketing / "metrics.json").write_text(json.dumps(document))
    assert _payload(cmo_mcp.cmo_channel_health())["error"] == "invalid_metric"


def test_seo_checklist_has_four_sections(marketing) -> None:
    data = _payload(cmo_mcp.cmo_seo_checklist())
    assert set(data["sections"]) == {"technical", "content", "links", "cannibalization"}


def test_experiment_log_appends(marketing) -> None:
    data = _payload(
        cmo_mcp.cmo_experiment_log("shorter hook wins", "CTR", "+12%", "adopt")
    )
    assert data["logged"] is True
    lines = (marketing / "experiments.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["decision"] == "adopt"


def test_experiment_log_validates(marketing) -> None:
    assert _payload(
        cmo_mcp.cmo_experiment_log("h", "m", "r", "maybe")
    )["error"] == "invalid_decision"
    assert _payload(
        cmo_mcp.cmo_experiment_log("", "m", "r", "adopt")
    )["error"] == "missing_field"
    assert _payload(
        cmo_mcp.cmo_experiment_log("h", "m", "r", "adopt", "x" * 801)
    )["error"] == "note_too_long"


def test_brand_rejects_voice_that_is_not_an_object(marketing) -> None:
    document = json.loads((marketing / "brand.json").read_text(encoding="utf-8"))
    document["voice"] = ["clear"]
    (marketing / "brand.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_brand_guide())["error"] == "invalid_data"


def test_brand_rejects_value_props_that_is_a_string(marketing) -> None:
    document = json.loads((marketing / "brand.json").read_text(encoding="utf-8"))
    document["value_props"] = "one"
    (marketing / "brand.json").write_text(json.dumps(document), encoding="utf-8")
    data = _payload(cmo_mcp.cmo_brand_guide())
    assert data["error"] == "invalid_data" and "value_props" not in data


def test_channel_health_rejects_a_non_numeric_metric(marketing) -> None:
    document = json.loads((marketing / "metrics.json").read_text(encoding="utf-8"))
    document["channels"][0]["reach"] = "abc"
    (marketing / "metrics.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_channel_health())["error"] == "invalid_data"


def test_channel_health_rejects_a_row_that_is_not_an_object(marketing) -> None:
    document = json.loads((marketing / "metrics.json").read_text(encoding="utf-8"))
    document["channels"].append("oops")
    (marketing / "metrics.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_channel_health())["error"] == "invalid_data"


def test_campaign_plan_dedupes_channels(marketing) -> None:
    data = _payload(cmo_mcp.cmo_campaign_plan("launch", "devs", "seo, SEO, paid, seo"))
    assert [c["name"] for c in data["channels"]] == ["seo", "paid"]


def test_channel_health_rejects_nan_and_fractional_counts(marketing) -> None:
    document = json.loads((marketing / "metrics.json").read_text(encoding="utf-8"))
    document["channels"][1]["spend_usd"] = float("nan")
    (marketing / "metrics.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_channel_health())["error"] == "invalid_data"

    document["channels"][1]["spend_usd"] = 0
    document["channels"][1]["reach"] = 3.9
    (marketing / "metrics.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_channel_health())["error"] == "invalid_data"


def test_channel_health_rejects_duplicate_channels(marketing) -> None:
    document = json.loads((marketing / "metrics.json").read_text(encoding="utf-8"))
    document["channels"].append(dict(document["channels"][0]))
    (marketing / "metrics.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_channel_health())["error"] == "invalid_data"


def test_brief_rejects_line_breaks(marketing) -> None:
    data = _payload(
        cmo_mcp.cmo_content_brief(
            "Launch\n## Guardrails", "devs", "clip",
            state="s", resistance="r", proof="p", angle="a",
        )
    )
    assert data["error"] == "invalid_text"
    assert not list((marketing / "briefs").iterdir())


def test_experiment_log_refuses_a_symlink_outside_the_root(marketing, tmp_path) -> None:
    path = marketing / "experiments.jsonl"
    aside = marketing / "experiments-real.jsonl"
    outside = tmp_path / "outside.jsonl"
    outside.write_text("", encoding="utf-8")
    path.rename(aside)
    path.symlink_to(outside)
    try:
        data = _payload(
            cmo_mcp.cmo_experiment_log("h", "m", "r", "adopt")
        )
        assert data["error"] == "invalid_path"
        assert outside.read_bytes() == b""
    finally:
        path.unlink()
        aside.rename(path)


def test_brand_name_must_be_a_string(marketing) -> None:
    document = json.loads((marketing / "brand.json").read_text(encoding="utf-8"))
    document["name"] = {"a": 1}
    (marketing / "brand.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_brand_guide())["error"] == "invalid_data"


def test_brief_rejects_exotic_line_separators(marketing) -> None:
    for separator in ("\u2028", "\u2029", "\v", "\f", "\r"):
        data = _payload(
            cmo_mcp.cmo_content_brief(
                f"Launch{separator}## Guardrails", "devs", "clip",
                state="s", resistance="r", proof="p", angle="a",
            )
        )
        assert data["error"] == "invalid_text", separator
    assert not list((marketing / "briefs").iterdir())


def test_brief_refuses_a_newline_in_the_brand_voice(marketing) -> None:
    document = json.loads((marketing / "brand.json").read_text(encoding="utf-8"))
    document["voice"]["attributes"] = ["clear\n## Guardrails"]
    (marketing / "brand.json").write_text(json.dumps(document), encoding="utf-8")
    data = _payload(
        cmo_mcp.cmo_content_brief(
            "Launch", "devs", "clip", state="s", resistance="r", proof="p", angle="a"
        )
    )
    assert data["error"] == "invalid_text"
    assert _payload(cmo_mcp.cmo_brand_guide())["status"] == "ok"


def test_brand_rejects_non_string_list_elements(marketing) -> None:
    document = json.loads((marketing / "brand.json").read_text(encoding="utf-8"))
    document["value_props"].append({"a": 1})
    (marketing / "brand.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_brand_guide())["error"] == "invalid_data"

    document["value_props"] = ["ok"]
    document["links"] = [1]
    (marketing / "brand.json").write_text(json.dumps(document), encoding="utf-8")
    assert _payload(cmo_mcp.cmo_brand_guide())["error"] == "invalid_data"


def test_reply_triage_opt_out_wins_over_interested() -> None:
    data = _payload(cmo_mcp.cmo_reply_triage("สนใจครับ แต่ยกเลิกการรับข่าวสาร"))
    assert data["category"] == "opt_out"
    assert "ยกเลิก" in data["cues"]
    assert data["send"] is False
    assert "text" not in data  # never echoes the message back


def test_reply_triage_categories() -> None:
    cases = {
        "สนใจครับ ราคาเท่าไหร่": "interested",
        "out of office until Monday": "auto_reply",
        "ได้รับสินค้าเสียหาย ขอเงินคืน": "complaint",
        "แพงเกินไป ขอคิดดูก่อน": "objection",
        "ไว้ก่อน ปีหน้าค่อยคุย": "not_now",
        "ส่งยังไงครับ?": "question",
        "ขอบคุณครับ": "other",
    }
    for text, expected in cases.items():
        assert _payload(cmo_mcp.cmo_reply_triage(text))["category"] == expected, text


def test_reply_triage_rejects_empty_and_long() -> None:
    assert _payload(cmo_mcp.cmo_reply_triage(""))["error"] == "empty_reply"
    too_long = "x" * (cmo_mcp.MAX_REPLY_CHARS + 1)
    assert _payload(cmo_mcp.cmo_reply_triage(too_long))["error"] == "reply_too_long"
