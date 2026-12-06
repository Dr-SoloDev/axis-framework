#!/usr/bin/env python3
"""Team scorecard for the PDCA-E cycle (read-only).

Reads what the system already records and prints one row per department:

* task records (``central_bus/content/tasks/task-*.json``) → completion rate,
  artifact truth, cycle time, repeated failure codes
* the token ledger (``bus/system/token-ledger.jsonl``) → cost, when it exists
* ``config/departments.json`` → the certification level on file
* git history → merged PRs with a labelled rework proxy (fix/test commits)
* stale status facts → brain pending items that name an already-merged PR,
  and doc counts that disagree with the config source of truth

Nothing is written and nothing is guessed: a missing source is reported as
``unavailable`` with its path, never as a zero. A department with fewer than
``--min-finished`` finished tasks is ``insufficient``, not green.

Run::

    PYTHONPATH=. .venv/bin/python3 scripts/team-scorecard.py --days 7
    PYTHONPATH=. .venv/bin/python3 scripts/team-scorecard.py --days 0 --json
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

PR_RE = re.compile(r"#(\d+)")
FIX_PREFIXES = ("fix", "test", "revert", "hotfix")

#: Median/p90 cycle thresholds (seconds). 180 s is the CEO turn budget.
CYCLE_AMBER_S = 180.0
CYCLE_RED_S = 600.0
#: A department is graded only with this many finished tasks in the window.
MIN_FINISHED = 3
#: The same failure code this many times in the window is a red signal.
REPEAT_FAILURE_RED = 3

GREEN, AMBER, RED, GREY = "green", "amber", "red", "insufficient"
ICON = {GREEN: "🟢", AMBER: "🟡", RED: "🔴", GREY: "⚪"}
RANK = {GREY: 0, GREEN: 1, AMBER: 2, RED: 3}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 1) if values else None


def _p90(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(round(0.9 * (len(ordered) - 1)))))
    return round(ordered[index], 1)


def load_tasks(tasks_root: Path) -> tuple[list[dict[str, Any]], int]:
    """Return (records, unparsed_count). A bad file is counted, never fatal."""

    records: list[dict[str, Any]] = []
    unparsed = 0
    for path in sorted(tasks_root.glob("task-*.json")):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            unparsed += 1
            continue
        if isinstance(document, dict):
            records.append(document)
        else:
            unparsed += 1
    return records, unparsed


def load_ledger(path: Path) -> list[dict[str, Any]] | None:
    """Token ledger rows, or None when the file does not exist."""

    if not path.is_file():
        return None
    rows: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            document = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(document, dict):
            rows.append(document)
    return rows


def load_certification(path: Path) -> dict[str, str]:
    """module/tool id → certification string from the org model (best effort)."""

    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    result: dict[str, str] = {}
    for section in ("operational", "planned"):
        rows = document.get(section)
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            key = str(row.get("mcp") or row.get("id") or "")
            if key:
                result[key] = str(row.get("certification") or f"{section}")
    return result


# ── Second source: git delivery history + stale status facts ──────────


def _git(repo: Path, args: list[str]) -> str | None:
    """Run one read-only git command; None when it fails (never raises)."""

    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def load_brain_pending(path: Path) -> list[str] | None:
    """The last session's pending_next (what /bootstrap shows), or None."""

    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    sessions = document.get("sessions")
    if not isinstance(sessions, list) or not sessions:
        return []
    last = sessions[-1]
    pending = last.get("pending_next") if isinstance(last, dict) else None
    if not isinstance(pending, list):
        return []
    return [str(item) for item in pending]


def _main_ref(repo: Path) -> str:
    """origin/main when the remote ref exists, else HEAD (tests, bare clones)."""

    if _git(repo, ["rev-parse", "--verify", "-q", "origin/main"]) is not None:
        return "origin/main"
    return "HEAD"


