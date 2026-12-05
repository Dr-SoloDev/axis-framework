"""P5a — department data workspace for installed mode."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from axis_mcp import paths
from axis_mcp.departments import cfo_mcp, cmo_mcp, legal_mcp, sales_mcp, web3_mcp

WORKSPACE_READMES = (
    "finance",
    "sales",
    "marketing",
    "web3",
    "legal_vault/reviews",
)


@pytest.fixture
def installed(tmp_path: Path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data))
    monkeypatch.delenv("SOLOCORP_WORKSPACE", raising=False)
    monkeypatch.setattr(paths, "checkout_root", lambda: None)
    for name in (
        "SOLOCORP_FINANCE_DIR",
        "SOLOCORP_SALES_DIR",
        "SOLOCORP_MARKETING_DIR",
        "SOLOCORP_WEB3_DIR",
    ):
        monkeypatch.delenv(name, raising=False)
    return tmp_path


def test_workspace_dir_installed_uses_data_root(installed) -> None:
    assert paths.workspace_dir() == installed / "data" / "workspace"


def test_workspace_dir_env_wins(installed, monkeypatch, tmp_path: Path) -> None:
    override = tmp_path / "custom-workspace"
    monkeypatch.setenv("SOLOCORP_WORKSPACE", str(override))

    assert paths.workspace_dir() == override


def test_workspace_dir_dev_checkout_unchanged(
    installed, monkeypatch, tmp_path: Path
) -> None:
    checkout = tmp_path / "repo"
    monkeypatch.delenv("SOLOCORP_DATA_DIR", raising=False)
    monkeypatch.setattr(paths, "checkout_root", lambda: checkout)

    assert paths.workspace_dir() == checkout


def test_explicit_data_dir_wins_over_checkout(
    installed, monkeypatch, tmp_path: Path
) -> None:
    checkout = tmp_path / "repo"
    data = tmp_path / "explicit-data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data))
    monkeypatch.setattr(paths, "checkout_root", lambda: checkout)

    assert paths.workspace_dir() == data / "workspace"


def test_all_workspace_readmes_seed_once(installed) -> None:
    for relative in WORKSPACE_READMES:
        root = paths.ensure_workspace_dir(relative)
        readme = root / "README.md"
        assert readme.is_file(), relative
        first = readme.read_text(encoding="utf-8")
        assert "SOLOCORP_WORKSPACE" in first
        # second call must not overwrite a user's README
        readme.write_text("keep me", encoding="utf-8")
        paths.ensure_workspace_dir(relative)
        assert readme.read_text(encoding="utf-8") == "keep me"


def test_five_department_roots_use_workspace(installed) -> None:
    workspace = installed / "data" / "workspace"

    assert cfo_mcp._finance_dir() == workspace / "finance"
    assert sales_mcp._sales_dir() == workspace / "sales"
    assert cmo_mcp._marketing_dir() == workspace / "marketing"
    assert web3_mcp._web3_dir() == workspace / "web3"
    assert legal_mcp._reviews_root() == workspace / "legal_vault" / "reviews"


def test_env_overrides_still_win(installed, monkeypatch, tmp_path: Path) -> None:
    finance = tmp_path / "finance-override"
    sales = tmp_path / "sales-override"
    marketing = tmp_path / "marketing-override"
    web3 = tmp_path / "web3-override"
    monkeypatch.setenv("SOLOCORP_FINANCE_DIR", str(finance))
    monkeypatch.setenv("SOLOCORP_SALES_DIR", str(sales))
    monkeypatch.setenv("SOLOCORP_MARKETING_DIR", str(marketing))
    monkeypatch.setenv("SOLOCORP_WEB3_DIR", str(web3))

    assert cfo_mcp._finance_dir() == finance
    assert sales_mcp._sales_dir() == sales
    assert cmo_mcp._marketing_dir() == marketing
    assert web3_mcp._web3_dir() == web3


def test_cfo_missing_data_reports_real_workspace_path(installed) -> None:
    result = json.loads(cfo_mcp.cfo_budget_status())

    expected = installed / "data" / "workspace" / "finance" / "budget.json"
    assert result["status"] == "error"
    assert result["error"] == "missing_data"
    assert str(expected) in result["message"]
    assert "SOLOCORP_WORKSPACE" in result["message"]
    assert "site-packages" not in result["message"]


def test_cfo_reads_budget_from_installed_workspace(installed) -> None:
    workspace = installed / "data" / "workspace"
    finance = workspace / "finance"
    finance.mkdir(parents=True)
    (finance / "budget.json").write_text(
        json.dumps(
            {
                "_meta": {"schema_version": 1, "currency": "USD"},
                "cash_balance_usd": 1000,
                "departments": {"cfo": {"monthly_usd": 100}},
                "llm": {"daily_usd": 1.0},
            }
        ),
        encoding="utf-8",
    )
    ledger = installed / "data" / "bus" / "system" / "token-ledger.jsonl"
    ledger.parent.mkdir(parents=True)
    ledger.write_text("", encoding="utf-8")

    result = json.loads(cfo_mcp.cfo_budget_status())

    assert result["status"] == "ok"
    assert result["currency"] == "USD"
    assert result["departments"][0]["dept"] == "cfo"
