"""Team scorecard (PDCA-E Check step): tolerant input, honest grading."""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "team-scorecard.py"
spec = importlib.util.spec_from_file_location("team_scorecard", SCRIPT)
card = importlib.util.module_from_spec(spec)
spec.loader.exec_module(card)

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


def _task(
    task_id: str,
    *,
    status: str,
    module: str = "cfo",
    minutes_ago: int = 10,
    artifact: bool = True,
    error: str | None = None,
    cycle_s: int = 2,
) -> dict:
    created = NOW - timedelta(minutes=minutes_ago)
    record = {
        "task_id": task_id,
        "module": module,
        "dept": module,
        "status": status,
        "created_at": created.isoformat(),
        "started_at": created.isoformat(),
        "completed_at": (created + timedelta(seconds=cycle_s)).isoformat(),
        "artifact_refs": [f"content/{task_id}.md"] if artifact else [],
    }
    if error:
        record["error"] = {"code": error}
    return record


def _write(tasks_root: Path, records: list[dict]) -> None:
    tasks_root.mkdir(parents=True, exist_ok=True)
    for index, record in enumerate(records):
        (tasks_root / f"task-{index:012x}.json").write_text(
            json.dumps(record), encoding="utf-8"
        )


def _report(tmp_path: Path, records: list[dict], *, days: int = 7, ledger=None) -> dict:
    tasks = tmp_path / "tasks"
    _write(tasks, records)
    ledger_path = tmp_path / "ledger.jsonl"
    if ledger is not None:
        ledger_path.write_text(
            "\n".join(json.dumps(row) for row in ledger) + "\n", encoding="utf-8"
        )
    org = tmp_path / "departments.json"
    org.write_text(
        json.dumps(
            {"operational": [{"id": "cfo", "mcp": "cfo", "certification": "D1–D4"}]}
        ),
        encoding="utf-8",
    )
    return card.scorecard(
        tasks_root=tasks, ledger_path=ledger_path, org_path=org, days=days, now=NOW
    )


def test_bad_json_file_is_counted_not_fatal(tmp_path: Path) -> None:
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    (tasks / "task-good.json").write_text(json.dumps({"status": "completed"}))
    (tasks / "task-bad.json").write_text("{not json")
    records, unparsed = card.load_tasks(tasks)
    assert len(records) == 1
    assert unparsed == 1


def test_window_excludes_old_records(tmp_path: Path) -> None:
    report = _report(
        tmp_path,
        [
            _task("task-new", status="completed", minutes_ago=10),
            _task("task-old", status="completed", minutes_ago=60 * 24 * 30),
        ],
    )
    assert report["records_in_window"] == 1
    assert report["departments"]["cfo"]["completed"] == 1


def test_completion_and_artifact_rates(tmp_path: Path) -> None:
    report = _report(
        tmp_path,
        [
            _task("task-a", status="completed"),
            _task("task-b", status="completed", artifact=False),
            _task("task-c", status="failed", error="TIMEOUT"),
            _task("task-d", status="failed", error="TIMEOUT"),
        ],
    )
    group = report["departments"]["cfo"]
    assert group["finished"] == 4
    assert group["completion_rate"] == 0.5
    assert group["artifact_rate"] == 0.5
    assert group["status"] == card.RED


def test_insufficient_data_is_never_green(tmp_path: Path) -> None:
    report = _report(tmp_path, [_task("task-a", status="completed")])
    assert report["departments"]["cfo"]["status"] == card.GREY


def test_repeated_failure_code_is_red(tmp_path: Path) -> None:
    report = _report(
        tmp_path,
        [
            _task(f"task-{index}", status="failed", error="BUS_DOWN")
            for index in range(card.REPEAT_FAILURE_RED)
        ]
        + [_task("task-ok", status="completed")],
    )
    group = report["departments"]["cfo"]
    assert group["repeat_failure"] is True
    assert group["status"] == card.RED
    assert any("escalate" in hint for hint in group["pdca"])


