"""Config/state split for the module registry.

These tests lock the invariant behind audit finding P2/P1-1: a heartbeat must
never dirty a tracked file. Config (what a human decided) lives in git; state
(what the runtime observed) does not.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from axis_mcp import module_registry
from axis_mcp.module_registry import ModuleRegistry


@pytest.fixture()
def registry(tmp_path: Path) -> ModuleRegistry:
    config = tmp_path / "config" / "module-registry.json"
    state = tmp_path / "state" / "module-registry.state.json"
    return ModuleRegistry(registry_path=config, state_path=state)


def _config_bytes(registry: ModuleRegistry) -> bytes:
    return Path(registry.path).read_bytes()


def test_default_paths_keep_config_out_of_bus_content() -> None:
    assert "content" not in module_registry.DEFAULT_CONFIG_PATH.parts
    assert "content" not in module_registry.DEFAULT_STATE_PATH.parts
    assert module_registry.DEFAULT_CONFIG_PATH.name == "module-registry.json"
    assert module_registry.DEFAULT_STATE_PATH.name == "module-registry.state.json"


def test_sound_capability_is_not_registered_as_a_separate_department() -> None:
    assert "sound-studio" not in module_registry.DEFAULT_MODULES
    assert "content-creator" in module_registry.DEFAULT_MODULES


def test_default_module_set_is_ceo_bus_and_cto_only() -> None:
    """Owner product policy (2026-12-08): Default = CEO + Central Bus + CTO.

    A fresh install must be usable immediately with exactly these three
    modules enabled; every other module keeps its entry but starts disabled so
    it can be enabled later from the MCP hub.
    """

    defaults = module_registry.DEFAULT_MODULES
    enabled = {
        module_id
        for module_id, entry in defaults.items()
        if entry["status"] == "enabled"
    }
    assert enabled == set(module_registry.CORE_MODULE_IDS)
    assert len(defaults) == 13
    assert {
        module_id
        for module_id, entry in defaults.items()
        if entry["status"] == "disabled"
    } == set(defaults) - enabled


def test_tracked_registry_matches_default_modules() -> None:
    """P0-3 guard (way A): the tracked seed must equal ``DEFAULT_MODULES``.

    Drift here is the bug: on other refs the tracked JSON enabled modules the
    code default disables (or vice versa), so a fresh install behaved unlike
    the dev machine. This test fails (exit != 0) on any drift beyond the
    runtime ``updated_at`` stamps and the ``_meta`` block.
    """

    repo_root = Path(__file__).resolve().parents[1]
    tracked = json.loads(
        (repo_root / "config" / "module-registry.json").read_text(encoding="utf-8")
    )

    def normalised(document: dict) -> dict:
        return {
            module_id: {
                key: value for key, value in entry.items() if key != "updated_at"
            }
            for module_id, entry in document.items()
            if module_id != "_meta"
        }

    assert normalised(tracked) == normalised(module_registry.DEFAULT_MODULES)
    enabled = {
        module_id
        for module_id, entry in tracked.items()
        if module_id != "_meta" and entry["status"] == "enabled"
    }
    assert enabled == set(module_registry.CORE_MODULE_IDS)


def test_departments_bridge_stays_disabled_with_consistent_expiry() -> None:
    """P0-8: no expiry extension in the RC round.

    The read-only departments bridge stays disabled by default and the
    2027-01-31 expiry must agree across all three recorded points
    (departments.json, DEFAULT_MODULES description, department_mcp
    instructions). Extending/removing it needs a CEO decision before
    2027-01-31 — this test pins the current, unextended state.
    """

    repo_root = Path(__file__).resolve().parents[1]
    departments = json.loads(
        (repo_root / "config" / "departments.json").read_text(encoding="utf-8")
    )
    bridge = next(b for b in departments["bridges"] if b["id"] == "departments")
    assert bridge["expires"] == "2027-01-31"

    assert module_registry.DEFAULT_MODULES["departments"]["status"] == "disabled"
    assert (
        bridge["expires"]
        in (module_registry.DEFAULT_MODULES["departments"]["description"])
    )

    tracked = json.loads(
        (repo_root / "config" / "module-registry.json").read_text(encoding="utf-8")
    )
    assert tracked["departments"]["status"] == "disabled"
    assert bridge["expires"] in tracked["departments"]["description"]

    instructions = (
        repo_root / "axis_mcp" / "departments" / "department_mcp.py"
    ).read_text(encoding="utf-8")
    assert bridge["expires"] in instructions


def test_core_module_ids_are_the_single_source_of_truth() -> None:
    """The locked trio is declared once and every consumer reads it."""

    assert module_registry.CORE_MODULE_IDS == ("solocorp", "central-bus", "cto")
    assert module_registry.CORE_MODULE_ID_SET == frozenset(
        module_registry.CORE_MODULE_IDS
    )
    for module_id in module_registry.CORE_MODULE_IDS:
        assert module_registry.is_core_module(module_id), module_id
        assert module_id in module_registry.DEFAULT_MODULES, module_id
    assert not module_registry.is_core_module("content-creator")
    assert not module_registry.is_core_module("")


def test_initial_config_is_persistent_only(registry: ModuleRegistry) -> None:
    saved = json.loads(Path(registry.path).read_text(encoding="utf-8"))
    for module_id, entry in saved.items():
        if module_id == "_meta":
            continue
        assert entry["status"] in module_registry.PERSISTENT_STATUSES
        assert "last_checked" not in entry
        assert "response_time_ms" not in entry
        assert "last_error" not in entry


def test_heartbeat_failure_writes_state_only(registry: ModuleRegistry) -> None:
    # A module whose command cannot connect fails deterministically.
    saved = json.loads(Path(registry.path).read_text(encoding="utf-8"))
    saved["ghost"] = {
        "status": "enabled",
        "transport": "stdio",
        "command": [sys.executable, "-m", "nonexistent.module"],
        "description": "no command configured",
    }
    Path(registry.path).write_text(json.dumps(saved), encoding="utf-8")

    before = _config_bytes(registry)
    result = registry.heartbeat("ghost")

    assert result["status"] == "error"
    assert result["connected"] is False
    assert _config_bytes(registry) == before, "heartbeat must not touch tracked config"

    state = json.loads(Path(registry.state_path).read_text(encoding="utf-8"))
    assert state["ghost"]["status"] == "error"
    # The exact wording inside MCPStdioClient is its own concern; the registry
    # only guarantees that the failure is recorded. That exact string is pinned
    # at the ModuleHost boundary (tests/test_module_host.py).
    assert state["ghost"]["last_error"] is not None
    assert state["ghost"]["last_error"] != ""


def test_status_merges_config_and_state(registry: ModuleRegistry) -> None:
    saved = json.loads(Path(registry.path).read_text(encoding="utf-8"))
    saved["ghost"] = {
        "status": "enabled",
        "transport": "stdio",
        "command": [sys.executable, "-m", "nonexistent.module"],
        "description": "no command configured",
    }
    Path(registry.path).write_text(json.dumps(saved), encoding="utf-8")
    registry.heartbeat("ghost")

    status = registry.status()
    assert status["modules"]["ghost"]["status"] == "error"
    assert status["modules"]["ghost"]["transport"] == "stdio"
    assert status["error_count"] == 1
    assert status["state_path"].endswith("module-registry.state.json")

    # The tracked config still says enabled: the decision is unchanged.
    on_disk = json.loads(Path(registry.path).read_text(encoding="utf-8"))
    assert on_disk["ghost"]["status"] == "enabled"


def test_update_enabled_disable_goes_to_config(registry: ModuleRegistry) -> None:
    before = json.loads(Path(registry.path).read_text(encoding="utf-8"))
    assert before["product"]["status"] == "disabled"

    registry.update("product", "enabled", description="opened from the MCP hub")

    after = json.loads(Path(registry.path).read_text(encoding="utf-8"))
    assert after["product"]["status"] == "enabled"
    assert after["product"]["description"] == "opened from the MCP hub"
    assert not Path(registry.state_path).exists()


def test_update_with_runtime_status_goes_to_state(registry: ModuleRegistry) -> None:
    config_before = _config_bytes(registry)
    registry.update("product", "connected")

    assert _config_bytes(registry) == config_before
    state = json.loads(Path(registry.state_path).read_text(encoding="utf-8"))
    assert state["product"]["status"] == "connected"


def test_update_rejects_unknown_status(registry: ModuleRegistry) -> None:
    with pytest.raises(ValueError, match="status must be one of"):
        registry.update("product", "banana")


def test_update_unknown_module_runtime_status_raises(registry: ModuleRegistry) -> None:
    with pytest.raises(ValueError, match="not found in registry"):
        registry.update("does-not-exist", "connected")


def test_registry_lock_path_matches_helper(registry: ModuleRegistry) -> None:
    assert registry.lock_path == module_registry.config_lock_path(registry.path)
    assert registry.lock_path.name == ".module-registry.json.lock"


def test_default_lock_file_is_git_ignored() -> None:
    """The advisory lock is runtime-only and must never dirty the tree.

    ``flock`` locks an inode, so the lock file is created once and never
    unlinked: without a matching ``.gitignore`` entry, seeding the real config
    leaves an untracked ``config/.module-registry.json.lock`` behind (observed
    2026-11-29). This test is the guard — it fails if the lock name and the
    ignore rule drift apart again.
    """

    lock_path = module_registry.config_lock_path(module_registry.DEFAULT_CONFIG_PATH)
    assert lock_path.name == ".module-registry.json.lock"

    repo_root = Path(__file__).resolve().parents[1]
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo_root), "check-ignore", "-q", str(lock_path)],
            capture_output=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):  # pragma: no cover - no git
        pytest.skip("git is unavailable")

    if completed.returncode not in (0, 1):  # pragma: no cover - not a checkout
        pytest.skip("not a git checkout")

    assert completed.returncode == 0, (
        "config/.module-registry.json.lock must stay in .gitignore — flock never "
        "unlinks the lock file, so an unignored entry dirties the tree"
    )
