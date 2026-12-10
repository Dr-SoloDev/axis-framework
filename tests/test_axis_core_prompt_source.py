"""Phase B: one canonical external source for AXIS Core prompt."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

from solocorp_app.llm import (
    AXIS_CORE_SYSTEM_PROMPT,
    AXIS_CORE_SYSTEM_PROMPT_PATH,
    build_system_prompt,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REL_SOURCE = "solocorp_app/prompts/AXIS-CORE-SOUL.md"
SOURCE = REPO_ROOT / REL_SOURCE
PLACEHOLDERS = ("routes", "enabled", "connected", "provider", "model")


def _rendered_values() -> dict[str, str]:
    return {name: name.upper() for name in PLACEHOLDERS}


def test_canonical_source_is_app_packaged_markdown() -> None:
    assert SOURCE.is_file()
    assert AXIS_CORE_SYSTEM_PROMPT_PATH == SOURCE
    assert SOURCE.read_text(encoding="utf-8").strip() == AXIS_CORE_SYSTEM_PROMPT


def test_runtime_prompt_comes_from_canonical_source_not_second_copy() -> None:
    source_text = SOURCE.read_text(encoding="utf-8").strip()
    llm_source = (REPO_ROOT / "solocorp_app" / "llm.py").read_text(encoding="utf-8")
    assert source_text == AXIS_CORE_SYSTEM_PROMPT
    assert 'AXIS_CORE_SYSTEM_PROMPT = """' not in llm_source
    assert "AXIS Core — Chief Orchestrator" in source_text


def test_rendered_prompt_equals_source_dot_format() -> None:
    source_text = SOURCE.read_text(encoding="utf-8").strip()
    values = _rendered_values()
    assert build_system_prompt(**values) == source_text.format(**values)


def test_all_runtime_placeholders_are_required_by_source_and_rendered() -> None:
    source_text = SOURCE.read_text(encoding="utf-8").strip()
    for placeholder in PLACEHOLDERS:
        assert "{" + placeholder + "}" in source_text
    rendered = build_system_prompt(**_rendered_values())
    for placeholder in PLACEHOLDERS:
        assert "{" + placeholder + "}" not in rendered


def test_packaged_wheel_contains_axis_core_soul_markdown(tmp_path: Path) -> None:
    out = tmp_path / "wheels"
    out.mkdir()
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--no-deps",
            "--disable-pip-version-check",
            ".",
            "-w",
            str(out),
        ],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=180,
    )
    wheels = list(out.glob("solocorp-*.whl"))
    assert len(wheels) == 1, wheels
    with zipfile.ZipFile(wheels[0]) as wheel:
        names = set(wheel.namelist())
        packaged_source = wheel.read(REL_SOURCE).decode("utf-8").strip()
    assert REL_SOURCE in names
    assert packaged_source == SOURCE.read_text(encoding="utf-8").strip()
    assert packaged_source == AXIS_CORE_SYSTEM_PROMPT