def merged_pr_numbers(repo: Path) -> set[int] | None:
    """PR numbers visible as merge commits on origin/main (or HEAD) — offline."""

    output = _git(repo, ["log", "--merges", "--format=%s", _main_ref(repo)])
    if output is None:
        return None
    numbers: set[int] = set()
    for line in output.splitlines():
        if "Merge pull request" in line:
            numbers.update(int(match) for match in PR_RE.findall(line))
    return numbers


def stale_brain_items(pending: list[str], merged: set[int]) -> list[dict[str, Any]]:
    """Pending items that name a PR already merged in the git history."""

    stale: list[dict[str, Any]] = []
    for item in pending:
        numbers = [int(match) for match in PR_RE.findall(item)]
        hit = sorted(number for number in numbers if number in merged)
        if hit:
            stale.append({"item": item, "merged_prs": hit})
    return stale


def delivery_stats(repo: Path, days: int, now: datetime) -> dict[str, Any]:
    """Merged PRs in the window with a clearly-labelled rework proxy."""

    args = ["log", "--merges", "--format=%H"]
    if days > 0:
        args.append(f"--since={(now - timedelta(days=days)).isoformat()}")
    output = _git(repo, [*args, _main_ref(repo)])
    if output is None:
        return {"status": "unavailable", "reason": "git history unreadable"}
    merges = [line.strip() for line in output.splitlines() if line.strip()]
    per_delivery: list[int] = []
    fix_total = 0
    for merge in merges:
        count = _git(
            repo, ["rev-list", "--count", "--no-merges", f"{merge}^1..{merge}^2"]
        )
        if count is None or not count.strip().isdigit():
            continue
        subjects = (
            _git(repo, ["log", "--no-merges", "--format=%s", f"{merge}^1..{merge}^2"])
            or ""
        )
        rows = [line for line in subjects.splitlines() if line.strip()]
        per_delivery.append(len(rows))
        fix_total += sum(1 for line in rows if line.lower().startswith(FIX_PREFIXES))
    total = sum(per_delivery)
    return {
        "status": "ok",
        "deliveries": len(per_delivery),
        "commits_total": total,
        "commits_median": _median([float(value) for value in per_delivery]),
        "fix_commits": fix_total,
        "rework_proxy": round(fix_total / total, 3) if total else None,
        "definition": (
            "rework proxy = fix/test/revert/hotfix commits / branch commits on "
            "merged PRs (squash merges are not counted)"
        ),
    }


AREA_RULES: tuple[tuple[str, str], ...] = (
    ("solocorp_app", "solocorp_app"),
    ("axis_mcp/caio", "CAIO"),
    ("axis_mcp/coo", "COO"),
    ("axis_mcp/departments", "axis_mcp departments"),
    ("axis_mcp", "axis_mcp other"),
    ("central_bus", "Central Bus"),
    ("skills", "skills"),
    ("profiles", "profiles"),
    ("docs", "docs"),
    ("config", "config"),
    ("tests", "tests"),
)


def area_of(path: str) -> str:
    """Map a repo path to the area a fix is about (stable order, first match)."""

    for prefix, name in AREA_RULES:
        if path.startswith(prefix):
            return name
    return "other"


def rework_by_area(repo: Path, days: int, now: datetime) -> dict[str, Any]:
    """fix+test share of the commits that touch each area (rework proxy)."""

    args = ["log", "--no-merges", "--format=@@%s", "--name-only"]
    if days > 0:
        args.append(f"--since={(now - timedelta(days=days)).isoformat()}")
    output = _git(repo, [*args, _main_ref(repo)])
    if output is None:
        return {"status": "unavailable", "reason": "git history unreadable"}
    stats: dict[str, Counter] = defaultdict(Counter)
    for chunk in output.split("@@"):
        lines = [line for line in chunk.splitlines() if line.strip()]
        if not lines:
            continue
        subject, files = lines[0], lines[1:]
        match = re.match(r"(\w+)", subject.lower())
        kind = match.group(1) if match else "other"
        kind = kind if kind in {"feat", "fix", "test", "docs", "chore"} else "other"
        for area in {area_of(path) for path in files}:
            stats[area][kind] += 1
    areas = []
    for area, kinds in stats.items():
        commits = sum(kinds.values())
        rework = kinds["fix"] + kinds["test"]
        areas.append(
            {
                "area": area,
                "commits": commits,
                "rework": rework,
                "share": round(rework / commits, 3) if commits else None,
            }
        )
    areas.sort(key=lambda row: (-(row["share"] or 0), -row["commits"]))
    return {
        "status": "ok",
        "areas": areas,
        "definition": "rework share = fix+test commits / commits touching the area",
    }


