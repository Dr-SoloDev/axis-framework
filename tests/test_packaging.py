"""Packaging contract (Rung 1): what ``pip install .`` must deliver.

These tests read ``pyproject.toml`` as data. They exist because packaging
breaks silently — a missing package, entry point or package-data entry is
invisible until someone installs the wheel on a clean machine. Everything
asserted here is also executed for real in the Rung 1 acceptance run
(clean venv → install → server → module spawn → artifact).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

pytest.importorskip("tomllib", reason="tomllib requires Python 3.11+")

import tomllib  # noqa: E402

from solocorp_app import APP_VERSION  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = REPO_ROOT / "pyproject.toml"
REGISTRY = REPO_ROOT / "config" / "module-registry.json"


def _pyproject() -> dict:
    return tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))


def test_pyproject_exists_and_parses() -> None:
    assert PYPROJECT.is_file()
    assert _pyproject()["project"]["name"] == "solocorp"


def test_version_matches_the_app_version() -> None:
    """Single version source (RC freeze): pyproject must not carry its own
    static version; setuptools reads ``solocorp_app.APP_VERSION`` so the wheel
    metadata and the running app cannot drift (B2)."""
    project = _pyproject()["project"]
    assert "version" not in project
    assert project["dynamic"] == ["version"]
    dynamic = _pyproject()["tool"]["setuptools"]["dynamic"]
    assert dynamic["version"]["attr"] == "solocorp_app.APP_VERSION"
    assert APP_VERSION == "0.2.0-rc.1"


def test_console_script_points_at_the_module_entry() -> None:
    scripts = _pyproject()["project"]["scripts"]
    assert scripts["solocorp"] == "solocorp_app.__main__:main"

    from solocorp_app.__main__ import main

    assert callable(main)


def test_packages_cover_app_mcp_and_skills() -> None:
    find = _pyproject()["tool"]["setuptools"]["packages"]["find"]
    included = find["include"]
    for package in ("axis_mcp*", "solocorp_app*", "solocorp_skills*"):
        assert package in included
    # Runtime artifacts that live under the source tree must not ship.
    assert "axis_mcp.central_bus*" in find["exclude"]


def test_repo_root_helper_modules_are_declared() -> None:
    """Every root-level module shipped code imports must be in the wheel.

    ``solocorp_secrets`` was missing from ``py-modules`` once: the wheel built
    fine and only failed at runtime the first time an admin key was resolved.
    """

    modules = _pyproject()["tool"]["setuptools"]["py-modules"]
    for helper in ("solocorp_lock", "solocorp_secrets"):
        assert helper in modules, helper
        assert (REPO_ROOT / f"{helper}.py").is_file(), helper


def test_root_helpers_referenced_by_shipped_code_are_declared() -> None:
    import re

    modules = set(_pyproject()["tool"]["setuptools"]["py-modules"])
    referenced = set()
    for package in ("axis_mcp", "solocorp_app", "solocorp_skills"):
        for path in (REPO_ROOT / package).rglob("*.py"):
            if "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            referenced.update(
                re.findall(r"^from (solocorp_[a-z_]+) import", text, re.MULTILINE)
            )
    missing = sorted(referenced - modules)
    assert missing == [], (
        f"root modules imported by shipped code but not packaged: {missing}"
    )


def test_runtime_dependencies_cover_a_clean_install() -> None:
    deps = _pyproject()["project"]["dependencies"]
    joined = "\n".join(deps).lower()
    for requirement in ("fastapi", "uvicorn", "jinja2", "mcp", "python-dotenv"):
        assert requirement in joined, requirement


def test_runtime_dependencies_are_pinned_to_the_verified_stack() -> None:
    """F4: the wheel must install exactly what the suite ran on.

    Exact pins (``==``) for the stack that decides behaviour — FastAPI,
    starlette, mcp, pydantic, uvicorn — so a clean install cannot resolve a
    newer version that was never tested.
    """

    deps = _pyproject()["project"]["dependencies"]
    expected = {
        "fastapi": "0.165.0",
        "starlette": "1.10.0",
        "mcp": "2.3.0",
        "pydantic": "2.13.4",
    }
    pinned = {}
    for requirement in deps:
        name, _, version = requirement.partition("==")
        if version:
            pinned[name.split("[")[0].lower()] = version
    for name, version in expected.items():
        assert pinned.get(name) == version, (name, pinned.get(name))
    assert any(dep.startswith("uvicorn[standard]==") for dep in deps)


def test_ci_requirements_pin_the_same_reviewed_versions() -> None:
    """CI installs requirements.txt; the wheel installs pyproject. They agree."""

    requirements = (REPO_ROOT / "central_bus" / "requirements.txt").read_text()
    for expected in ("fastapi==0.165.0", "starlette==1.10.0", "mcp==2.3.0"):
        assert expected in requirements, expected


def test_python_version_floor_is_declared() -> None:
    assert _pyproject()["project"]["requires-python"].startswith(">=3.")


def test_pyproject_has_no_host_paths_or_secrets() -> None:
    text = PYPROJECT.read_text(encoding="utf-8")
    assert "/data/projects" not in text
    assert "/home/" not in text
    assert not re.search(r"sk-[A-Za-z0-9]", text)
    assert "api_key" not in text.lower()


def test_setuptools_config_does_not_hardcode_an_interpreter() -> None:
    """The install must not bake this machine's `.venv` into metadata."""

    assert ".venv/bin/python3" not in PYPROJECT.read_text(encoding="utf-8")


def test_tracked_registry_never_names_a_local_interpreter() -> None:
    document = json.loads(REGISTRY.read_text(encoding="utf-8"))
    modules = {k: v for k, v in document.items() if k != "_meta"}
    assert len(modules) == document["_meta"]["total_modules"]
    for module_id, entry in modules.items():
        assert entry["command"][0] == "self", module_id
        assert not entry["command"][0].startswith("/"), module_id


def test_tracked_registry_defaults_to_ceo_bus_and_cto_only() -> None:
    """Owner product policy (2026-12-08): Default = CEO + Central Bus + CTO.

    The tracked config is what a checkout ships; ``DEFAULT_MODULES`` is what a
    fresh install seeds. Both must express the same intent, with all 13 module
    entries kept so the MCP hub can enable the rest later.
    """

    from axis_mcp.module_registry import DEFAULT_MODULES

    document = json.loads(REGISTRY.read_text(encoding="utf-8"))
    modules = {k: v for k, v in document.items() if k != "_meta"}
    assert len(modules) == 13
    enabled = {
        module_id
        for module_id, entry in modules.items()
        if entry["status"] == "enabled"
    }
    assert enabled == {"solocorp", "central-bus", "cto"}
    assert {
        module_id: entry["status"] for module_id, entry in DEFAULT_MODULES.items()
    } == {module_id: entry["status"] for module_id, entry in modules.items()}