def test_grading_thresholds() -> None:
    assert card.grade(0.95, good=0.9, warn=0.8) == card.GREEN
    assert card.grade(0.85, good=0.9, warn=0.8) == card.AMBER
    assert card.grade(0.5, good=0.9, warn=0.8) == card.RED
    assert card.grade(100, good=180, warn=600, higher_is_better=False) == card.GREEN
    assert card.grade(300, good=180, warn=600, higher_is_better=False) == card.AMBER
    assert card.grade(900, good=180, warn=600, higher_is_better=False) == card.RED
    assert card.grade(None, good=1, warn=0) == card.GREY


def test_cost_is_unavailable_without_ledger(tmp_path: Path) -> None:
    report = _report(tmp_path, [_task("task-a", status="completed")])
    assert report["cost"]["status"] == "unavailable"
    assert "unavailable" in card.render(report)


def test_ledger_cost_is_per_agent_not_per_department(tmp_path: Path) -> None:
    report = _report(
        tmp_path,
        [_task("task-a", status="completed")],
        ledger=[
            {"ts": NOW.isoformat(), "agent": "cfo", "cost": 0.5},
            {"ts": NOW.isoformat(), "agent": "cfo", "cost": 0.25},
            {"ts": NOW.isoformat(), "agent": "coo", "cost": 0.1},
        ],
    )
    assert report["cost"]["status"] == "ok"
    assert report["cost"]["total_cost_usd"] == 0.85
    assert report["cost"]["per_agent"]["cfo"] == 0.75
    assert "unavailable" in report["cost"]["per_department"]


def test_certification_comes_from_the_org_model(tmp_path: Path) -> None:
    report = _report(tmp_path, [_task("task-a", status="completed")])
    assert report["departments"]["cfo"]["certification"] == "D1–D4"


def test_render_is_stable_text(tmp_path: Path) -> None:
    text = card.render(_report(tmp_path, [_task("task-a", status="completed")]))
    assert "PDCA-E Scorecard" in text
    assert "cfo" in text
    assert "PDCA next steps" in text


def test_empty_window_is_not_reported_as_green(tmp_path: Path) -> None:
    report = _report(tmp_path, [_task("task-old", status="completed", minutes_ago=60 * 24 * 30)])
    assert report["departments"] == {}
    text = card.render(report)
    assert "no data in this window" in text
    assert "every measured department is green" not in text


# ── Second source: git delivery history + stale status facts ─────────


def _git_repo(tmp_path: Path) -> Path:
    import subprocess

    repo = tmp_path / "repo"
    repo.mkdir()

    def run(*args: str) -> None:
        subprocess.run(
            ["git", "-C", str(repo), *args],
            check=True,
            capture_output=True,
            text=True,
        )

    run("init", "-q", "-b", "main")
    run("config", "user.email", "t@example.com")
    run("config", "user.name", "t")
    (repo / "a.txt").write_text("1", encoding="utf-8")
    run("add", ".")
    run("commit", "-q", "-m", "feat: base")
    run("checkout", "-q", "-b", "feature")
    (repo / "b.txt").write_text("2", encoding="utf-8")
    run("add", ".")
    run("commit", "-q", "-m", "feat: work")
    (repo / "c.txt").write_text("3", encoding="utf-8")
    run("add", ".")
    run("commit", "-q", "-m", "fix: review")
    run("checkout", "-q", "main")
    run("merge", "-q", "--no-ff", "feature", "-m", "Merge pull request #7 from o/feature")
    return repo


def test_merged_pr_numbers_reads_history(tmp_path: Path) -> None:
    repo = _git_repo(tmp_path)
    assert card.merged_pr_numbers(repo) == {7}


def test_delivery_stats_counts_commits_and_rework(tmp_path: Path) -> None:
    repo = _git_repo(tmp_path)
    stats = card.delivery_stats(repo, 0, NOW)
    assert stats["status"] == "ok"
    assert stats["deliveries"] == 1
    assert stats["commits_total"] == 2
    assert stats["fix_commits"] == 1
    assert stats["rework_proxy"] == 0.5