def _labelled_count(text: str, label: str) -> int | None:
    match = re.search(re.escape(label) + r"[^\n]*?\|\s*\*\*(\d+)\*\*", text)
    return int(match.group(1)) if match else None


def doc_mismatches(
    org_path: Path,
    status_path: Path,
    index_path: Path,
    registry_path: Path,
) -> dict[str, Any]:
    """Counts written in docs vs the machine-readable source of truth."""

    try:
        org = json.loads(org_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"status": "unavailable", "reason": f"org model unreadable: {org_path}"}
    operational = len(org.get("operational") or [])
    planned = len(org.get("planned") or [])
    mismatches: list[str] = []

    status_text = ""
    try:
        status_text = status_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        mismatches.append(f"{status_path.name}: unreadable")
    for label, expected in (
        ("Operational departments", operational),
        ("Planned departments", planned),
    ):
        found = _labelled_count(status_text, label)
        if found is not None and found != expected:
            mismatches.append(
                f"{status_path.name}: '{label}'={found} but config has {expected}"
            )

    module_count = None
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        module_count = len([key for key in registry if key != "_meta"])
    except (OSError, UnicodeError, json.JSONDecodeError):
        mismatches.append(f"{registry_path.name}: unreadable")
    found = _labelled_count(status_text, "Registry modules")
    if module_count is not None and found is not None and found != module_count:
        mismatches.append(
            f"{status_path.name}: 'Registry modules'={found} but the registry has "
            f"{module_count}"
        )

    try:
        index_text = index_path.read_text(encoding="utf-8")
        match = re.search(
            r"Planned departments \(profile only, no MCP\): (\d+)", index_text
        )
        if match and int(match.group(1)) != planned:
            mismatches.append(
                f"{index_path.name}: planned={match.group(1)} but config has {planned}"
            )
    except (OSError, UnicodeError):
        mismatches.append(f"{index_path.name}: unreadable")
    return {"status": "ok", "mismatches": mismatches}


def grade(
    value: float | None, *, good: float, warn: float, higher_is_better: bool = True
) -> str:
    if value is None:
        return GREY
    if higher_is_better:
        return GREEN if value >= good else AMBER if value >= warn else RED
    return GREEN if value <= good else AMBER if value <= warn else RED


def _worst(statuses: list[str]) -> str:
    return max(statuses, key=lambda item: RANK[item]) if statuses else GREY


