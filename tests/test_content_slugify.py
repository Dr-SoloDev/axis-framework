"""Thai-safe artifact slugs for Content drafts (F06, 2026-12-05).

The old slug kept ``\\w`` only, so Thai combining marks (Mn) were replaced by
``-``: ``ทดสอบระบบครั้งแรก`` became ``ทดสอบระบบคร-งแรก``. The filename rule now
normalizes NFC and keeps the whole Thai block without losing sara/tone marks.
"""

from __future__ import annotations

import unicodedata

from axis_mcp import bus_store
from axis_mcp.departments import content_service


def test_thai_only_keeps_sara_and_tone_marks() -> None:
    result = content_service.slugify("ทดสอบระบบครั้งแรก")

    assert result == "ทดสอบระบบครั้งแรก"
    # The two marks that used to disappear must still follow their base.
    assert "ั" in result and "้" in result


def test_thai_and_english_are_both_kept() -> None:
    assert content_service.slugify("ทดสอบ Draft ครั้งแรก") == "ทดสอบ-draft-ครั้งแรก"


def test_dangerous_characters_collapse_to_one_separator() -> None:
    assert content_service.slugify('a/b\\c:d*e?f"g<h>i|j') == "a-b-c-d-e-f-g-h-i-j"
    assert content_service.slugify("a  b   c") == "a-b-c"


def test_overlong_slug_never_splits_a_combining_mark() -> None:
    # 59 base characters + a 3-codepoint cluster that cannot fit in 60.
    result = content_service.slugify("ก" * 59 + "ที่")
    assert result == "ก" * 59
    assert len(result) <= content_service.SLUG_MAX_LENGTH

    # ... and a cluster that fits exactly is kept whole.
    exact = content_service.slugify("ก" * 57 + "ที่")
    assert exact == "ก" * 57 + "ที่"
    assert len(exact) == content_service.SLUG_MAX_LENGTH


def test_nfc_normalization_before_filtering() -> None:
    decomposed = unicodedata.normalize("NFD", "café")
    assert decomposed != "café"
    assert content_service.slugify(decomposed) == "café"


def test_empty_or_all_punctuation_falls_back_to_task_id() -> None:
    assert content_service.slugify("   ", fallback="") == ""
    assert content_service.slugify("!!!", fallback="") == ""
    # Thai marks without a base character cannot form a visible filename.
    assert content_service.slugify("ั้", fallback="") == ""

    task_id = content_service._asset_task_id(None, "draft", "!!!")
    assert task_id.startswith("task-")
    assert len(task_id) == len("task-") + 12
    assert content_service._asset_task_id(None, "draft", "!!!") == task_id


def test_campaign_identity_keeps_legacy_key_for_existing_campaigns() -> None:
    """New display filenames must not move persisted campaign keys (no break)."""

    key, canonical = content_service._campaign_identity("ทดสอบระบบครั้งแรก")

    assert canonical == "ทดสอบระบบครั้งแรก"
    assert key == "ทดสอบระบบคร-งแรก"
    assert content_service.slugify("ทดสอบระบบครั้งแรก") == "ทดสอบระบบครั้งแรก"


def test_created_draft_filename_keeps_thai_marks(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(bus_store, "BUS_ROOT", tmp_path / "central_bus")

    result = content_service.create_content_draft(
        "ทดสอบระบบครั้งแรก", "ทดสอบ filename", "เจ้าของธุรกิจ"
    )

    assert result["filename"].startswith("ทดสอบระบบครั้งแรก_")
    assert result["filename"].endswith(".md")
    assert "คร-งแรก" not in result["filename"]


def test_created_draft_filename_uses_task_id_when_title_has_no_slug_chars(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(bus_store, "BUS_ROOT", tmp_path / "central_bus")

    result = content_service.create_content_draft("!!!", "topic", "audience")

    assert result["filename"].startswith("task-")
    assert result["filename"].endswith(".md")
