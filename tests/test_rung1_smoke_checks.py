"""The smoke's own checks must fail when the product lies.

``scripts/rung1_smoke.py`` is the clean-machine gate, so its assertions are
tested here with payloads that misreport:

* ``counts.total`` says 12 while the list has 11 (or the other way round)
* a required module id is missing
* a known model is reported as ``unknown`` (price table missing from the wheel)
* an unlisted model is given a price

Each validator returns error strings; the smoke turns a non-empty list into a
hard failure. These tests prove the list is non-empty for every lie.
"""

from __future__ import annotations

import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "rung1_smoke.py"

spec = importlib.util.spec_from_file_location("rung1_smoke", SCRIPT)
assert spec is not None and spec.loader is not None
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def _payload(
    *,
    listed: int | None = None,
    total: int | None = None,
    ids: list[str] | None = None,
) -> dict:
    listed = smoke.EXPECTED_MODULE_COUNT if listed is None else listed
    total = smoke.EXPECTED_MODULE_COUNT if total is None else total
    module_ids = (
        ids
        if ids is not None
        else [
            "solocorp",
            "central-bus",
            "content-creator",
            "departments",
            "cto",
            "product",
            "legal",
            "coo",
            "cfo",
            "sales",
            "cmo",
            "web3",
            "caio",
            "design",
        ][:listed]
    )
    return {
        "modules": [{"id": module_id} for module_id in module_ids],
        "counts": {"total": total},
    }


# ── /api/modules ────────────────────────────────────────────────────────────


def test_valid_modules_payload_has_no_errors() -> None:
    assert smoke.validate_modules_payload(_payload()) == []


def test_modules_list_shorter_than_total_is_caught() -> None:
    errors = smoke.validate_modules_payload(_payload(listed=11, total=12))
    assert any("entries" in error for error in errors), errors


def test_lying_total_is_caught_even_when_list_is_right() -> None:
    errors = smoke.validate_modules_payload(_payload(listed=12, total=999))
    assert any("counts.total" in error for error in errors), errors


def test_missing_required_module_id_is_caught() -> None:
    ids = [f"m{i}" for i in range(12)]
    errors = smoke.validate_modules_payload(_payload(ids=ids))
    assert any("missing required modules" in error for error in errors), errors
    for required in ("content-creator", "cfo", "legal", "cto"):
        assert required in " ".join(errors)


def test_non_object_and_non_list_payloads_are_caught() -> None:
    assert smoke.validate_modules_payload([]) != []
    assert smoke.validate_modules_payload({"modules": "nope"}) != []


# ── estimates ───────────────────────────────────────────────────────────────


def test_known_estimate_with_price_passes() -> None:
    assert (
        smoke.validate_known_estimate(
            "≈ $0.000482 (in ~16 / out ~800 tokens) · openai/gpt-4o-mini"
        )
        == []
    )


def test_known_estimate_reported_as_unknown_is_caught() -> None:
    errors = smoke.validate_known_estimate(
        "≈ unknown (model not priced: openai/gpt-4o-mini)"
    )
    assert errors


def test_known_estimate_without_a_price_is_caught() -> None:
    assert smoke.validate_known_estimate("≈ unconfigured (no credential)") != []


def test_unknown_estimate_passes() -> None:
    assert (
        smoke.validate_unknown_estimate(
            "≈ unknown (model not priced: openai/mystery-model-9)"
        )
        == []
    )


def test_unknown_model_with_a_price_is_caught() -> None:
    assert (
        smoke.validate_unknown_estimate(
            "≈ $0.5 (in ~10 / out ~800 tokens) · openai/mystery-model-9"
        )
        != []
    )


def test_unknown_estimate_that_is_not_unknown_is_caught() -> None:
    assert smoke.validate_unknown_estimate("≈ unconfigured (no provider)") != []


# ── price table ─────────────────────────────────────────────────────────────


def test_price_table_probe_accepts_a_complete_table() -> None:
    info = {
        "path": "/x/model-prices.json",
        "exists": True,
        "models": 6,
        "has_model": True,
    }
    assert smoke.validate_price_table(info) == []


def test_missing_price_table_is_caught() -> None:
    info = {
        "path": "/x/model-prices.json",
        "exists": False,
        "models": 0,
        "has_model": False,
    }
    errors = smoke.validate_price_table(info)
    assert any("missing" in error for error in errors), errors


def test_price_table_without_the_known_model_is_caught() -> None:
    info = {
        "path": "/x/model-prices.json",
        "exists": True,
        "models": 3,
        "has_model": False,
    }
    errors = smoke.validate_price_table(info)
    assert any("no entry" in error for error in errors), errors


def test_empty_price_table_is_caught() -> None:
    info = {
        "path": "/x/model-prices.json",
        "exists": True,
        "models": 0,
        "has_model": False,
    }
    assert smoke.validate_price_table(info) != []


# ── chain: a missing table really makes the known model unknown ─────────────


def test_missing_table_makes_known_model_unknown(monkeypatch, tmp_path: Path) -> None:
    from solocorp_app import cost

    monkeypatch.setattr(cost, "prices_path", lambda: tmp_path / "missing.json")

    result = cost.estimate("openai", "gpt-4o-mini", "hello")
    assert result["state"] == "unknown"
    assert result["estimated_usd"] is None
    # …and the smoke's known-model validator rejects exactly that output.
    assert smoke.validate_known_estimate(result["formatted"]) != []


def test_shipped_table_prices_the_smoke_model() -> None:
    from solocorp_app import cost

    result = cost.estimate("openai", "gpt-4o-mini", "hello")
    assert result["state"] == "known"
    assert smoke.validate_known_estimate(result["formatted"]) == []


# ── end-to-end: a lying API makes the smoke exit 1 ──────────────────────────


class _ModulesHandler(BaseHTTPRequestHandler):
    payload: dict = {}

    def do_GET(self):  # noqa: N802 - http.server API
        body = json.dumps(self.payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        return


def _serve(payload: dict):
    handler = type("Handler", (_ModulesHandler,), {"payload": payload})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def test_lying_api_makes_the_smoke_fail(capsys) -> None:
    """A server that reports 12 modules but lists 11 must stop the smoke."""

    payload = _payload(listed=11, total=12)
    server, base_url = _serve(payload)
    try:
        with pytest.raises(SystemExit) as excinfo:
            smoke.check_modules_endpoint(base_url)
    finally:
        server.shutdown()
        server.server_close()

    assert excinfo.value.code == 1
    assert "entries" in capsys.readouterr().err


def test_honest_api_passes_the_smoke_check() -> None:
    server, base_url = _serve(_payload())
    try:
        result = smoke.check_modules_endpoint(base_url)
    finally:
        server.shutdown()
        server.server_close()
    assert len(result["modules"]) == smoke.EXPECTED_MODULE_COUNT
