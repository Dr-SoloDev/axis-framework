"""Content quality gate: deterministic, conservative, never rewriting."""

from __future__ import annotations

from axis_mcp.departments.content_quality import (
    PLATFORM_LIMITS,
    PROFILES,
    check_content,
    metrics_of,
)


def _codes(result) -> set[str]:
    return {finding.code for finding in result.findings}


def test_empty_content_blocks() -> None:
    result = check_content("")
    assert result.ok is False
    assert "empty" in _codes(result)


def test_profile_length_bounds() -> None:
    short = check_content("สั้น", profile="article")
    assert "too_short" in _codes(short)
    long = check_content(
        "ก" * (PROFILES["ad_copy"]["max_chars"] + 1), profile="ad_copy"
    )
    assert "too_long" in _codes(long)


def test_placeholder_blocks_only_in_final() -> None:
    text = "[เขียนจุดขายที่นี่] สั่งซื้อได้เลยที่ลิงก์ บรรทัดที่สองของโพสต์"
    final = check_content(text, stage="final")
    draft = check_content(text, stage="draft")
    assert "placeholder_left" in _codes(final) and final.ok is False
    assert "placeholder_draft" in _codes(draft) and draft.ok is True


def test_banned_claim_blocks_and_superlative_warns() -> None:
    result = check_content("ครีมนี้รักษาโรคหายขาด ดีที่สุดในโลก สั่งซื้อเลย", profile="ad_copy")
    assert result.ok is False
    assert "banned_claim" in _codes(result)
    assert "risky_claim" in _codes(result)


def test_required_and_forbidden_terms() -> None:
    missing = check_content("สินค้าดีมาก สั่งซื้อได้เลยที่ร้านของเรา", required_terms=["กระเป๋าผ้า"])
    assert "missing_required_term" in _codes(missing) and missing.ok is False
    forbidden = check_content("สินค้าดีมาก สั่งซื้อได้เลยที่ร้านของเรา", forbidden_terms=["ดีมาก"])
    assert "forbidden_term" in _codes(forbidden) and forbidden.ok is False


def test_possible_secret_blocks() -> None:
    result = check_content("โพสต์: ใช้ key sk-abcdef1234567890 ทักมาได้เลย สั่งซื้อที่ลิงก์")
    assert result.ok is False
    assert "possible_secret" in _codes(result)


def test_platform_limit_and_unknown_platform() -> None:
    text = "ก" * 130
    limited = check_content(text, profile="ad_copy", platform="shopee_title")
    assert "platform_limit" in _codes(limited)
    assert len(text) > PLATFORM_LIMITS["shopee_title"]
    unknown = check_content(text, profile="ad_copy", platform="myspace")
    assert "unknown_platform" in {
        f.code for f in unknown.findings if f.severity == "warn"
    }


def test_corrupted_characters_block() -> None:
    result = check_content("ข้อความ\ufffdเสีย")
    assert "corrupted_chars" in _codes(result) and result.ok is False


def test_hashtag_and_emoji_caps_warn() -> None:
    text = " ".join(f"#tag{index}" for index in range(12)) + " สั่งซื้อเลย " + "🎉" * 15
    result = check_content(text, profile="social_post")
    assert "too_many_hashtags" in _codes(result)
    assert "too_many_emoji" in _codes(result)


def test_unknown_profile_blocks_with_fallback() -> None:
    result = check_content(
        "ข้อความยาวพอสมควรสำหรับทดสอบโปรไฟล์ที่ไม่รู้จัก สั่งซื้อเลย", profile="nope"
    )
    assert result.ok is False
    assert result.profile == "social_post"
    assert "unknown_profile" in _codes(result)


def test_metrics_are_observable_numbers() -> None:
    metrics = metrics_of("เสื้อยืด สั่งซื้อ #cotton 🎉 https://x.test")
    assert metrics["chars"] > 0
    assert metrics["hashtags"] == 1
    assert metrics["urls"] == 1
    assert metrics["emoji"] == 1
    assert 0 <= metrics["thai_ratio"] <= 1


def test_as_dict_shape() -> None:
    payload = check_content("เสื้อยืดดี สั่งซื้อได้เลยที่ลิงก์").as_dict()
    assert set(payload) == {
        "ok",
        "profile",
        "stage",
        "findings",
        "blocking",
        "warnings",
        "metrics",
    }


def test_never_raises_on_weird_input() -> None:
    for text in (None, 123, ["a"], {"x": 1}):
        result = check_content(text)  # type: ignore[arg-type]
        assert result.ok in (True, False)
    result = check_content("ข้อความ", profile=None, platform=None, stage=None)  # type: ignore[arg-type]
    assert result.profile == "social_post"