def test_delivery_stats_without_git_is_unavailable(tmp_path: Path) -> None:
    stats = card.delivery_stats(tmp_path / "not-a-repo", 0, NOW)
    assert stats["status"] == "unavailable"


def test_stale_brain_items_only_flags_merged_prs() -> None:
    pending = [
        "merge PR #151 feat/delegate-skill → main เมื่อ CI เขียว",
        "mobile / QR / remote — PARKED",
        "follow up #999",
    ]
    stale = card.stale_brain_items(pending, {151})
    assert [row["merged_prs"] for row in stale] == [[151]]
    assert "151" in stale[0]["item"]


def test_load_brain_pending_reads_last_session(tmp_path: Path) -> None:
    path = tmp_path / "memory.json"
    path.write_text(
        json.dumps(
            {"sessions": [{"pending_next": ["old"]}, {"pending_next": ["merge PR #1"]}]}
        ),
        encoding="utf-8",
    )
    assert card.load_brain_pending(path) == ["merge PR #1"]
    assert card.load_brain_pending(tmp_path / "missing.json") is None


def test_doc_mismatches_flags_stale_counts(tmp_path: Path) -> None:
    org = tmp_path / "departments.json"
    org.write_text(
        json.dumps({"operational": [{}, {}], "planned": [{}]}), encoding="utf-8"
    )
    status = tmp_path / "STATUS.md"
    status.write_text(
        "| **Operational departments** | **1** |\n| Planned departments | **1** |\n",
        encoding="utf-8",
    )
    index = tmp_path / "INDEX.md"
    index.write_text("Planned departments (profile only, no MCP): 1\n", encoding="utf-8")
    registry = tmp_path / "module-registry.json"
    registry.write_text(json.dumps({"_meta": {}, "a": {}, "b": {}}), encoding="utf-8")
    result = card.doc_mismatches(org, status, index, registry)
    assert result["status"] == "ok"
    assert any("Operational departments" in item for item in result["mismatches"])
    assert not any("INDEX" in item for item in result["mismatches"])


def test_doc_mismatches_clean_when_consistent(tmp_path: Path) -> None:
    org = tmp_path / "departments.json"
    org.write_text(json.dumps({"operational": [{}], "planned": []}), encoding="utf-8")
    status = tmp_path / "STATUS.md"
    status.write_text("| **Operational departments** | **1** |\n", encoding="utf-8")
    index = tmp_path / "INDEX.md"
    index.write_text("Planned departments (profile only, no MCP): 0\n", encoding="utf-8")
    registry = tmp_path / "module-registry.json"
    registry.write_text(json.dumps({"_meta": {}, "a": {}}), encoding="utf-8")
    assert card.doc_mismatches(org, status, index, registry)["mismatches"] == []


def test_area_of_maps_paths() -> None:
    assert card.area_of("solocorp_app/app.py") == "solocorp_app"
    assert card.area_of("axis_mcp/caio/tools.py") == "CAIO"
    assert card.area_of("axis_mcp/coo.py") == "COO"
    assert card.area_of("central_bus/main.py") == "Central Bus"
    assert card.area_of("unknown.txt") == "other"


def test_rework_by_area_counts_fix_share(tmp_path: Path) -> None:
    repo = _git_repo(tmp_path)
    result = card.rework_by_area(repo, 0, NOW)
    assert result["status"] == "ok"
    other = next(row for row in result["areas"] if row["area"] == "other")
    # 3 commits touch 'other' (feat base, feat work, fix review) → 1/3 rework
    assert other["commits"] == 3
    assert other["rework"] == 1
    assert other["share"] == 0.333


def test_rework_by_area_without_git_is_unavailable(tmp_path: Path) -> None:
    assert card.rework_by_area(tmp_path / "not-a-repo", 0, NOW)["status"] == "unavailable"
