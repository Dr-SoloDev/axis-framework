"""W3 — workspace template init and template schema validity."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from axis_mcp import paths
from axis_mcp.departments import cfo_mcp, cmo_mcp, sales_mcp
from solocorp_app.__main__ import main
from solocorp_app.cli import workspace_command

EXPECTED = {
    "finance/budget.json",
    "finance/expenses.jsonl",
    "sales/pipeline.json",
    "sales/targets.json",
    "marketing/brand.json",
    "marketing/metrics.json",
    "web3/config.json",
    "web3/accounts.json",
    "legal_vault/LEGAL.md",
}
README_FILES = {
    "README.md",
    "finance/README.md",
    "sales/README.md",
    "marketing/README.md",
    "web3/README.md",
    "legal_vault/README.md",
}


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch):
    root = tmp_path / "workspace"
    monkeypatch.setenv("SOLOCORP_WORKSPACE", str(root))
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SOLOCORP_TOKEN_LEDGER", str(tmp_path / "missing-ledger.jsonl"))
    return root


def test_init_creates_all_templates_and_paths(workspace, capsys) -> None:
    code = workspace_command(["init"])
    out = capsys.readouterr().out

    assert code == 0
    files = {
        str(path.relative_to(workspace))
        for path in workspace.rglob("*")
        if path.is_file()
    }
    assert EXPECTED <= files
    assert README_FILES <= files
    assert "created=15" in out
    assert "skipped=0" in out
    assert str(workspace) in out
    for relative in EXPECTED:
        assert str(workspace / relative) in out


def test_second_init_skips_everything_and_does_not_overwrite(workspace, capsys) -> None:
    assert workspace_command(["init"]) == 0
    budget = workspace / "finance" / "budget.json"
    budget.write_text('{"owner_marker": true}\n', encoding="utf-8")

    code = workspace_command(["init"])
    out = capsys.readouterr().out

    assert code == 0
    assert "created=0" in out
    assert "skipped=15" in out
    assert budget.read_text(encoding="utf-8") == '{"owner_marker": true}\n'


def test_force_overwrites_existing_files(workspace, capsys) -> None:
    assert workspace_command(["init"]) == 0
    budget = workspace / "finance" / "budget.json"
    budget.write_text('{"owner_marker": true}\n', encoding="utf-8")

    code = workspace_command(["init", "--force"])
    out = capsys.readouterr().out

    assert code == 0
    assert "overwritten=15" in out
    assert "owner_marker" not in budget.read_text(encoding="utf-8")
    assert json.loads(budget.read_text(encoding="utf-8"))["cash_balance_usd"] == 0


def test_write_failure_exits_two(workspace, monkeypatch, capsys) -> None:
    not_a_dir = workspace.parent / "workspace-is-a-file"
    not_a_dir.write_text("x", encoding="utf-8")
    monkeypatch.setenv("SOLOCORP_WORKSPACE", str(not_a_dir))

    code = workspace_command(["init"])

    assert code == 2
    assert "failed" in capsys.readouterr().err


def test_templates_are_schema_valid_and_tools_accept_them(workspace) -> None:
    assert workspace_command(["init"]) == 0

    for path in (workspace / "finance").glob("*.json"):
        assert isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
    for path in (workspace / "sales").glob("*.json"):
        assert isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
    for path in (workspace / "marketing").glob("*.json"):
        assert isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
    for path in (workspace / "web3").glob("*.json"):
        assert isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
    for line in (
        (workspace / "finance" / "expenses.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ):
        assert isinstance(json.loads(line), dict)

    assert json.loads(cfo_mcp.cfo_budget_status())["status"] == "ok"
    assert json.loads(sales_mcp.sales_forecast())["status"] == "ok"
    assert json.loads(cmo_mcp.cmo_brand_guide())["status"] == "ok"
    assert (workspace / "legal_vault" / "LEGAL.md").is_file()


def test_main_dispatches_workspace_init(workspace, capsys) -> None:
    assert main(["workspace", "init"]) == 0
    assert (workspace / "finance" / "budget.json").is_file()
    assert "created=15" in capsys.readouterr().out

def test_init_from_repo_with_data_dir_uses_data_workspace(
    tmp_path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    data = tmp_path / "explicit-data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data))
    monkeypatch.delenv("SOLOCORP_WORKSPACE", raising=False)
    monkeypatch.setattr(paths, "checkout_root", lambda: repo)
    monkeypatch.chdir(repo)

    assert workspace_command(["init"]) == 0

    assert (data / "workspace" / "finance" / "budget.json").is_file()
    assert not (repo / "finance" / "budget.json").exists()


def test_init_warns_when_workspace_is_the_checkout(
    tmp_path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.delenv("SOLOCORP_DATA_DIR", raising=False)
    monkeypatch.delenv("SOLOCORP_WORKSPACE", raising=False)
    monkeypatch.setattr(paths, "checkout_root", lambda: repo)
    monkeypatch.chdir(repo)

    assert workspace_command(["init"]) == 0
    err = capsys.readouterr().err

    assert "using the source checkout as the workspace" in err
    assert "SOLOCORP_DATA_DIR or SOLOCORP_WORKSPACE" in err
