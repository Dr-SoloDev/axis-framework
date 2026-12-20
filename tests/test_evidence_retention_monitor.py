"""Tests for Phase 5.1 M8 retention extension — bus/monitor root (report-only, 90d).

Locked tests in tests/test_evidence_retention.py are untouched.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "evidence-retention.py"
POLICY_DOC = REPO_ROOT / "docs" / "runbooks" / "EVIDENCE-RETENTION.md"
AS_OF = "2026-06-01T12:00:00Z"


def _load_module():
    spec = importlib.util.spec_from_file_location("evidence_retention_m8", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


er = _load_module()


def _write(path: Path, content: str = "{}") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _tree(tmp_path: Path):
    evidence = tmp_path / "evidence"
    monitor = tmp_path / "monitor"
    _write(evidence / "2026-01-01" / "old.json")
    _write(evidence / "2026-05-01" / "active.json")
    _write(monitor / "samples" / "2026-01-02.jsonl", '{"ts":"2026-01-02T00:00:00Z"}\n')
    _write(monitor / "daily" / "2026-05-02.json", '{"date":"2026-05-02"}')
    _write(monitor / "alerts.jsonl", '{"ts":"2026-01-03T00:00:00Z"}\n')
    return evidence, monitor


def test_default_roots_include_bus_monitor():
    assert er.DEFAULT_MONITOR_ROOT == REPO_ROOT / "bus" / "monitor"
    assert er.DEFAULT_EVIDENCE_ROOT in er.DEFAULT_ROOTS
    assert er.DEFAULT_MONITOR_ROOT in er.DEFAULT_ROOTS
    assert "bus/monitor" in POLICY_DOC.read_text(encoding="utf-8")


def test_scan_roots_covers_monitor_and_evidence(tmp_path):
    evidence, monitor = _tree(tmp_path)
    report = er.scan_roots([evidence, monitor], 90, er.parse_as_of(AS_OF))
    paths = {item["path"]: item for item in report["files"]}
    assert len(paths) == 5
    assert any(p.endswith("monitor/samples/2026-01-02.jsonl") for p in paths)
    assert any(p.endswith("monitor/alerts.jsonl") for p in paths)
    assert any(p.endswith("monitor/daily/2026-05-02.json") for p in paths)
    expired = [p for p, it in paths.items() if it["bucket"] == "expired"]
    active = [p for p, it in paths.items() if it["bucket"] == "active"]
    assert len(expired) == 3
    assert len(active) == 2
    assert report["summary"]["expired"]["count"] == 3
    assert len(report["roots"]) == 2
    assert report["mode"] == "report-only"


def test_default_cli_reports_monitor_without_deleting(tmp_path, monkeypatch, capsys):
    evidence, monitor = _tree(tmp_path)
    monkeypatch.setattr(er, "DEFAULT_ROOTS", (evidence, monitor))
    monkeypatch.setattr(er, "DEFAULT_EVIDENCE_ROOT", evidence)
    monkeypatch.setattr(er, "DEFAULT_MONITOR_ROOT", monitor)
    before = sorted(
        str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file()
    )

    rc = er.main(["--as-of", AS_OF, "--format", "json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "report-only"
    assert any("monitor" in item["path"] for item in payload["files"])
    after = sorted(
        str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file()
    )
    assert after == before  # report-only never deletes/changes files


def test_default_cli_delete_refused_without_explicit_root(
    tmp_path, monkeypatch, capsys
):
    evidence, monitor = _tree(tmp_path)
    monkeypatch.setattr(er, "DEFAULT_ROOTS", (evidence, monitor))
    rc = er.main(["--as-of", AS_OF, "--delete", "--confirm-delete"])
    assert rc == 2
    assert "--root" in capsys.readouterr().err
    assert (evidence / "2026-01-01" / "old.json").exists()


def test_monitor_waiver_malformed_fails_closed(tmp_path):
    evidence, monitor = _tree(tmp_path)
    _write(monitor / "waivers" / "2026-05-01-waiver.json", "{not json")
    # scan_roots raises WaiverError from monitor root (fail-closed)
    try:
        er.scan_roots([evidence, monitor], 90, er.parse_as_of(AS_OF))
    except er.WaiverError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected WaiverError from malformed monitor waiver")
