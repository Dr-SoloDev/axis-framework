"""B2-SW contract (SOLOCORP-MOBILE-A PWA D1 §5.4/§7): service worker.

HTTP-level contract only (the live Chromium behaviour — registration,
scope, cache contents, offline navigation — is probed separately and
reported with its limits, not faked here):

* ``/sw.js`` is served at the root (scope ``/``) as JavaScript, with
  ``Cache-Control: no-cache`` so a fixed worker replaces a broken one,
  and ``Service-Worker-Allowed: /``;
* the worker source never caches HTML/API/POST: navigations are
  network-first with an offline fallback, only same-origin ``/static/*``
  GETs are stored, and old cache versions are purged on activate;
* every precache URL exists on disk (``cache.addAll`` fails the whole
  install on a single 404);
* the offline page is honest static text (no server data, no scripts);
* ``base.html`` registers the worker via an external file (CSP
  ``script-src 'self'`` allows no inline script).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"
STATIC = Path(__file__).resolve().parents[1] / "solocorp_app" / "static"
TEMPLATES = Path(__file__).resolve().parents[1] / "solocorp_app" / "templates"


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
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
    with TestClient(create_app(runtime), base_url=BASE_URL) as test_client:
        yield test_client


def test_sw_js_served_at_root_with_revalidating_headers(client) -> None:
    resp = client.get("/sw.js")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/javascript")
    # The worker file itself must never be long-cached: a stale worker is
    # the one cache entry that can keep serving wrong behaviour.
    assert "no-cache" in resp.headers["cache-control"]
    assert "max-age=0" in resp.headers["cache-control"]
    assert resp.headers["service-worker-allowed"] == "/"
    assert "addEventListener('fetch'" in resp.text


def test_sw_never_caches_html_api_or_post() -> None:
    sw = (STATIC / "sw.js").read_text(encoding="utf-8")
    # Mutations are never intercepted.
    assert "request.method !== 'GET'" in sw
    # Cross-origin (web fonts, …) is never intercepted.
    assert "url.origin !== self.location.origin" in sw
    # Runtime caching is scoped to same-origin static assets only — the
    # one cache.put call site must sit behind that check, and no other
    # path may store responses.
    assert sw.count("cache.put") == 1
    assert "url.pathname.startsWith('/static/')" in sw
    # Navigations fetch the network first; the only fallback is the
    # precached offline page (matched by its static URL, not by caching
    # the navigation response itself).
    assert "request.mode === 'navigate'" in sw
    assert "cache.match(OFFLINE_URL" in sw
    # Old cache versions are purged on activate.
    assert "caches.delete" in sw
    assert "name !== CACHE_NAME" in sw


def test_every_precache_url_exists_on_disk() -> None:
    sw = (STATIC / "sw.js").read_text(encoding="utf-8")
    block = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
    assert block, "PRECACHE_URLS list not found in sw.js"
    urls = re.findall(r"'(/static/[^']+)'", block.group(1))
    assert urls, "no precache URLs parsed"
    for url in urls:
        assert (STATIC / url.removeprefix("/static/")).is_file(), url


def test_offline_page_is_honest_static_text() -> None:
    served = (STATIC / "offline.html").read_text(encoding="utf-8")
    # Says plainly the server did not answer and this is not live data.
    assert "ไม่ใช่ข้อมูลจริงและไม่ใช่ข้อมูลปัจจุบัน" in served
    # No scripts (nothing to fake liveness with) and no external refs.
    assert "<script" not in served
    assert "http://" not in served and "https://" not in served.replace(
        "width=device-width", ""
    )


def test_base_html_registers_worker_via_external_file() -> None:
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    assert "/static/sw-register.js" in base
    register = (STATIC / "sw-register.js").read_text(encoding="utf-8")
    assert "serviceWorker" in register
    assert "register('/sw.js')" in register


def test_offline_page_served_as_static(client) -> None:
    resp = client.get("/static/offline.html")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "เชื่อมต่อเซิร์ฟเวอร์ไม่ได้" in resp.text
