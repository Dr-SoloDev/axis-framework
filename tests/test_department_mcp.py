"""Generic department MCP — every profile department must answer at runtime."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from axis_mcp import bus_store
from axis_mcp.departments import department_mcp
from axis_mcp.departments import profile_data


def _payload(text: str) -> dict:
    return json.loads(text)


# ── profile loaders ─────────────────────────────────────────────────────────


def test_every_profile_directory_is_listed() -> None:
    departments = profile_data.list_departments()
    on_disk = [
        p.name
        for p in (profile_data.PROFILES_DIR).iterdir()
        if p.is_dir() and profile_data.head_soul(p) is not None
    ]
    assert sorted(d["id"] for d in departments) == sorted(on_disk)
    # The roster is the contract: 22 profiles on 2026-12-06 (CAIO operational).
    assert len(departments) == 22


def test_index_rows_resolve_head_and_scope() -> None:
    cfo = profile_data.by_id("02-cfo")
    assert cfo is not None
    assert cfo["head"]
    assert "Finance" in cfo["scope"]
    assert cfo["has_index_row"] is True


def test_roster_comes_from_agent_soul_files() -> None:
    agents = profile_data.agents_for("02-cfo")
    assert len(agents) == 3
    assert {a["slug"] for a in agents} == {"01-dana", "02-riley", "03-morgan"}
    assert all(a["name"] for a in agents)


def test_dedicated_modules_are_named_not_guessed() -> None:
    assert profile_data.module_for("15-content-creator") == "content-creator"
    assert profile_data.module_for("13-legal") == "legal"
    assert profile_data.module_for("08-design") == "design"  # ADR-049
    assert profile_data.module_for("09-ui-designer") == "design"  # ADR-049
    assert profile_data.module_for("18-psychology") is None


# ── tools ───────────────────────────────────────────────────────────────────


def test_department_list_returns_the_org_model() -> None:
    payload = _payload(department_mcp.department_list())
    assert payload["status"] == "ok"
    assert payload["model"].startswith("1 MCP = 1 department")
    assert payload["count"] == {"operational": 10, "planned": 2}

    operational = {item["id"]: item for item in payload["operational"]}
    assert set(operational) == {
        "cto",
        "content-creator",
        "product",
        "legal",
        "coo",
        "cfo",
        "cmo",
        "web3",
        "caio",
        "design",
    }
    assert operational["cto"]["mcp"] == "cto"
    assert len(operational["cto"]["functions"]) == 5
    assert operational["design"]["mcp"] == "design"
    assert len(operational["design"]["functions"]) == 1
    assert operational["coo"]["functions"][0]["profile"] == "04-orchestrator"
    assert all(item["mcp"] for item in payload["operational"])
    assert all(item["mcp"] is None for item in payload["planned"])
    assert {item["id"] for item in payload["planned"]} == {"sales", "support"}
    assert payload["bridges"][0]["id"] == "departments"
    assert payload["runtime"]["status"] in {"current", "stale", "unknown"}


def test_department_info_has_head_and_roster() -> None:
    payload = _payload(department_mcp.department_info("02-cfo"))
    assert payload["status"] == "ok"
    assert payload["department"] == "02-cfo"
    assert payload["head"]
    assert payload["specialist_count"] == 3


def test_unknown_department_is_an_error_with_valid_ids() -> None:
    payload = _payload(department_mcp.department_info("99-nope"))
    assert payload["status"] == "error"
    assert payload["error"] == "unknown_department"
    assert "02-cfo" in payload["valid"]


def test_status_marks_generic_runtime() -> None:
    payload = _payload(department_mcp.department_status("18-psychology"))
    assert payload["status"] == "ok"
    assert payload["runtime_state"] == "generic"
    assert payload["module"] is None
    assert payload["bus"]["dir"] == "central_bus/18-psychology"


def test_status_marks_dedicated_module() -> None:
    payload = _payload(department_mcp.department_status("13-legal"))
    assert payload["module"] == "legal"
    assert payload["runtime_state"] in {
        "generic",
        "registered_not_checked",
        "connected",
        "error",
    }


# ── bus I/O ─────────────────────────────────────────────────────────────────


@pytest.fixture
def isolated_bus(tmp_path, monkeypatch):
    monkeypatch.setattr(bus_store, "BUS_ROOT", tmp_path / "central_bus")
    return tmp_path / "central_bus"


def test_bus_submit_then_fetch_and_list(isolated_bus: Path) -> None:
    submitted = _payload(
        department_mcp.department_bus_submit(
            "02-cfo", "budget-note", "# Budget note\n", "md"
        )
    )
    assert submitted["status"] == "ok"
    filename = submitted["filename"]

    listed = _payload(department_mcp.department_bus_list("02-cfo"))
    assert listed["count"] == 1
    assert listed["files"][0]["filename"] == filename

    fetched = _payload(department_mcp.department_bus_fetch("02-cfo", filename))
    assert fetched["content"].startswith("# Budget note")

    # Another department's channel is empty, not shared.
    other = _payload(department_mcp.department_bus_list("03-cmo"))
    assert other["count"] == 0


def test_bus_fetch_rejects_traversal(isolated_bus: Path) -> None:
    payload = _payload(department_mcp.department_bus_fetch("02-cfo", "../03-cmo/x.md"))
    assert payload["status"] == "error"
    assert payload["error"] == "invalid_request"


def test_bus_operations_require_a_known_department(isolated_bus: Path) -> None:
    payload = _payload(department_mcp.department_bus_list("99-nope"))
    assert payload["status"] == "error"
    assert payload["error"] == "unknown_department"