def summarize(
    records: list[dict[str, Any]], *, days: int, now: datetime
) -> dict[str, dict[str, Any]]:
    cutoff = now - timedelta(days=days) if days > 0 else None
    groups: dict[str, dict[str, Any]] = {}
    for record in records:
        created = _parse(record.get("created_at"))
        if cutoff is not None and (created is None or created < cutoff):
            continue
        key = str(record.get("module") or record.get("dept") or "unknown")
        group = groups.setdefault(
            key,
            {
                "department": key,
                "open": 0,
                "completed": 0,
                "failed": 0,
                "no_artifact": 0,
                "cycles": [],
                "errors": Counter(),
            },
        )
        status = str(record.get("status") or "unknown")
        if status in {"pending", "running", "routed"}:
            group["open"] += 1
        elif status == "completed":
            group["completed"] += 1
            refs = record.get("artifact_refs") or record.get("result_ref")
            if not refs:
                group["no_artifact"] += 1
            started = _parse(record.get("started_at")) or created
            done = _parse(record.get("completed_at"))
            if started is not None and done is not None and done >= started:
                group["cycles"].append((done - started).total_seconds())
        elif status == "failed":
            group["failed"] += 1
            error = record.get("error")
            code = ""
            if isinstance(error, dict):
                code = str(error.get("code") or error.get("error") or "")
            code = code or str(record.get("error_detail") or "")[:40] or "unknown"
            group["errors"][code] += 1

    for group in groups.values():
        finished = group["completed"] + group["failed"]
        group["finished"] = finished
        group["completion_rate"] = (
            round(group["completed"] / finished, 3) if finished else None
        )
        group["artifact_rate"] = (
            round((group["completed"] - group["no_artifact"]) / group["completed"], 3)
            if group["completed"]
            else None
        )
        group["cycle_p50"] = _median(group["cycles"])
        group["cycle_p90"] = _p90(group["cycles"])
        top = group["errors"].most_common(1)
        group["top_error"] = f"{top[0][0]} ×{top[0][1]}" if top else ""
        group["repeat_failure"] = bool(top and top[0][1] >= REPEAT_FAILURE_RED)
        group["status"] = _status(group)
        group["pdca"] = _pdca(group)
    return groups


def _status(group: dict[str, Any]) -> str:
    if group["finished"] < MIN_FINISHED:
        return GREY
    statuses = [
        grade(group["completion_rate"], good=0.9, warn=0.8),
        RED
        if group["artifact_rate"] is not None and group["artifact_rate"] < 1.0
        else GREEN,
        grade(
            group["cycle_p90"],
            good=CYCLE_AMBER_S,
            warn=CYCLE_RED_S,
            higher_is_better=False,
        ),
        RED if group["repeat_failure"] else GREEN,
    ]
    return _worst(statuses)


def _pdca(group: dict[str, Any]) -> list[str]:
    """Next-step hints for every metric that is not green."""

    hints: list[str] = []
    rate = group["completion_rate"]
    if rate is not None and rate < 0.9:
        hints.append(
            f"P: ตั้งเป้า completion ≥ 0.9 (ตอนนี้ {rate}) · "
            f"C: อ่าน error code จาก task record · "
            f"A: แก้ root cause ของ '{group['top_error'] or 'n/a'}' แล้ววัดซ้ำ"
        )
    if group["artifact_rate"] is not None and group["artifact_rate"] < 1.0:
        hints.append(
            "P: completed ต้องมี artifact ทุกงาน · C: ตรวจ fail-closed path · "
            "A: ถ้า tool สำเร็จแต่ไม่มีไฟล์ = NO_ARTIFACT ไม่ใช่ completed"
        )
    p90 = group["cycle_p90"]
    if p90 is not None and p90 > CYCLE_AMBER_S:
        hints.append(
            f"P: p90 cycle ≤ {int(CYCLE_AMBER_S)}s (ตอนนี้ {p90}) · "
            "C: แยกเวลา queue vs เวลา tool · A: timeout/ปลดล็อกคอขวด"
        )
    if group["repeat_failure"]:
        hints.append(
            f"P: ห้าม error เดิมเกิน {REPEAT_FAILURE_RED} ครั้ง/รอบ · "
            "C: นับจาก task records · A: escalate เรื่องออกแบบ ไม่ใช่เรื่องคน"
        )
    if group["status"] == GREY:
        hints.append(
            f"P: ยังตัดสินไม่ได้ (finished {group['finished']} < {MIN_FINISHED}) · "
            "C: รอข้อมูล · A: อย่าให้คะแนนแทนข้อมูล"
        )
    return hints


