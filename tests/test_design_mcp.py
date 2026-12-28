"""Design MCP — design-only specs, reviews and handoffs under central_bus/design.

The design department must stay a design desk: it writes text artifacts under
``central_bus/design/``, never touches code, never publishes or approves, and
every response says ``review_required: true``.
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from axis_mcp.departments import design_mcp

REQUIRED_TOOLS = {
    "design_department_info",
    "design_create_brief",
    "design_ux_flow_spec",
    "design_design_system_spec",
    "design_ui_screen_spec",
    "design_accessibility_review",
    "design_critique",
    "design_handoff_pack",
}


@pytest.fixture
def design(tmp_path, monkeypatch):
    bus_root = tmp_path / "central_bus"
    monkeypatch.delenv("SOLOCORP_DESIGN_DIR", raising=False)
    monkeypatch.delenv("SOLOCORP_DATA_DIR", raising=False)
    monkeypatch.setenv("SOLOCORP_BUS_ROOT", str(bus_root))
    monkeypatch.setenv("SOLOCORP_DESIGN_NOW", "2026-12-20T12:00:00+00:00")
    return bus_root / "design"


def _payload(text: str) -> dict:
    return json.loads(text)


def _brief() -> dict:
    return _payload(
        design_mcp.design_create_brief(
            "Onboarding flow",
            "new users drop off before the first task",
            "solo founders on mobile",
            "mobile-first, no backend change",
            "activation rate above 40%",
        )
    )


def _system() -> dict:
    return _payload(
        design_mcp.design_design_system_spec(
            "Axis Core",
            "bg=#0b0f14\nfg=#f5f7fa",
            "font-sans=Inter",
            spacing_tokens="sm=4px",
            radius_tokens="md=8px",
            components="Button, Input",
        )
    )


def _screen(system_id: str = "") -> dict:
    return _payload(
        design_mcp.design_ui_screen_spec(
            "Login",
            "centered card",
            "default, loading, empty, error",
            "mobile=360\ntablet=768\ndesktop=1280",
            "headline, cta",
            system_id=system_id,
        )
    )


def _artifact_file(design: Path, data: dict) -> Path:
    path = Path(data["path"])
    if not path.is_absolute():
        path = design_mcp.ROOT / path
    resolved = path.resolve()
    assert resolved.is_relative_to(design.resolve()), resolved
    return resolved


# ── surface ─────────────────────────────────────────────────────────────────


def test_tool_surface_is_exactly_the_eight_design_tools() -> None:
    names = {tool.name for tool in design_mcp.mcp._tool_manager.list_tools()}
    assert names == REQUIRED_TOOLS


def test_tool_names_avoid_code_deploy_publish_approve_execute() -> None:
    forbidden = (
        "code",
        "deploy",
        "publish",
        "approve",
        "exec",
        "evaluate",
        "credential",
        "secret",
    )
    for name in REQUIRED_TOOLS:
        assert name.startswith("design_")
        rest = name[len("design_") :]
        for hint in forbidden:
            assert hint not in rest, (name, hint)


def test_module_has_no_network_llm_or_subprocess_imports() -> None:
    source = Path(design_mcp.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert imported.isdisjoint(
        {
            "subprocess",
            "socket",
            "urllib",
            "http",
            "requests",
            "httpx",
            "aiohttp",
            "openai",
            "anthropic",
        }
    )


# ── department info ─────────────────────────────────────────────────────────


def test_department_info_identity_scope_and_health(design) -> None:
    data = _payload(design_mcp.design_department_info())
    assert data["status"] == "ok" and data["department"] == "design"
    assert data["head"]["id"] == "design-kreet"
    assert data["head"]["profile"] == "profiles/08-design/SOUL.md"
    assert data["function_profile"]["id"] == "09-ui-designer"
    assert len(data["specialists"]) == 6
    assert data["data_root"] == "central_bus/design/"
    assert data["health"]["exists"] is False
    assert data["health"]["artifacts"] == 0
    assert data["registration"]["registered"] is True
    assert data["registration"]["department_entry"] is True
    assert data["registration"]["module_entry"] is True
    assert data["registration"]["module_status"] == "disabled"
    assert data["review_required"] is True
    assert data["requires_human_review"] is True
    assert data["runtime"]["status"] in {"current", "stale", "unknown"}


def test_registration_reads_the_real_config_at_call_time(
    design, tmp_path, monkeypatch
) -> None:
    """ADR-049: Design is an operational department; the flag is not a snapshot."""

    config = tmp_path / "config"
    monkeypatch.setenv("SOLOCORP_CONFIG_DIR", str(config))
    data = _payload(design_mcp.design_department_info())
    assert data["registration"]["registered"] is False
    assert data["registration"]["department_entry"] is False
    assert data["registration"]["module_entry"] is False
    assert data["registration"]["module_status"] is None

    config.mkdir()
    (config / "departments.json").write_text(
        json.dumps({"operational": [{"id": "design", "mcp": "design"}]}),
        encoding="utf-8",
    )
    data = _payload(design_mcp.design_department_info())
    assert data["registration"]["department_entry"] is True
    assert data["registration"]["module_entry"] is False
    assert data["registration"]["registered"] is False

    (config / "module-registry.json").write_text(
        json.dumps({"design": {"status": "disabled"}}), encoding="utf-8"
    )
    data = _payload(design_mcp.design_department_info())
    assert data["registration"]["registered"] is True
    assert data["registration"]["module_status"] == "disabled"


def test_department_info_health_counts_artifacts(design) -> None:
    assert _brief()["status"] == "ok"
    data = _payload(design_mcp.design_department_info())
    assert data["health"]["exists"] is True
    assert data["health"]["artifacts"] == 1


# ── design brief ────────────────────────────────────────────────────────────


def test_create_brief_writes_artifact_under_central_bus_design(design) -> None:
    data = _brief()
    assert data["status"] == "ok"
    assert data["artifact_id"].startswith("design-brief-onboarding-flow-")
    assert data["review_required"] is True and data["approved"] is False
    assert data["runtime"]["status"] in {"current", "stale", "unknown"}

    path = _artifact_file(design, data)
    assert path.parent == (design / "briefs").resolve()
    body = path.read_text(encoding="utf-8")
    assert f"**Artifact ID:** {data['artifact_id']}" in body
    assert "new users drop off before the first task" in body
    assert "solo founders on mobile" in body
    assert "mobile-first, no backend change" in body
    assert "activation rate above 40%" in body
    assert "review required" in body.lower()
    assert data["sha256"] == hashlib.sha256(body.encode("utf-8")).hexdigest()


def test_create_brief_requires_all_five_fields(design) -> None:
    data = _payload(
        design_mcp.design_create_brief("Onboarding", "problem", "users", "", "metric")
    )
    assert data["status"] == "error"
    assert data["error"] == "missing_field"
    assert data["missing"] == ["constraints"]
    assert data["review_required"] is True
    assert not (design / "briefs").exists()


def test_create_brief_rejects_newline_injection(design) -> None:
    data = _payload(
        design_mcp.design_create_brief(
            "Onboarding\n## Guardrails", "problem", "users", "none", "metric"
        )
    )
    assert data["error"] == "invalid_text"
    assert not (design / "briefs").exists()


def test_create_brief_rejects_exotic_separators_and_bad_slug(design) -> None:
    for separator in ("\u2028", "\u2029", "\v", "\f", "\r"):
        data = _payload(
            design_mcp.design_create_brief(
                f"Onboarding{separator}x", "p", "u", "c", "m"
            )
        )
        assert data["error"] == "invalid_text", repr(separator)
    assert (
        _payload(design_mcp.design_create_brief("!!!", "p", "u", "c", "m"))["error"]
        == "invalid_slug"
    )
    assert not (design / "briefs").exists()


def test_create_brief_refuses_a_symlinked_directory_outside_the_root(
    design, tmp_path
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    design.mkdir(parents=True)
    (design / "briefs").symlink_to(outside)
    data = _payload(design_mcp.design_create_brief("Onboarding", "p", "u", "c", "m"))
    assert data["error"] == "invalid_path"
    assert not list(outside.iterdir())


def test_thai_title_keeps_its_vowels_and_marks_in_the_slug(design) -> None:
    """Thai vowels/tones are Mn/Mc marks; a Thai title must not lose them to '-'."""

    data = _payload(
        design_mcp.design_create_brief(
            "หน้าจอเข้าสู่ระบบ", "problem", "users", "constraints", "metric"
        )
    )
    assert data["status"] == "ok"
    assert "หน้าจอเข้าสู่ระบบ" in data["artifact_id"]
    path = _artifact_file(design, data)
    assert path.is_file()
    referenced = _payload(
        design_mcp.design_ux_flow_spec("Signup", "step", brief_id=data["artifact_id"])
    )
    assert referenced["status"] == "ok"
    assert referenced["brief"]["artifact_id"] == data["artifact_id"]


# ── UX flow / IA ────────────────────────────────────────────────────────────


def test_ux_flow_spec_writes_flow_and_resolves_brief(design) -> None:
    brief = _brief()
    data = _payload(
        design_mcp.design_ux_flow_spec(
            "Signup",
            "User opens the app\nUser creates an account",
            "Welcome, Home",
            brief_id=brief["artifact_id"],
        )
    )
    assert data["status"] == "ok"
    assert data["flow_id"].startswith("ux-flow-signup-")
    assert data["step_count"] == 2 and data["screen_count"] == 2
    assert data["brief"]["artifact_id"] == brief["artifact_id"]
    assert data["brief"]["sha256"] == brief["sha256"]
    assert data["review_required"] is True and data["approved"] is False

    path = _artifact_file(design, data)
    assert path.parent == (design / "flows").resolve()
    body = path.read_text(encoding="utf-8")
    assert "1. User opens the app" in body and "2. User creates an account" in body
    assert "- Welcome" in body and "- Home" in body


def test_ux_flow_spec_requires_steps(design) -> None:
    data = _payload(design_mcp.design_ux_flow_spec("Signup", "  "))
    assert data["error"] == "missing_steps"
    assert not (design / "flows").exists()


def test_ux_flow_spec_rejects_unknown_or_wrong_type_brief(design) -> None:
    unknown = _payload(
        design_mcp.design_ux_flow_spec(
            "Signup", "step", brief_id="design-brief-ghost-00000000"
        )
    )
    assert unknown["error"] == "missing_artifact"
    assert unknown["missing"] == ["design-brief-ghost-00000000"]

    screen = _screen()
    wrong = _payload(
        design_mcp.design_ux_flow_spec("Signup", "step", brief_id=screen["artifact_id"])
    )
    assert wrong["error"] == "invalid_reference"


def test_ux_flow_spec_rejects_too_many_steps(design) -> None:
    steps = "\n".join(f"step {index}" for index in range(51))
    data = _payload(design_mcp.design_ux_flow_spec("Signup", steps))
    assert data["error"] == "too_many_items"


# ── design system ───────────────────────────────────────────────────────────


def test_design_system_spec_writes_tokens_and_components(design) -> None:
    data = _system()
    assert data["status"] == "ok"
    assert data["system_id"].startswith("design-system-axis-core-")
    assert data["token_counts"] == {
        "color": 2,
        "typography": 1,
        "spacing": 1,
        "radius": 1,
    }
    assert data["component_count"] == 2
    assert data["review_required"] is True and data["approved"] is False

    path = _artifact_file(design, data)
    assert path.parent == (design / "system").resolve()
    body = path.read_text(encoding="utf-8")
    assert "| `bg` | `#0b0f14` |" in body
    assert "| `font-sans` | `Inter` |" in body
    assert "- Button" in body and "- Input" in body


def test_design_system_spec_validates_tokens(design) -> None:
    duplicate = _payload(
        design_mcp.design_design_system_spec("Core", "bg=#000\nbg=#fff", "font=Inter")
    )
    assert duplicate["error"] == "duplicate_token"

    bad_name = _payload(
        design_mcp.design_design_system_spec("Core", "1bad=#000", "font=Inter")
    )
    assert bad_name["error"] == "invalid_token"

    no_value = _payload(
        design_mcp.design_design_system_spec("Core", "bg=", "font=Inter")
    )
    assert no_value["error"] == "invalid_token"

    no_separator = _payload(
        design_mcp.design_design_system_spec("Core", "bg #000", "font=Inter")
    )
    assert no_separator["error"] == "invalid_token"

    missing_colors = _payload(
        design_mcp.design_design_system_spec("Core", "  ", "font=Inter")
    )
    assert missing_colors["error"] == "missing_tokens"

    missing_type = _payload(design_mcp.design_design_system_spec("Core", "bg=#000", ""))
    assert missing_type["error"] == "missing_tokens"
    assert not (design / "system").exists()


# ── UI screen spec ──────────────────────────────────────────────────────────


def test_ui_screen_spec_writes_screen_and_resolves_system(design) -> None:
    system = _system()
    data = _screen(system["artifact_id"])
    assert data["status"] == "ok"
    assert data["screen_id"].startswith("ui-screen-login-")
    assert data["state_count"] == 4
    assert data["responsive_count"] == 3
    assert data["copy_slot_count"] == 2
    assert data["system"]["artifact_id"] == system["artifact_id"]
    assert data["review_required"] is True and data["approved"] is False

    path = _artifact_file(design, data)
    assert path.parent == (design / "screens").resolve()
    body = path.read_text(encoding="utf-8")
    assert "centered card" in body
    assert "- default" in body and "- error" in body
    assert "- mobile=360" in body
    assert "- headline" in body


def test_ui_screen_spec_requires_default_state_layout_and_responsive(
    design,
) -> None:
    no_default = _payload(
        design_mcp.design_ui_screen_spec(
            "Login", "card", "loading, error", "mobile=360"
        )
    )
    assert no_default["error"] == "missing_default_state"

    no_states = _payload(
        design_mcp.design_ui_screen_spec("Login", "card", "", "mobile=360")
    )
    assert no_states["error"] == "missing_states"

    no_responsive = _payload(
        design_mcp.design_ui_screen_spec("Login", "card", "default", "")
    )
    assert no_responsive["error"] == "missing_responsive"

    no_name = _payload(
        design_mcp.design_ui_screen_spec("", "card", "default", "mobile=360")
    )
    assert no_name["error"] == "missing_field"
    assert not (design / "screens").exists()


def test_ui_screen_spec_rejects_wrong_type_or_unknown_system(design) -> None:
    brief = _brief()
    wrong = _payload(
        design_mcp.design_ui_screen_spec(
            "Login", "card", "default", "mobile=360", system_id=brief["artifact_id"]
        )
    )
    assert wrong["error"] == "invalid_reference"

    unknown = _payload(
        design_mcp.design_ui_screen_spec(
            "Login",
            "card",
            "default",
            "mobile=360",
            system_id="design-system-ghost-00000000",
        )
    )
    assert unknown["error"] == "missing_artifact"


# ── accessibility review ────────────────────────────────────────────────────


def test_accessibility_review_blocks_on_high_finding(design) -> None:
    data = _payload(
        design_mcp.design_accessibility_review(
            "Login screen",
            "1.4.3|high|contrast 2.9:1 on body text|CTA button",
        )
    )
    assert data["status"] == "ok"
    assert data["review_id"].startswith("a11y-login-screen-")
    assert data["verdict"] == "block"
    assert data["severity_counts"] == {
        "critical": 0,
        "high": 1,
        "medium": 0,
        "low": 0,
    }
    assert data["findings_count"] == 1
    assert data["findings"][0] == {
        "criterion": "1.4.3",
        "severity": "high",
        "evidence": "contrast 2.9:1 on body text",
        "note": "CTA button",
    }
    assert data["checklist_size"] == len(design_mcp.WCAG_22_AA_CHECKLIST)
    assert data["automated_check"] is False
    assert data["approved"] is False and data["review_required"] is True

    path = _artifact_file(design, data)
    assert path.parent == (design / "reviews").resolve()
    body = path.read_text(encoding="utf-8")
    assert "WCAG 2.2 AA" in body and "| 1.4.3 | high |" in body
    assert "**Verdict:** block" in body


def test_accessibility_review_low_findings_are_revise(design) -> None:
    data = _payload(
        design_mcp.design_accessibility_review(
            "Login screen", "2.5.8|low|target 20px|icon button"
        )
    )
    assert data["verdict"] == "revise"
    assert data["severity_counts"]["low"] == 1


def test_accessibility_review_without_findings_is_not_a_pass(design) -> None:
    data = _payload(design_mcp.design_accessibility_review("Login screen", ""))
    assert data["status"] == "ok"
    assert data["verdict"] == "no_findings_recorded"
    assert data["approved"] is False
    assert data["review_required"] is True
    assert data["automated_check"] is False


def test_accessibility_review_validates_findings(design) -> None:
    bad_severity = _payload(
        design_mcp.design_accessibility_review("Login", "1.4.3|urgent|evidence")
    )
    assert bad_severity["error"] == "invalid_severity"

    no_evidence = _payload(
        design_mcp.design_accessibility_review("Login", "1.4.3|high|")
    )
    assert no_evidence["error"] == "missing_evidence"

    malformed = _payload(
        design_mcp.design_accessibility_review("Login", "just a sentence")
    )
    assert malformed["error"] == "invalid_finding"

    no_target = _payload(design_mcp.design_accessibility_review("", "1.4.3|high|e"))
    assert no_target["error"] == "missing_field"
    assert not (design / "reviews").exists()


def test_accessibility_review_rejects_control_characters_in_findings(design) -> None:
    data = _payload(
        design_mcp.design_accessibility_review("Login", "1.4.3|high|evi\x00dence")
    )
    assert data["error"] == "invalid_text"


# ── critique ────────────────────────────────────────────────────────────────


def test_critique_without_system_reports_tokens_checked_null(design) -> None:
    data = _payload(
        design_mcp.design_critique("Login screen", "spacing|medium|off-grid 5px")
    )
    assert data["status"] == "ok"
    assert data["critique_id"].startswith("critique-login-screen-")
    assert data["verdict"] == "revise"
    assert data["tokens_checked"] is None
    assert data["approved"] is False and data["review_required"] is True
    path = _artifact_file(design, data)
    assert path.parent == (design / "reviews").resolve()
    assert "(not referenced)" in path.read_text(encoding="utf-8")


def test_critique_checks_against_design_system(design) -> None:
    system = _system()
    data = _payload(
        design_mcp.design_critique(
            "Login screen",
            "color|critical|primary button uses off-token blue",
            system_id=system["artifact_id"],
        )
    )
    assert data["verdict"] == "block"
    assert data["tokens_checked"]["artifact_id"] == system["artifact_id"]
    assert data["tokens_checked"]["sha256"] == system["sha256"]
    body = _artifact_file(design, data).read_text(encoding="utf-8")
    assert system["artifact_id"] in body


def test_critique_rejects_unknown_or_wrong_type_system(design) -> None:
    unknown = _payload(
        design_mcp.design_critique("Login", system_id="design-system-ghost-00000000")
    )
    assert unknown["error"] == "missing_artifact"

    brief = _brief()
    wrong = _payload(
        design_mcp.design_critique("Login", system_id=brief["artifact_id"])
    )
    assert wrong["error"] == "invalid_reference"


def test_critique_without_findings_is_not_a_pass(design) -> None:
    data = _payload(design_mcp.design_critique("Login", ""))
    assert data["verdict"] == "no_findings_recorded"
    assert data["approved"] is False


# ── handoff pack ────────────────────────────────────────────────────────────


def test_handoff_pack_builds_manifest_for_cto(design) -> None:
    brief = _brief()
    system = _system()
    screen = _screen(system["artifact_id"])
    data = _payload(
        design_mcp.design_handoff_pack(
            "Login screen",
            "Login screen ready for build",
            ",".join(
                [brief["artifact_id"], system["artifact_id"], screen["artifact_id"]]
            ),
        )
    )
    assert data["status"] == "ok"
    assert data["handoff_id"].startswith("handoff-login-screen-")
    assert data["handoff_to"] == "cto"
    assert data["artifact_count"] == 3
    assert data["approved"] is False and data["published"] is False
    assert data["review_required"] is True

    by_id = {item["artifact_id"]: item for item in data["artifacts"]}
    assert by_id[screen["artifact_id"]]["type"] == "ui_screen"
    assert by_id[screen["artifact_id"]]["sha256"] == screen["sha256"]
    assert by_id[brief["artifact_id"]]["type"] == "design_brief"

    path = _artifact_file(design, data)
    assert path.parent == (design / "handoffs").resolve()
    body = path.read_text(encoding="utf-8")
    assert "ready for CTO review" in body
    assert "not approved, not published" in body
    assert screen["artifact_id"] in body


def test_handoff_pack_dedupes_artifact_ids(design) -> None:
    brief = _brief()
    data = _payload(
        design_mcp.design_handoff_pack(
            "Login",
            "summary",
            f"{brief['artifact_id']}, {brief['artifact_id']}",
        )
    )
    assert data["artifact_count"] == 1


def test_handoff_pack_refuses_missing_artifacts(design) -> None:
    brief = _brief()
    data = _payload(
        design_mcp.design_handoff_pack(
            "Login",
            "summary",
            f"{brief['artifact_id']}\ndesign-brief-ghost-00000000",
        )
    )
    assert data["status"] == "error"
    assert data["error"] == "missing_artifact"
    assert data["missing"] == ["design-brief-ghost-00000000"]
    assert data["review_required"] is True
    assert not (design / "handoffs").exists()


def test_handoff_pack_validates_target_and_inputs(design) -> None:
    brief = _brief()
    bad_target = _payload(
        design_mcp.design_handoff_pack(
            "Login", "summary", brief["artifact_id"], handoff_to="engineering"
        )
    )
    assert bad_target["error"] == "invalid_handoff_target"

    no_artifacts = _payload(design_mcp.design_handoff_pack("Login", "summary", "  "))
    assert no_artifacts["error"] == "missing_artifacts"

    no_summary = _payload(
        design_mcp.design_handoff_pack("Login", "", brief["artifact_id"])
    )
    assert no_summary["error"] == "missing_field"

    traversal = _payload(
        design_mcp.design_handoff_pack("Login", "summary", "../../etc/passwd")
    )
    assert traversal["error"] == "invalid_artifact_id"
    assert not (design / "handoffs").exists()


# ── isolation ───────────────────────────────────────────────────────────────


def test_every_write_stays_under_central_bus_design(design, tmp_path) -> None:
    brief = _brief()
    system = _system()
    screen = _screen(system["artifact_id"])
    flow = _payload(
        design_mcp.design_ux_flow_spec(
            "Signup",
            "open app\nsign up",
            "Welcome, Home",
            brief_id=brief["artifact_id"],
        )
    )
    a11y = _payload(
        design_mcp.design_accessibility_review(
            screen["artifact_id"], "1.4.3|high|contrast 2.9:1"
        )
    )
    critique = _payload(
        design_mcp.design_critique(
            screen["artifact_id"],
            "spacing|low|off-grid 5px",
            system_id=system["artifact_id"],
        )
    )
    handoff = _payload(
        design_mcp.design_handoff_pack(
            "login",
            "ready for build",
            "\n".join(
                item["artifact_id"]
                for item in (brief, system, screen, flow, a11y, critique)
            ),
        )
    )
    assert handoff["status"] == "ok"

    files = [path for path in tmp_path.rglob("*") if path.is_file()]
    assert len(files) == 7
    for path in files:
        assert path.resolve().is_relative_to(design.resolve()), path


def test_every_output_requires_human_review(design) -> None:
    brief = _brief()
    system = _system()
    screen = _screen(system["artifact_id"])
    outputs = [
        _payload(design_mcp.design_department_info()),
        brief,
        _payload(
            design_mcp.design_ux_flow_spec(
                "Signup", "step", brief_id=brief["artifact_id"]
            )
        ),
        system,
        screen,
        _payload(design_mcp.design_accessibility_review("Login", "")),
        _payload(design_mcp.design_critique("Login", "")),
        _payload(
            design_mcp.design_handoff_pack(
                "login", "summary", f"{brief['artifact_id']},{screen['artifact_id']}"
            )
        ),
        _payload(design_mcp.design_create_brief("", "", "", "", "")),
        _payload(design_mcp.design_critique("", "")),
        _payload(design_mcp.design_handoff_pack("", "", "")),
    ]
    for output in outputs:
        assert output["review_required"] is True, output


def test_design_dir_env_override_wins(design, tmp_path, monkeypatch) -> None:
    override = tmp_path / "custom-design"
    monkeypatch.setenv("SOLOCORP_DESIGN_DIR", str(override))
    data = _brief()
    assert data["status"] == "ok"
    path = Path(data["path"])
    assert path.resolve().is_relative_to(override.resolve())
    assert not design.exists()
