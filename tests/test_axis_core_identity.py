"""AXIS Core production identity + intake contract (Phase A)."""

from __future__ import annotations

from pathlib import Path

from solocorp_app.ceo_loop import FIRST_INTERACTION_MESSAGE
from solocorp_app.llm import (
    AXIS_CEO_SYSTEM_PROMPT,  # backwards-compatible alias
    AXIS_CORE_SYSTEM_PROMPT,
    build_system_prompt,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_axis_core_display_name_and_title() -> None:
    home = (REPO_ROOT / "solocorp_app" / "templates" / "home.html").read_text(
        encoding="utf-8"
    )
    assert "AXIS Core" in home
    assert "Chief Orchestrator" in home
    assert "AXIS CEO" not in home


def test_no_axis_ceo_display_name_left_in_app_source() -> None:
    root = REPO_ROOT / "solocorp_app"
    offenders = []
    for path in root.rglob("*"):
        if path.suffix not in {".py", ".html", ".js", ".css"} or "__pycache__" in path.parts:
            continue
        if "AXIS CEO" in path.read_text(encoding="utf-8"):
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert offenders == []


def test_first_interaction_protocol_is_structured_and_honest() -> None:
    text = FIRST_INTERACTION_MESSAGE
    assert "AXIS Core" in text
    assert "Chief Orchestrator" in text
    assert "Objective" in text
    assert "Deliverable" in text
    assert "Constraints" in text
    assert "AXIS CEO" not in text
    assert "ติดต่อใครไม่ได้" not in text


def test_axis_core_provider_prompt_contract_and_runtime_values() -> None:
    assert AXIS_CEO_SYSTEM_PROMPT == AXIS_CORE_SYSTEM_PROMPT
    prompt = build_system_prompt(
        routes="content-creator → create_content_draft",
        enabled="Content Creator",
        connected="Content Creator",
        provider="openrouter",
        model="meta/muse-ember-1.1:free",
    )
    for required in (
        "AXIS Core",
        "Chief Orchestrator & Executive Intake Lead",
        "Core Mission",
        "Tone & Persona",
        "Professional & Executive",
        "First Interaction Protocol",
        "Briefing Workflow",
        "Actionable Brief",
        "Objective / Scope / Next Steps",
        "content-creator → create_content_draft",
        "Content Creator",
        "provider: openrouter / meta/muse-ember-1.1:free",
        "artifact",
        "sha256",
        "provider",
        "human review",
        "Current Limits",
    ):
        assert required in prompt, required
    assert "AXIS CEO" not in prompt
    # Runtime placeholders must all be rendered, none left literal.
    for placeholder in ("{routes}", "{enabled}", "{connected}", "{provider}", "{model}"):
        assert placeholder not in prompt
