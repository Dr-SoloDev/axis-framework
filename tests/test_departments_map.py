"""Guard: the org model in ``config/departments.json`` must match reality.

Owner's principle (2026-11-30, ADR-041): **1 MCP = 1 department**. This test is
the checker that keeps the numbers honest — without it, "21 departments" and
"4 operational departments" can both be true in different files, which is
exactly the confusion the brief was written to end.

It fails when:

* an operational department has no MCP module registered,
* a planned department already has an MCP (the list would be lying),
* a profile directory is classified twice or not at all,
* a function profile does not exist on disk,
* a retired module (engineering/qa) is still registered.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MAP_PATH = ROOT / "config" / "departments.json"
REGISTRY_PATH = ROOT / "config" / "module-registry.json"
PROFILES = ROOT / "profiles"


@pytest.fixture(scope="module")
def org() -> dict:
    return json.loads(MAP_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def module_ids() -> set[str]:
    document = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return {key for key in document if key != "_meta"}


def _profile_dirs() -> set[str]:
    from axis_mcp.departments.profile_data import head_soul

    return {
        p.name for p in PROFILES.iterdir() if p.is_dir() and head_soul(p) is not None
    }


def test_every_operational_department_owns_a_registered_mcp(org, module_ids) -> None:
    for dept in org["operational"]:
        assert dept["mcp"], f"{dept['id']} has no mcp"
        assert dept["mcp"] in module_ids, (
            f"{dept['id']} claims mcp '{dept['mcp']}' which is not in "
            f"config/module-registry.json (registered: {sorted(module_ids)})"
        )


def test_orchestrator_is_a_coo_function_not_a_head(org) -> None:
    """Owner decision 2026-11-30: COO is the orchestrator; 04-orchestrator is a role."""

    coo = next(d for d in org["operational"] if d["id"] == "coo")
    assert "04-orchestrator" in coo.get("function_profiles", [])
    assert coo.get("bottleneck_rule"), (
        "COO must declare how it avoids becoming a bottleneck (control-only, "
        "no artifact bytes, store-and-forward, read-only digest)"
    )
    os_profiles = next(
        layer for layer in org["support_layers"] if layer["layer"] == "os_functions"
    )["profiles"]
    assert "04-orchestrator" not in os_profiles


def test_planned_departments_have_no_mcp(org, module_ids) -> None:
    for dept in org["planned"]:
        assert dept["mcp"] is None, (
            f"{dept['id']} is planned but declares mcp {dept['mcp']}"
        )
        # A planned department may not sneak in under its profile name either.
        assert dept["id"] not in module_ids, (
            f"planned department '{dept['id']}' is registered as a module — "
            "either promote it in operational[] or remove the module"
        )


def test_shared_services_layer_is_outreach_only_and_not_a_department(
    org, module_ids
) -> None:
    """Owner-approved shared_services layer (ADR-044): outreach is a shared
    platform service module, not an operational/planned department."""

    layers = [
        layer for layer in org["support_layers"] if layer["layer"] == "shared_services"
    ]
    assert len(layers) == 1
    layer = layers[0]
    assert layer["mcps"] == ["outreach"]
    assert not layer.get("profiles"), (
        "shared_services must not claim department profiles"
    )
    note = layer.get("note", "").lower()
    assert "not a department" in note
    assert "outreach" in module_ids, (
        "outreach must be registered in config/module-registry.json"
    )
    dept_ids = {dept["id"] for dept in org["operational"]} | {
        dept["id"] for dept in org["planned"]
    }
    assert "outreach" not in dept_ids, "outreach is not a department"
    for layer_other in org["support_layers"]:
        if layer_other is layer:
            continue
        assert "outreach" not in layer_other.get("mcps", [])


def test_retired_modules_are_gone(org, module_ids) -> None:
    for retired in ("engineering", "qa"):
        assert retired not in module_ids, (
            f"'{retired}' was folded into CTO (ADR-036) and must not stay enabled; "
            "Owner decision 2026-11-30"
        )


def test_every_profile_is_classified_exactly_once(org) -> None:
    seen: dict[str, str] = {}

    def claim(profile: str, owner: str) -> None:
        if profile in seen:
            raise AssertionError(
                f"profile '{profile}' classified twice: {seen[profile]} and {owner}"
            )
        seen[profile] = owner

    for dept in org["operational"]:
        claim(dept["head_profile"], f"operational:{dept['id']}")
        for profile in dept["function_profiles"]:
            claim(profile, f"function:{dept['id']}")
    for dept in org["planned"]:
        claim(dept["head_profile"], f"planned:{dept['id']}")
        for profile in dept.get("planned_functions", []):
            claim(profile, f"planned-function:{dept['id']}")
    for layer in org["support_layers"]:
        for profile in layer.get("profiles", []):
            claim(profile, f"support:{layer['layer']}")

    on_disk = _profile_dirs()
    assert set(seen) == on_disk, {
        "unclassified": sorted(on_disk - set(seen)),
        "missing_on_disk": sorted(set(seen) - on_disk),
    }


def test_function_profiles_exist(org) -> None:
    for dept in org["operational"]:
        for profile in dept["function_profiles"]:
            assert (PROFILES / profile).is_dir(), (
                f"{profile} does not exist under profiles/"
            )


def test_cto_is_the_single_tech_department(org) -> None:
    """Owner, 2026-11-30: neteng/cybersec/qa/engineering/architecture live under
    CTO, not beside it. Amended for design by ADR-049 (2026-12-28): 08-design +
    09-ui-designer are the Design department's own operational MCP."""

    cto = next(d for d in org["operational"] if d["id"] == "cto")
    expected = {
        "05-architect",
        "07-engineering",
        "10-qa",
        "16-neteng",
        "17-cybersec",
    }
    assert set(cto["function_profiles"]) == expected

    # No other operational department may claim a tech function.
    claimed = {
        profile
        for dept in org["operational"]
        if dept["id"] != "cto"
        for profile in dept["function_profiles"]
    }
    assert not (claimed & expected), (
        f"tech functions leaked outside CTO: {sorted(claimed & expected)}"
    )


def test_design_department_owns_ux_and_ui(org) -> None:
    """ADR-049 (Owner 2026-12-20): Design is one operational department —
    08-design is the head, 09-ui-designer is its function profile."""

    design = next(d for d in org["operational"] if d["id"] == "design")
    assert design["mcp"] == "design"
    assert design["head_profile"] == "08-design"
    assert design["function_profiles"] == ["09-ui-designer"]
    cto = next(d for d in org["operational"] if d["id"] == "cto")
    assert "08-design" not in cto["function_profiles"]
    assert "09-ui-designer" not in cto["function_profiles"]


def test_bridges_are_declared_with_an_expiry(org) -> None:
    for bridge in org["bridges"]:
        assert bridge["expires"], f"bridge {bridge['id']} has no expiry"
        assert "not" in bridge["note"].lower() or "ไม่ใช่" in bridge["note"], (
            f"bridge {bridge['id']} must state it is not a department"
        )


def test_departments_mcp_is_labelled_a_bridge(org, module_ids) -> None:
    if "departments" not in module_ids:
        pytest.skip("departments module retired")
    document = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    description = document["departments"]["description"].lower()
    assert "directory" in description or "bridge" in description, (
        "the departments module must describe itself as an org directory/bridge, "
        "not as a department runtime"
    )
