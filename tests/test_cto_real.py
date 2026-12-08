"""CTO MCP must do what it says: record calls, run pytest, write evidence.

These tests fail if the 2026-11-30 regression returns — a ``tool_calls`` table
nothing writes, ``qa_run_test`` returning "passed" without a subprocess, or a
pipeline definition that is not persisted.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path

import pytest

from axis_mcp.cto.modules import qa_module
from axis_mcp.cto.shared import db as cto_db
from axis_mcp.cto.shared import pipelines
from axis_mcp.cto.shared.recorder import recorded


@pytest.fixture
def cto_db_path(tmp_path, monkeypatch):
    """Point the singleton DB at a temp file and hand back a fresh connection."""

    manager = cto_db.db_manager
    previous_path = manager.db_path
    previous_conn = manager._conn
    manager._conn = None
    manager.db_path = tmp_path / "cto.db"
    yield manager.db_path
    try:
        asyncio.run(manager.close())
    finally:
        manager.db_path = previous_path
        manager._conn = previous_conn


def _rows(db_path: Path, sql: str, params: tuple = ()) -> list[tuple]:
    import sqlite3

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


# ── recorder ────────────────────────────────────────────────────────────────


def test_recorder_writes_one_row_per_call(cto_db_path: Path) -> None:
    @recorded("qa", "qa_run_test")
    async def fake_tool(x: int, trace_id: str | None = None) -> dict:
        return {"status": "ok", "value": x}

    result = asyncio.run(fake_tool(7, trace_id="trace-123"))
    assert result["value"] == 7

    rows = _rows(
        cto_db_path,
        "SELECT module, tool_name, trace_id, status, input_summary, output_summary "
        "FROM tool_calls",
    )
    assert len(rows) == 1
    module, tool, trace_id, status, inputs, output = rows[0]
    assert (module, tool, trace_id, status) == (
        "qa",
        "qa_run_test",
        "trace-123",
        "completed",
    )
    assert "x=7" in inputs
    assert "value" in output


def test_recorder_preserves_honest_failure_status(cto_db_path: Path) -> None:
    @recorded("engineering", "engineering_build_backend")
    async def not_implemented() -> dict:
        return {"status": "not_implemented"}

    asyncio.run(not_implemented())
    rows = _rows(cto_db_path, "SELECT status FROM tool_calls")
    assert rows == [("not_implemented",)]


def test_recorder_records_exception_then_reraises(cto_db_path: Path) -> None:
    @recorded("qa", "boom")
    async def boom() -> dict:
        raise RuntimeError("kaboom")

    with pytest.raises(RuntimeError):
        asyncio.run(boom())
    rows = _rows(cto_db_path, "SELECT status, error FROM tool_calls")
    assert rows[0][0] == "failed"
    assert "kaboom" in rows[0][1]


# ── qa_run_test: real pytest ────────────────────────────────────────────────


@pytest.fixture
def isolated_qa(tmp_path, monkeypatch):
    """A tiny pytest project inside tmp so the runner is exercised for real."""

    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_probe.py").write_text(
        "def test_one():\n    assert 1 + 1 == 2\n", encoding="utf-8"
    )
    suites = tmp_path / "suites.json"
    suites.write_text(
        json.dumps(
            {
                "suites": {
                    "probe": {"paths": ["tests/test_probe.py"], "timeout_seconds": 120}
                }
            }
        ),
        encoding="utf-8",
    )
    results = tmp_path / "qa_results"
    monkeypatch.setattr(qa_module, "ROOT", root)
    monkeypatch.setattr(qa_module, "SUITES_PATH", suites)
    monkeypatch.setattr(qa_module, "QA_RESULTS_ROOT", results)
    return {"root": root, "results": results, "suites": suites}


def test_qa_run_test_executes_pytest(isolated_qa, cto_db_path: Path) -> None:
    module = qa_module.QAModule()
    result = asyncio.run(module.run_test("probe", "proj-1"))

    assert result["status"] == "ok"
    assert result["implemented"] is True
    assert result["exit_code"] == 0
    assert result["result"] == "passed"
    assert result["evidence_path"].endswith(".json")

    evidence = isolated_qa["results"] / Path(result["evidence_path"]).name
    assert evidence.is_file()
    body = evidence.read_bytes()
    assert hashlib.sha256(body).hexdigest() == result["sha256"]
    payload = json.loads(body)
    assert payload["exit_code"] == 0
    assert "test_probe.py" in " ".join(payload["command"])

    rows = _rows(cto_db_path, "SELECT suite_id, status, evidence_file FROM qa_evidence")
    assert rows == [("probe", "passed", result["evidence_path"])]


def test_qa_run_test_reports_a_failing_suite(isolated_qa, cto_db_path: Path) -> None:
    (isolated_qa["root"] / "tests" / "test_probe.py").write_text(
        "def test_one():\n    assert 1 == 2\n", encoding="utf-8"
    )
    result = asyncio.run(qa_module.QAModule().run_test("probe", "proj-1"))

    assert result["exit_code"] == 1
    assert result["result"] == "failed"
    assert result["status"] == "ok"


def test_qa_run_test_rejects_unknown_and_unsafe_suites() -> None:
    module = qa_module.QAModule()
    unknown = asyncio.run(module.run_test("does-not-exist", "p"))
    assert unknown["status"] == "error"
    assert unknown["error"] == "unknown_suite"
    assert "smoke" in unknown["valid_suites"]

    unsafe = asyncio.run(module.run_test("../../etc/passwd", "p"))
    assert unsafe["status"] == "error"
    assert unsafe["error"] == "invalid_suite_id"


def test_qa_run_test_never_runs_a_path_outside_the_repo(
    isolated_qa, monkeypatch, cto_db_path: Path
) -> None:
    isolated_qa["suites"].write_text(
        json.dumps({"suites": {"escape": {"paths": ["../../etc/passwd"]}}}),
        encoding="utf-8",
    )
    result = asyncio.run(qa_module.QAModule().run_test("escape", "p"))
    assert result["status"] == "error"
    assert result["error"] in {"path_out_of_bounds", "suite_path_missing"}


# ── qa_record_evidence ──────────────────────────────────────────────────────


def test_record_evidence_writes_file_and_row(isolated_qa, cto_db_path: Path) -> None:
    result = asyncio.run(
        qa_module.QAModule().record_evidence("task-1", "probe", "passed", "looks fine")
    )
    assert result["recorded_at"]
    body = (isolated_qa["results"] / Path(result["evidence_path"]).name).read_bytes()
    assert hashlib.sha256(body).hexdigest() == result["sha256"]

    rows = _rows(cto_db_path, "SELECT task_id, status, note FROM qa_evidence")
    assert rows == [("task-1", "passed", "looks fine")]


def test_record_evidence_rejects_invented_status(cto_db_path: Path) -> None:
    result = asyncio.run(
        qa_module.QAModule().record_evidence("t", "probe", "probably-fine")
    )
    assert result["status"] == "error"
    assert result["error"] == "invalid_status"


# ── architect: persistence ──────────────────────────────────────────────────


def test_pipeline_definition_survives_the_call(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_CTO_PIPELINES_PATH", str(tmp_path / "pipelines.json"))
    from axis_mcp.cto.modules.architect_module import ArchitectModule

    architect = ArchitectModule()
    defined = asyncio.run(
        architect.pipeline_define("p1", ["architect", "engineering", "qa"])
    )
    assert defined["persisted"] is True

    readback = asyncio.run(architect.pipeline_get("p1"))
    assert readback["phases"] == ["architect", "engineering", "qa"]

    missing = asyncio.run(architect.pipeline_get("nope"))
    assert missing["status"] == "error"
    assert missing["error"] == "pipeline_not_found"


def test_pipeline_define_rejects_empty_phase_list(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_CTO_PIPELINES_PATH", str(tmp_path / "pipelines.json"))
    result = asyncio.run(pipelines.define("p1", ["  ", ""]))
    assert result["status"] == "error"
    assert result["error"] == "empty_pipeline"


# ── health: measured, not hardcoded ─────────────────────────────────────────


def test_health_is_measured_not_asserted(cto_db_path: Path) -> None:
    from axis_mcp.cto.modules.architect_module import ArchitectModule
    from axis_mcp.cto.modules.engineering_module import EngineeringModule
    from axis_mcp.cto.modules.qa_module import QAModule
    from axis_mcp.cto.shared.cache import cache
    from axis_mcp.cto.tools.unified_tools import unified_health_check

    async def run() -> dict:
        await cache.start()
        try:
            return await unified_health_check(
                ArchitectModule(), EngineeringModule(), QAModule()
            )
        finally:
            await cache.stop()

    health = asyncio.run(run())
    assert health["status"] == "healthy"
    assert health["checks"] == {"db": True, "cache": True, "modules": True}
    assert "usage" in health and health["usage"]["tool_calls"] == 0


def test_health_degrades_when_cache_is_not_running(cto_db_path: Path) -> None:
    from axis_mcp.cto.modules.architect_module import ArchitectModule
    from axis_mcp.cto.modules.engineering_module import EngineeringModule
    from axis_mcp.cto.modules.qa_module import QAModule
    from axis_mcp.cto.shared.cache import cache
    from axis_mcp.cto.tools.unified_tools import unified_health_check

    cache._cleanup_task = None
    health = asyncio.run(
        unified_health_check(ArchitectModule(), EngineeringModule(), QAModule())
    )
    assert health["status"] == "degraded"
    assert health["checks"]["cache"] is False


# ── engineering: codegen sandbox, honest labels ─────────────────────────────


def test_build_generates_real_files_and_registers_them(
    cto_db_path: Path, tmp_path: Path, monkeypatch
) -> None:
    from axis_mcp.cto.modules import engineering_module as eng

    monkeypatch.setattr(eng, "ROOT", tmp_path)

    async def fake_think(prompt: str, system_prompt: str) -> str:
        assert "backend" in prompt
        return (
            '```json\n[{"path": "app/main.py", "content": "print(1)\\n"}, '
            '{"path": "README.md", "content": "# demo\\n"}]\n```'
        )

    monkeypatch.setattr(eng, "_think", fake_think)
    result = asyncio.run(
        eng.EngineeringModule().build_backend("เพิ่ม endpoint /health", "proj-1")
    )

    assert result["status"] == "built"
    assert result["implemented"] is True
    assert result["executes_generated_code"] is False
    assert len(result["files"]) == 2
    for entry in result["files"]:
        on_disk = tmp_path / entry["path"]
        assert on_disk.is_file()
        assert hashlib.sha256(on_disk.read_bytes()).hexdigest() == entry["sha256"]

    rows = _rows(
        cto_db_path,
        "SELECT artifact_path, sha256 FROM build_artifacts ORDER BY artifact_path",
    )
    assert len(rows) == 2
    assert rows[0][0].endswith("README.md")
    assert all(row[1] for row in rows)


def test_build_rejects_path_traversal_without_writing(
    cto_db_path: Path, tmp_path: Path, monkeypatch
) -> None:
    from axis_mcp.cto.modules import engineering_module as eng

    monkeypatch.setattr(eng, "ROOT", tmp_path)

    async def fake_think(prompt: str, system_prompt: str) -> str:
        return '[{"path": "../evil.py", "content": "print(1)"}]'

    monkeypatch.setattr(eng, "_think", fake_think)
    result = asyncio.run(
        eng.EngineeringModule().build_frontend("ทำหน้า login", "proj-1")
    )

    assert result["status"] == "error"
    assert result["error"] == "invalid_path"
    assert result["artifacts"] == []
    assert not (tmp_path.parent / "evil.py").exists()
    assert not (tmp_path / "central_bus" / "cto" / "builds").exists()
    if cto_db_path.exists():
        assert _rows(cto_db_path, "SELECT count(*) FROM build_artifacts")[0][0] == 0


def test_build_invalid_generation_writes_nothing(
    cto_db_path: Path, tmp_path: Path, monkeypatch
) -> None:
    from axis_mcp.cto.modules import engineering_module as eng

    monkeypatch.setattr(eng, "ROOT", tmp_path)

    async def fake_think(prompt: str, system_prompt: str) -> str:
        return "ขอโทษครับ ผมไม่แน่ใจ"

    monkeypatch.setattr(eng, "_think", fake_think)
    result = asyncio.run(
        eng.EngineeringModule().build_backend("เพิ่ม endpoint /health", "proj-1")
    )

    assert result["status"] == "error"
    assert result["error"] == "invalid_generation"
    assert not (tmp_path / "central_bus" / "cto" / "builds").exists()


def test_build_llm_failure_is_reported_not_faked(
    cto_db_path: Path, tmp_path: Path, monkeypatch
) -> None:
    from axis_mcp.cto.modules import engineering_module as eng

    monkeypatch.setattr(eng, "ROOT", tmp_path)

    async def fake_think(prompt: str, system_prompt: str) -> str:
        raise RuntimeError("no model available")

    monkeypatch.setattr(eng, "_think", fake_think)
    result = asyncio.run(
        eng.EngineeringModule().build_backend("เพิ่ม endpoint /health", "proj-1")
    )

    assert result["status"] == "error"
    assert result["error"] == "llm_unavailable"
    assert "no model available" in result["message"]
    assert result["artifacts"] == []


def test_build_reports_quota_sentinel_as_llm_unavailable(
    cto_db_path: Path, tmp_path: Path, monkeypatch
) -> None:
    from axis_mcp.cto.modules import engineering_module as eng

    monkeypatch.setattr(eng, "ROOT", tmp_path)

    async def fake_think(prompt: str, system_prompt: str) -> str:
        return (
            "⚠️ LLM ไม่พร้อม: free-tier/quota หมด: การเรียกผ่าน opencode run "
            "ถูกจำกัด (ADR-017) — ล็อกถึง 2026-12-08T22:27:59+07:00"
        )

    monkeypatch.setattr(eng, "_think", fake_think)
    result = asyncio.run(
        eng.EngineeringModule().build_backend("เพิ่ม endpoint /health", "proj-1")
    )

    assert result["status"] == "error"
    assert result["error"] == "llm_unavailable"
    assert "quota" in result["message"]
    assert result["artifacts"] == []


def test_build_validates_spec_and_project_id(cto_db_path: Path) -> None:
    from axis_mcp.cto.modules.engineering_module import EngineeringModule

    module = EngineeringModule()
    short = asyncio.run(module.build_backend("สั้น", "proj"))
    assert short["error"] == "invalid_spec"
    bad_id = asyncio.run(module.build_backend("เพิ่ม endpoint /health", "../etc"))
    assert bad_id["error"] == "invalid_project_id"


def test_code_review_still_only_records_a_request(cto_db_path: Path) -> None:
    from axis_mcp.cto.modules.engineering_module import EngineeringModule

    review = asyncio.run(EngineeringModule().code_review("artifact", "pr"))
    assert review["status"] == "not_implemented"


def test_register_artifact_hashes_a_real_file(cto_db_path: Path) -> None:
    from axis_mcp.cto.modules.engineering_module import EngineeringModule

    result = asyncio.run(EngineeringModule().register_artifact("proj", "README.md"))
    assert result["status"] == "ok"
    expected = hashlib.sha256((qa_module.ROOT / "README.md").read_bytes()).hexdigest()
    assert result["sha256"] == expected

    missing = asyncio.run(
        EngineeringModule().register_artifact("proj", "does/not/exist.txt")
    )
    assert missing["error"] == "artifact_missing"
