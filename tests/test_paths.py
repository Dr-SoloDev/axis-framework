"""Relocatable runtime paths (Rung 1 packaging).

Two layouts must both work and must not be confused:

* source checkout — data lives in the repo exactly as before (dev parity)
* installed package — data lives under ``SOLOCORP_DATA_DIR`` / XDG, never in
  ``site-packages``

The tests drive the environment, not module reloads, because every resolver in
``axis_mcp.paths`` reads the environment at call time.
"""

from __future__ import annotations

from pathlib import Path

from axis_mcp import paths

REPO_ROOT = Path(__file__).resolve().parents[1]

_DATA_ENV = (
    "SOLOCORP_DATA_DIR",
    "SOLOCORP_BUS_DIR",
    "SOLOCORP_BUS_ROOT",
    "SOLOCORP_CONFIG_DIR",
    "XDG_DATA_HOME",
)


def _clear_env(monkeypatch) -> None:
    for name in _DATA_ENV:
        monkeypatch.delenv(name, raising=False)


def test_checkout_root_is_this_repo() -> None:
    assert paths.checkout_root() == REPO_ROOT


def test_checkout_keeps_developer_paths_unchanged(monkeypatch) -> None:
    """In a checkout every path is the repo path it always was."""

    _clear_env(monkeypatch)
    assert paths.data_root() == REPO_ROOT
    assert paths.bus_dir() == REPO_ROOT / "bus"
    assert paths.central_bus_dir() == REPO_ROOT / "central_bus"
    assert paths.config_dir() == REPO_ROOT / "config"


def test_installed_package_uses_xdg_data_home(monkeypatch, tmp_path: Path) -> None:
    """No checkout → XDG data root, keyed by the app name."""

    _clear_env(monkeypatch)
    monkeypatch.setattr(paths, "checkout_root", lambda: None)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))

    root = tmp_path / "xdg" / "solocorp"
    assert paths.default_data_root() == root
    assert paths.data_root() == root
    assert paths.bus_dir() == root / "bus"
    assert paths.central_bus_dir() == root / "central_bus"
    assert paths.config_dir() == root / "config"


def test_installed_package_defaults_to_local_share(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setattr(paths, "checkout_root", lambda: None)
    monkeypatch.setenv("HOME", str(tmp_path))

    assert paths.default_data_root() == tmp_path / ".local" / "share" / "solocorp"


def test_env_data_dir_wins_over_checkout(monkeypatch, tmp_path: Path) -> None:
    """`SOLOCORP_DATA_DIR` is the one explicit answer; nothing outranks it."""

    _clear_env(monkeypatch)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))

    assert paths.data_root() == tmp_path / "data"
    assert paths.central_bus_dir() == tmp_path / "data" / "central_bus"
    assert paths.config_dir() == tmp_path / "data" / "config"


def test_env_data_dir_expands_home(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("SOLOCORP_DATA_DIR", "~/axis-data")

    assert paths.data_root() == tmp_path / "axis-data"


def test_relative_data_dir_is_resolved_against_cwd(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", "local-data")

    assert paths.data_root() == tmp_path / "local-data"
    assert paths.child_env()["SOLOCORP_DATA_DIR"] == str(tmp_path / "local-data")


def test_child_env_pins_an_absolute_data_root(monkeypatch, tmp_path: Path) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))

    env = paths.child_env()
    assert env["SOLOCORP_DATA_DIR"] == str(tmp_path / "data")
    # The workspace is pinned to the parent's resolution, never recomputed.
    assert env["SOLOCORP_WORKSPACE"] == str(tmp_path / "data" / "workspace")


def test_child_env_keeps_the_checkout_workspace(monkeypatch) -> None:
    """A checkout workspace is the checkout root; pinning data must not move it.

    Regression for 2026-12-08: departments looked for
    ``<checkout>/workspace/finance/budget.json`` while the data lived at
    ``<checkout>/finance/budget.json``.
    """

    _clear_env(monkeypatch)
    assert paths.workspace_dir() == REPO_ROOT

    env = paths.child_env()

    assert env["SOLOCORP_WORKSPACE"] == str(REPO_ROOT)
    # In the child (data dir pinned), the workspace is still the parent's.
    monkeypatch.setenv("SOLOCORP_DATA_DIR", env["SOLOCORP_DATA_DIR"])
    monkeypatch.setenv("SOLOCORP_WORKSPACE", env["SOLOCORP_WORKSPACE"])
    assert paths.workspace_dir() == REPO_ROOT


def test_relative_xdg_data_home_is_ignored(monkeypatch, tmp_path: Path) -> None:
    """The XDG spec says ignore relative paths — do not resolve them."""

    _clear_env(monkeypatch)
    monkeypatch.setattr(paths, "checkout_root", lambda: None)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", "relative/xdg")

    assert paths.default_data_root() == tmp_path / ".local" / "share" / "solocorp"


def test_legacy_overrides_still_apply(monkeypatch, tmp_path: Path) -> None:
    """Scripts already export these names; they must keep working."""

    _clear_env(monkeypatch)
    monkeypatch.setenv("SOLOCORP_BUS_DIR", str(tmp_path / "queue-root"))
    monkeypatch.setenv("SOLOCORP_BUS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("SOLOCORP_CONFIG_DIR", str(tmp_path / "cfg"))

    assert paths.bus_dir() == tmp_path / "queue-root"
    assert paths.central_bus_dir() == tmp_path / "artifacts"
    assert paths.config_dir() == tmp_path / "cfg"


def test_asset_path_prefers_checkout_file() -> None:
    relative = "docs/brand/BRAND-GUIDELINES-v1.md"
    assert paths.asset_path(relative) == REPO_ROOT / relative


def test_asset_path_falls_back_to_bundled_copy(monkeypatch) -> None:
    """An installed package has no checkout: the wheel copy answers."""

    monkeypatch.setattr(paths, "checkout_root", lambda: None)
    resolved = paths.asset_path("docs/brand/BRAND-GUIDELINES-v1.md")
    assert resolved == paths.bundled_asset("docs/brand/BRAND-GUIDELINES-v1.md")
    assert resolved.is_file()


def test_relative_asset_in_checkout_uses_bundled_when_repo_file_missing(
    monkeypatch,
) -> None:
    """A repo without the file must not return a path that cannot be read."""

    monkeypatch.setattr(paths, "checkout_root", lambda: Path("/nonexistent-checkout"))
    resolved = paths.asset_path("docs/brand/BRAND-GUIDELINES-v1.md")
    assert resolved == paths.bundled_asset("docs/brand/BRAND-GUIDELINES-v1.md")
    assert resolved.is_file()