def scorecard(
    *,
    tasks_root: Path,
    ledger_path: Path,
    org_path: Path,
    days: int,
    now: datetime | None = None,
    repo: Path | None = None,
    brain_path: Path | None = None,
    status_path: Path | None = None,
    index_path: Path | None = None,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    now = now or _now()
    records, unparsed = load_tasks(tasks_root)
    groups = summarize(records, days=days, now=now)
    ledger = load_ledger(ledger_path)
    cutoff = now - timedelta(days=days) if days > 0 else None
    cost: dict[str, Any] = {
        "source": str(ledger_path),
        "status": "unavailable",
        "total_cost_usd": None,
        "entries": 0,
        "per_agent": {},
        "per_department": "unavailable: ledger rows carry no task/department id",
    }
    if ledger is not None:
        window = [
            row
            for row in ledger
            if cutoff is None
            or (_parse(row.get("ts") or row.get("timestamp")) or cutoff) >= cutoff
        ]
        known = [
            float(row["cost"])
            for row in window
            if isinstance(row.get("cost"), (int, float))
        ]
        per_agent: dict[str, float] = {}
        for row in window:
            if isinstance(row.get("cost"), (int, float)):
                agent = str(row.get("agent") or "unknown")
                per_agent[agent] = round(
                    per_agent.get(agent, 0.0) + float(row["cost"]), 6
                )
        cost.update(
            {
                "status": "ok",
                "entries": len(window),
                "total_cost_usd": round(sum(known), 6) if known else None,
                "per_agent": dict(
                    sorted(per_agent.items(), key=lambda item: -item[1])[:5]
                ),
            }
        )
    certification = load_certification(org_path)
    for key, group in groups.items():
        group["certification"] = certification.get(key, "unknown")

    git_stats = (
        delivery_stats(repo, days, now)
        if repo is not None
        else {"status": "unavailable", "reason": "no repo given"}
    )
    if repo is not None:
        brain_path = brain_path or repo / "brain" / "ceo-memory.json"
        status_path = status_path or repo / "docs" / "STATUS.md"
        index_path = index_path or repo / "profiles" / "INDEX.md"
        registry_path = registry_path or repo / "config" / "module-registry.json"
    rework = (
        rework_by_area(repo, days, now)
        if repo is not None
        else {"status": "unavailable", "reason": "no repo given"}
    )
    merged = merged_pr_numbers(repo) if repo is not None else None
    pending = load_brain_pending(brain_path) if brain_path is not None else None
    brain_stale = (
        stale_brain_items(pending, merged)
        if pending is not None and merged is not None
        else None
    )
    docs = (
        doc_mismatches(org_path, status_path, index_path, registry_path)
        if status_path is not None
        and index_path is not None
        and registry_path is not None
        else {"status": "unavailable", "reason": "paths not given"}
    )
    stale_total = len(brain_stale or []) + len(docs.get("mismatches") or [])
    return {
        "generated_at": now.isoformat(timespec="seconds"),
        "window_days": days,
        "tasks_root": str(tasks_root),
        "records": len(records),
        "records_in_window": sum(
            group["open"] + group["finished"] for group in groups.values()
        ),
        "unparsed": unparsed,
        "departments": dict(sorted(groups.items())),
        "cost": cost,
        "certification_source": str(org_path),
        "git": git_stats,
        "rework_by_area": rework,
        "stale_facts": {
            "brain_pending_total": len(pending) if pending is not None else None,
            "brain_pending_merged": brain_stale,
            "docs": docs,
            "total": stale_total,
        },
    }


def render(report: dict[str, Any]) -> str:
    days = report["window_days"]
    label = f"{days}d" if days else "all"
    lines = [
        f"PDCA-E Scorecard · window {label} · {report['generated_at']}",
        f"source: {report['tasks_root']} "
        f"({report['records']} records, {report['records_in_window']} in window, "
        f"{report['unparsed']} unparsed)",
        "",
        f"{'Department':22} {'Open':>4} {'Fin':>4} {'Rate':>5} {'Artif':>5} "
        f"{'p50':>6} {'p90':>6}  {'Top error':16} {'Cert':12} Status",
    ]
    for group in report["departments"].values():
        rate = (
            "—"
            if group["completion_rate"] is None
            else f"{group['completion_rate']:.2f}"
        )
        artifact = (
            "—" if group["artifact_rate"] is None else f"{group['artifact_rate']:.2f}"
        )
        p50 = "—" if group["cycle_p50"] is None else f"{group['cycle_p50']:.0f}s"
        p90 = "—" if group["cycle_p90"] is None else f"{group['cycle_p90']:.0f}s"
        lines.append(
            f"{group['department']:22} {group['open']:>4} {group['finished']:>4} "
            f"{rate:>5} {artifact:>5} {p50:>6} {p90:>6}  "
            f"{(group['top_error'] or '—')[:16]:16} "
            f"{(group['certification'] or 'unknown')[:12]:12} "
            f"{ICON[group['status']]} {group['status']}"
        )
    cost = report["cost"]
    lines.append("")
    if cost["status"] == "ok":
        lines.append(
            f"cost: {cost['total_cost_usd']} USD over {cost['entries']} entries "
            f"· top agents: {cost['per_agent']}"
        )
        lines.append(f"per-department cost: {cost['per_department']}")
    else:
        lines.append(f"cost: unavailable (no ledger at {cost['source']})")
    git_stats = report.get("git") or {}
    if git_stats.get("status") == "ok":
        lines.append(
            f"git: deliveries={git_stats['deliveries']} · "
            f"commits/delivery median={git_stats['commits_median']} · "
            f"fix={git_stats['fix_commits']}/{git_stats['commits_total']} "
            f"(rework proxy={git_stats['rework_proxy']})"
        )
    else:
        lines.append(f"git: unavailable ({git_stats.get('reason', 'unknown')})")
    rework = report.get("rework_by_area") or {}
    if rework.get("status") == "ok":
        top = [
            f"{row['area']}={row['share']:.0%}({row['rework']}/{row['commits']})"
            for row in rework["areas"][:5]
            if row["share"] is not None
        ]
        lines.append(f"rework by area: {' · '.join(top) or 'no commits'}")
    stale = report.get("stale_facts") or {}
    lines.append(f"stale facts: {stale.get('total', 0)}")
    for row in stale.get("brain_pending_merged") or []:
        lines.append(
            f"  - brain pending already merged: PR {row['merged_prs']} "
            f"→ {row['item'][:80]}"
        )
    for item in (stale.get("docs") or {}).get("mismatches") or []:
        lines.append(f"  - {item}")
    hints = [
        (group["department"], hint)
        for group in report["departments"].values()
        for hint in group["pdca"]
    ]
    lines.append("")
    if hints:
        lines.append("PDCA next steps (one metric per cycle):")
        for department, hint in hints:
            lines.append(f"  [{department}] {hint}")
    elif report["departments"]:
        lines.append("PDCA next steps: none — every measured department is green.")
    else:
        lines.append(
            "PDCA next steps: no data in this window — nothing is measured, "
            "so nothing is green. Widen --days or run real work through the task store."
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    global MIN_FINISHED
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--days", type=int, default=7, help="window in days; 0 = all records"
    )
    parser.add_argument("--min-finished", type=int, default=MIN_FINISHED)
    parser.add_argument("--tasks-root", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--org", type=Path)
    parser.add_argument(
        "--repo", type=Path, default=ROOT, help="repo root for the git/stale sections"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    MIN_FINISHED = max(1, args.min_finished)

    from axis_mcp import paths

    report = scorecard(
        tasks_root=args.tasks_root or paths.central_bus_dir() / "content" / "tasks",
        ledger_path=args.ledger or paths.bus_dir() / "system" / "token-ledger.jsonl",
        org_path=args.org or paths.config_dir() / "departments.json",
        days=max(0, args.days),
        repo=args.repo,
    )
    print(
        json.dumps(report, ensure_ascii=False, indent=2)
        if args.json
        else render(report)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
