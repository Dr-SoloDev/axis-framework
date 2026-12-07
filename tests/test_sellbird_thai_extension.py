"""AXIS Sellbird extension: the pure Thai rules (the plugin needs Sellbird)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT / "integrations" / "sellbird-thai" / "axis_sellbird_thai" / "thai_rules.py"
)
spec = importlib.util.spec_from_file_location("axis_thai_rules", MODULE_PATH)
rules = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = rules  # dataclasses needs the module registered
spec.loader.exec_module(rules)


def _codes(subject: str = "", body: str = "") -> list[str]:
    return [finding.code for finding in rules.evaluate(subject, body)]


def test_clean_thai_email_has_no_findings() -> None:
    findings = rules.evaluate(
        "สอบถามเรื่องระบบจอง", "สวัสดีครับ สนใจระบบจองออนไลน์ไหมครับ ตอบกลับได้เลย"
    )
    assert findings == []


def test_banned_claim_blocks() -> None:
    findings = rules.evaluate("", "ครีมนี้รักษาโรคหายขาด ใช้แล้วเห็นผล")
    assert [f.code for f in findings] == ["banned_claim", "banned_claim"]
    assert all(f.severity == "block" for f in findings)


def test_superlative_is_only_a_warning() -> None:
    findings = rules.evaluate("ดีที่สุด", "บริการดีที่สุดในประเทศ")
    assert [f.code for f in findings] == ["risky_claim"]
    assert rules.hard_blocks(findings) == []


def test_fullwidth_is_normalised_before_claim_checks() -> None:
    # NFKC turns fullwidth digits into ASCII, so the claim is still seen.
    assert "risky_claim" in _codes("", "ลดราคา １００％")


def test_placeholder_blocks() -> None:
    assert "placeholder_left" in _codes("", "สวัสดี {{first_name}} [จุดขาย]")
    assert "placeholder_left" in _codes("", "เรียน {customer_name}")


def test_invisible_characters_block() -> None:
    assert "invisible_chars" in _codes("", "สนใจไหม\u200bครับ")


def test_possible_secret_blocks() -> None:
    assert "possible_secret" in _codes("", "ใช้ key sk-abcdef1234567890")


def test_empty_email_blocks() -> None:
    assert "empty" in _codes("", "   ")


def test_long_subject_blocks() -> None:
    assert "subject_too_long" in _codes("ก" * (rules.MAX_SUBJECT_CHARS + 1), "body")


def test_hard_blocks_keeps_only_blocks() -> None:
    findings = rules.evaluate("ดีที่สุด", "รักษาโรค")
    blocked = rules.hard_blocks(findings)
    assert blocked and all(f.severity == "block" for f in blocked)
    assert len(blocked) == 1


# ── dashboard routes (no Sellbird import needed) ─────────────────────


def _routes():
    import sys

    sys.path.insert(0, str(ROOT / "integrations" / "sellbird-thai"))
    from axis_sellbird_thai import routes

    return routes


def _client():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()
    app.include_router(_routes().router)
    return TestClient(app)


def test_rules_route_is_a_read_only_catalog() -> None:
    data = _client().get("/api/axis-thai/rules").json()
    assert data["status"] == "ok"
    assert data["license"] == "AGPL-3.0-only"
    assert "รักษาโรค" in data["block_claims"]
    assert data["note"].startswith("read-only")


def test_check_route_reports_blocking_findings() -> None:
    client = _client()
    bad = client.post("/api/axis-thai/check", json={"subject": "hi", "body": "รักษาโรคหายขาด"})
    assert bad.status_code == 200
    assert bad.json()["ok"] is False
    assert "banned_claim" in bad.json()["blocking"]

    good = client.post("/api/axis-thai/check", json={"body": "สนใจระบบจองไหมครับ"})
    assert good.json()["ok"] is True
    assert good.json()["blocking"] == []


def test_check_route_rejects_an_empty_payload() -> None:
    assert _client().post("/api/axis-thai/check", json={}).status_code == 400
    assert (
        _client()
        .post("/api/axis-thai/check", json={"body": "x" * 20_001})
        .status_code
        == 400
    )
