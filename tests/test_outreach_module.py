"""AXIS Outreach module surface, clean-room/security scans and lead fit tests."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outreach_support import (  # noqa: E402
    make_env,
    seed_all,
    seed_campaign,
    seed_company,
    seed_contact,
    signal_row,
)

from axis_mcp.outreach import gate, store, tools  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MODULE_DIR = ROOT / "axis_mcp" / "outreach"
CLI_SCRIPTS = [
    ROOT / "scripts" / name
    for name in (
        "outreach_approve.py",
        "outreach_anchor.py",
        "outreach_send.py",
        "outreach_fetch.py",
        "outreach_triage.py",
    )
]
CLI_SCRIPT = CLI_SCRIPTS[0]
MCP_FILES = ("server.py", "tools.py", "gate.py", "store.py")

EXPECTED_TOOLS = (
    "outreach_module_info",
    "outreach_list_companies",
    "outreach_list_contacts",
    "outreach_list_signals",
    "outreach_campaign_status",
    "outreach_pre_send_gate",
    "outreach_lead_view",
    "outreach_import_companies",
    "outreach_import_contacts",
    "outreach_record_signal",
    "outreach_create_campaign",
    "outreach_draft_message",
    "outreach_request_approval",
    "outreach_add_suppression",
)

FORBIDDEN_IMPORTS = {
    "sellbird",
    "socket",
    "ssl",
    "http",
    "smtplib",
    "imaplib",
    "poplib",
    "ftplib",
    "telnetlib",
    "xmlrpc",
    "urllib",
    "requests",
    "httpx",
    "aiohttp",
    "openai",
    "anthropic",
    "subprocess",
    "webbrowser",
    "ctypes",
}


def test_module_files_exist():
    for name in (
        "__init__.py",
        "store.py",
        "gate.py",
        "tools.py",
        "server.py",
        "cli.py",
        "anchor.py",
        "anchor_cli.py",
        "config.py",
        "gates.py",
        "mailbox.py",
        "mailbox_live.py",
        "send.py",
        "fetch.py",
        "triage.py",
    ):
        assert (MODULE_DIR / name).is_file(), name
    for script in CLI_SCRIPTS:
        assert script.is_file(), script


def test_tool_surface_exactly_fourteen_and_no_send_or_approve():
    assert tools.TOOL_NAMES == EXPECTED_TOOLS
    assert len(tools.TOOL_NAMES) == 14
    assert all(name.startswith("outreach_") for name in tools.TOOL_NAMES)
    for name in tools.TOOL_NAMES:
        lowered = name.lower()
        for forbidden in (
            "send",
            "approve",
            "reject",
            "publish",
            "inbox",
            "discover",
            "delete",
            "remove",
            "resume",
            "pause",
        ):
            if name == "outreach_pre_send_gate" and forbidden == "send":
                continue
            assert forbidden not in lowered, name


def test_module_info_flags():
    result = tools.outreach_module_info()
    data = result["data"]
    assert data["sends"] is False
    assert data["network"] is False
    assert data["llm"] is False
    assert data["approval_write"] == "request_only"
    assert data["send_cli"] is True
    assert data["anchor"] == "required_for_send"
    assert data["gate_version"] == gate.GATE_VERSION
    assert data["tools"] == list(EXPECTED_TOOLS)


def _imported_modules(source: str) -> set[str]:
    tree = ast.parse(source)
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names.add(node.module.split(".")[0])
                names.add(node.module)
            if node.level:
                names.add("." * node.level)
    return names


def test_no_forbidden_imports_or_sellbird_coupling():
    files = sorted(MODULE_DIR.glob("*.py")) + CLI_SCRIPTS
    network_allowed = {"smtplib", "imaplib", "ssl"}
    for path in files:
        source = path.read_text(encoding="utf-8")
        assert "sellbird" not in source.lower(), path
        imported = _imported_modules(source)
        roots = {name.split(".")[0] for name in imported}
        forbidden = FORBIDDEN_IMPORTS - (
            network_allowed if path.name == "mailbox_live.py" else set()
        )
        assert not (roots & forbidden), (path, roots & forbidden)
        assert not any(name.startswith("urllib") for name in imported), path
        assert "os.system" not in source and "os.popen" not in source, path
        assert "exec(" not in source and "eval(" not in source, path


def test_only_live_mailbox_module_imports_network_libraries():
    for path in sorted(MODULE_DIR.glob("*.py")) + CLI_SCRIPTS:
        imported = _imported_modules(path.read_text(encoding="utf-8"))
        roots = {name.split(".")[0] for name in imported}
        network = roots & {"smtplib", "imaplib", "ssl", "socket", "urllib", "http"}
        if path.name == "mailbox_live.py":
            assert network <= {"smtplib", "imaplib", "ssl"}, (path, network)
        else:
            assert not network, (path, network)


def test_mcp_module_never_imports_anchor_or_signing_or_key_material():
    for name in MCP_FILES:
        path = MODULE_DIR / name
        source = path.read_text(encoding="utf-8")
        imported = _imported_modules(source)
        assert not any("anchor" in item for item in imported), name
        assert "hmac" not in imported, name
        assert "OUTREACH_APPROVAL_KEY" not in source, name
        for forbidden in ("send", "mailbox", "fetch", "triage", "anchor"):
            assert f".{forbidden}" not in imported and forbidden not in imported, (
                name,
                forbidden,
            )
    # tools/server expose no send/approve/inbox/fetch tool
    tools_source = (MODULE_DIR / "tools.py").read_text(encoding="utf-8")
    assert "outreach_send" not in tools_source
    assert 'sends": True' not in tools_source


def test_tools_never_write_approved_decisions():
    tools_source = (MODULE_DIR / "tools.py").read_text(encoding="utf-8")
    server_source = (MODULE_DIR / "server.py").read_text(encoding="utf-8")
    for source in (tools_source, server_source):
        imported = _imported_modules(source)
        assert not any(
            name.endswith(".cli") or name.endswith("outreach.cli") for name in imported
        )
    for forbidden in (
        '"decision": "approved"',
        '"decision": "rejected"',
        '"decision": "revoked"',
        '"approved_by": approved',
    ):
        assert forbidden not in tools_source
    assert '"approved_by": None' in tools_source
    assert '"decision": "pending"' in tools_source


def test_no_email_guessing_helpers():
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in MODULE_DIR.glob("*.py")
    )
    for forbidden in ("guess_email", "generate_email", "permutation", "linkedin"):
        assert forbidden not in source.lower()


def test_gitignore_rules():
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "outreach/*" in gitignore
    assert "!outreach/README.md" in gitignore
    ignored = subprocess.run(
        ["git", "check-ignore", "-q", "outreach/companies.jsonl"],
        cwd=str(ROOT),
    )
    assert ignored.returncode == 0
    ignored_approval = subprocess.run(
        ["git", "check-ignore", "-q", "outreach/approvals/apr-001.json"],
        cwd=str(ROOT),
    )
    assert ignored_approval.returncode == 0
    readme = subprocess.run(
        ["git", "check-ignore", "-q", "outreach/README.md"],
        cwd=str(ROOT),
    )
    assert readme.returncode == 1
    # Phase 2 runtime additions stay ignored; Sales enum file is tracked-able.
    for rel in (
        "outreach/send-config.json",
        "outreach/KILL_SWITCH",
        "outreach/approvals/anchors.jsonl",
        "outreach/approvals/anchor-head.json",
        "outreach/sends.jsonl",
        "outreach/inbox/replies.jsonl",
        "outreach/inbox/triage.jsonl",
        "outreach/proposals/activity-actp-1.json",
    ):
        result = subprocess.run(["git", "check-ignore", "-q", rel], cwd=str(ROOT))
        assert result.returncode == 0, rel
    tracked_sales = subprocess.run(
        ["git", "check-ignore", "-q", "sales/reply_intents.json"],
        cwd=str(ROOT),
    )
    assert tracked_sales.returncode == 1


def test_lead_view_fit_is_deterministic_and_provisional(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    seed_contact(env)
    for index, code in enumerate(
        ("LINE_OA_PRESENT", "NO_ONLINE_BOOKING", "RUNNING_ADS")
    ):
        result = tools.outreach_record_signal(
            signal_row(sig_id=f"sig-{index}", code=code)
        )
        assert result["ok"], result
    first = tools.outreach_lead_view("c-acme")
    second = tools.outreach_lead_view("c-acme")
    assert first["ok"] and first == second
    data = first["data"]
    fit = data["fit"]
    assert fit["score"] == 100
    assert fit["components"]["sales_channel"]["awarded"] == 30
    assert fit["components"]["painful_signal"]["awarded"] == 30
    assert fit["components"]["reachable"]["awarded"] == 25
    assert fit["components"]["investing"]["awarded"] == 15
    assert fit["fit_weights_version"] == tools.FIT_WEIGHTS_VERSION
    assert fit["provisional"] is True
    assert set(fit["unconfirmed_codes"]) == {
        "LINE_OA_PRESENT",
        "NO_ONLINE_BOOKING",
        "RUNNING_ADS",
    }
    assert data["signals"]["inferred"] == []
    assert all(
        row["market_status"] == "provisional" for row in data["signals"]["observed"]
    )
    assert data["qualification"] == {"status": "qualified", "missing": []}
    assert data["stored"] is False


def test_lead_view_confirmed_labels_when_catalog_confirms(tmp_path, monkeypatch):
    env = make_env(
        tmp_path,
        monkeypatch,
        catalog_confirmed=["LINE_OA_PRESENT", "NO_ONLINE_BOOKING", "RUNNING_ADS"],
    )
    seed_company(env)
    seed_contact(env)
    for index, code in enumerate(
        ("LINE_OA_PRESENT", "NO_ONLINE_BOOKING", "RUNNING_ADS")
    ):
        assert tools.outreach_record_signal(
            signal_row(sig_id=f"sig-{index}", code=code)
        )["ok"]
    fit = tools.outreach_lead_view("c-acme")["data"]["fit"]
    assert fit["provisional"] is False
    assert fit["unconfirmed_codes"] == []


def test_lead_view_not_qualifiable_lists_missing(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    seed_company(env)
    data = tools.outreach_lead_view("c-acme")["data"]
    assert data["qualification"]["status"] == "not_qualifiable"
    assert data["qualification"]["missing"] == [
        "observation",
        "contact_path",
        "channel",
    ]
    assert data["fit"]["score"] == 0

    env2 = make_env(tmp_path / "b", monkeypatch)
    seed_company(env2)
    seed_contact(env2)
    data2 = tools.outreach_lead_view("c-acme")["data"]
    assert data2["qualification"]["missing"] == ["observation"]
    assert data2["fit"]["score"] == 25


@pytest.mark.asyncio
async def test_mcp_stdio_lists_tools_and_calls_module_info(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    child_env = os.environ.copy()
    child_env["SOLOCORP_OUTREACH_DIR"] = str(env.outreach)
    child_env["SOLOCORP_WORKSPACE"] = str(env.workspace)
    child_env["SOLOCORP_BUS_DIR"] = str(env.bus)
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "axis_mcp.outreach.server"],
        cwd=str(ROOT),
        env=child_env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            names = tuple(sorted(tool.name for tool in listed.tools))
            assert names == tuple(sorted(EXPECTED_TOOLS))
            result = await session.call_tool("outreach_module_info", {})
    payload = json.loads(result.content[0].text)
    assert payload["ok"] is True
    assert payload["data"]["sends"] is False
    assert payload["data"]["approval_write"] == "request_only"


def test_outreach_readme_matches_gate_rules():
    readme = (ROOT / "outreach" / "README.md").read_text(encoding="utf-8")
    assert "≤220 words (block)" in readme
    assert "honesty suffix required" in readme
    assert "`%…%`" in readme and "`[[…]]`" in readme
    assert "NFKC-normalised" in readme
    assert "approval_decided" in readme
    assert "Warnings (long body >220 words" not in readme
    assert "Approval-chain keyed anchor" in readme
    assert "Phase 2" in readme and "same-OS-user full rollback" in readme
    assert "Phase 2 — send/receive" in readme
    assert "sales/reply_intents.json" in readme


def test_data_dir_resolution_env(tmp_path, monkeypatch):
    env = make_env(tmp_path, monkeypatch)
    assert store.outreach_dir() == env.outreach
    monkeypatch.delenv("SOLOCORP_OUTREACH_DIR")
    monkeypatch.setenv("SOLOCORP_WORKSPACE", str(env.workspace))
    assert store.outreach_dir().name == "outreach"
