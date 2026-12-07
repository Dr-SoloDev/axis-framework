"""M2 — mobile Home: header, 2×2 summary cards, chips and composer.

Every value is read from an existing source (task store / registry / bus queue);
nothing is hardcoded and every source fails to ``—`` instead of crashing.
Desktop is untouched because the header/cards are hidden outside ≤720px.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app import app as app_module
from solocorp_app.app import _mobile_status, _summary_cards, create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    runtime = AppRuntime(
        registry=registry,
        host=ModuleHost(registry),
        provider=ProviderStore(
            config_path=tmp_path / "provider" / "provider.json",
            credentials_path=tmp_path / "provider" / "provider.credentials.json",
            env={},
        ),
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    runtime.tracker.create(
        dept="content", module="content-creator", brief="รอตรวจ", task_type="content"
    )
    monkeypatch.setattr(
        app_module, "queue_depths", lambda: {"total": 3, "queue_source": "files"}
    )
    with TestClient(create_app(runtime), base_url=BASE_URL) as client:
        yield SimpleNamespace(client=client, runtime=runtime)


def test_home_renders_four_summary_cards_with_real_values(shell) -> None:
    html = shell.client.get("/").text

    assert 'class="mobile-summary"' in html
    labels = re.findall(r'<span class="summary-label">([^<]+)</span>', html)
    values = re.findall(r'<span class="summary-value">([^<]+)</span>', html)
    assert labels == ["CEO: รอตรวจ", "MCP: พร้อม", "งานค้าง", "CI"]
    # one pending task · 0 connected of 3 enabled (Default set) · queue total 3 · CI has no source
    assert values == ["1", "0/3", "3", "—"]


def test_summary_values_fall_back_to_dash(monkeypatch) -> None:
    class Broken:
        def tasks(self):
            raise OSError("task store unreadable")

        def counts(self):
            raise OSError("registry unreadable")

    def broken_queue():
        raise OSError("queue unreadable")

    monkeypatch.setattr(app_module, "queue_depths", broken_queue)
    cards = _summary_cards(Broken())
    assert [card["value"] for card in cards] == ["—", "—", "—", "—"]


def test_unavailable_queue_is_a_dash(monkeypatch) -> None:
    class OkRuntime:
        def tasks(self):
            return []

        def counts(self):
            return {"connected": 0, "total": 12}

    monkeypatch.setattr(
        app_module,
        "queue_depths",
        lambda: {"total": 0, "queue_source": "unavailable"},
    )
    cards = _summary_cards(OkRuntime())
    assert cards[0]["value"] == "0"
    assert cards[1]["value"] == "0/12"
    assert cards[2]["value"] == "—"


def test_mobile_header_appears_on_home_and_other_pages(shell) -> None:
    for path in ("/", "/chat", "/modules", "/settings"):
        html = shell.client.get(path).text
        assert 'class="mobile-header"' in html, path
        # same status vocabulary as the desktop home pill
        assert "ยังไม่ตั้งค่า provider" in html, path


def test_summary_cards_only_on_home(shell) -> None:
    assert 'class="mobile-summary"' in shell.client.get("/").text
    for path in ("/modules", "/settings"):
        assert 'class="mobile-summary"' not in shell.client.get(path).text, path


def test_api_home_summary_exposes_the_card_values(shell) -> None:
    payload = shell.client.get("/api/home/summary").json()
    assert payload["review_count"] == 1
    assert payload["queue_depth"] == 3
    assert payload["queue_source"] == "files"


def test_mobile_status_is_fail_open_without_a_runtime() -> None:
    assert _mobile_status(None) == {"tone": "warn", "label": "—"}


def test_no_hardcoded_numbers_in_mobile_templates_or_css() -> None:
    for relative in (
        "solocorp_app/templates/home.html",
        "solocorp_app/templates/_mobile_header.html",
        "solocorp_app/static/mobile.css",
        "solocorp_app/static/home.js",
    ):
        text = (REPO / relative).read_text(encoding="utf-8")
        for forbidden in ("841", "4/5", "99.9%"):
            assert forbidden not in text, (relative, forbidden)


def test_chips_scroll_in_one_row_and_composer_autosizes() -> None:
    css = (REPO / "solocorp_app" / "static" / "mobile.css").read_text(encoding="utf-8")
    assert "overflow-x: auto" in css
    assert "flex-wrap: nowrap" in css
    assert "max-height: calc(1.5em * 5)" in css

    js = (REPO / "solocorp_app" / "static" / "home.js").read_text(encoding="utf-8")
    assert "scrollHeight" in js
    assert "maxHeight" in js


def test_mobile_header_and_summary_are_hidden_by_default() -> None:
    css = (REPO / "solocorp_app" / "static" / "mobile.css").read_text(encoding="utf-8")
    head = css.split("@media (max-width: 720px)", 1)[0]
    assert ".mobile-header" in head
    assert ".mobile-summary" in head
    assert "display: none" in head


def test_home_has_no_inline_script(shell) -> None:
    html = shell.client.get("/").text
    assert "<script>" not in html
    for src in re.findall(r'<script src="([^"]+)"', html):
        assert src.startswith("/static/")


def test_home_offers_department_templates_and_autofocus(shell) -> None:
    html = shell.client.get("/").text
    assert "ตามแผนก:" in html
    for label in (
        "CFO · งบ/runway",
        "Sales · pipeline",
        "Legal · สัญญา",
        "Web3 · on-chain",
        "CMO · แบรนด์",
        "Content · โพสต์",
        "วางแผน · GROW",
    ):
        assert label in html, label
    assert 'autofocus' in html
