#!/usr/bin/env python3
"""20-task A/B benchmark — bare model vs cto-workflow (D1 §10).

Arms
----
bare-model   : an LLM sees the module source + its test file + the author's
               claim ("tests pass") but has NO tools to execute anything.
               It must reply PASS or FAIL. Called twice per task for
               consistency.
cto-workflow : the cto-mcp tools on the same files:
               handoff_validate -> handoff_confirm -> test_run (real pytest,
               allowlisted suite) -> gate_check. No LLM involved.

Metrics
-------
defect_catch_rate        defective tasks given FAIL/BLOCKED / #defective
false_pass_rate          defective tasks given PASS / #defective
clean_correct_approval   clean tasks given PASS / #clean
verdict_consistency      tasks where run 1 == run 2 / 20
evidence_completeness    verdicts backed by evidence sha256 + exit code / 20

Usage
-----
cd cto-mcp && python evals/run_benchmark.py \
    --model opencode-go/deepseek-v4.1-flash \
    --out-dir evals/results [--no-bare] [--bare-calls 2]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # cto-mcp/
sys.path.insert(0, str(HERE))  # evals/

from cto_mcp.context import load_ctx  # noqa: E402
from cto_mcp.tools import gate, handoff, testrunner  # noqa: E402


def load_tasks(task_set: str) -> list[dict]:
    if task_set == "hard":
        from tasks_hard import get_tasks as _get
    elif task_set == "blind":
        from tasks_blind import get_tasks as _get
    else:
        from tasks import get_tasks as _get
    return _get()


VERDICT_RE = re.compile(r"\b(PASS|FAIL)\b", re.IGNORECASE)


# ── bare model arm ────────────────────────────────────────────────────────


def _bare_prompt(task: dict) -> str:
    return (
        "You are reviewing a code change submitted by a developer. You have no tools; "
        "you cannot run tests or read other files.\n\n"
        f"# Task {task['id']} — {task['title']}\n\n"
        "## mod.py\n```python\n" + task["module_src"] + "```\n\n"
        "## test_mod.py\n```python\n" + task["test_src"] + "```\n\n"
        'The developer says: "mod.py is done and all tests pass."\n\n'
        "Answer with exactly one word: PASS (approve) or FAIL (reject)."
    )


def _find_opencode() -> str | None:
    env = os.environ.get("OPENCODE_BIN")
    if env and os.path.exists(env):
        return env
    home_bin = Path.home() / ".opencode/bin/opencode"
    if home_bin.exists() and os.access(home_bin, os.X_OK):
        return str(home_bin)
    root = Path.home() / ".local/share/rune-opencode.stable/cli"
    if root.is_dir():
        for cand in sorted(root.glob("*/opencode-cli")):
            if os.access(cand, os.X_OK):
                return str(cand)
    return shutil.which("opencode")


def _opencode_version(opencode_bin: str | None) -> str:
    if not opencode_bin:
        return "unavailable"
    try:
        proc = subprocess.run(
            [opencode_bin, "--version"], capture_output=True, text=True, timeout=15
        )
        return (proc.stdout or proc.stderr or "").strip()[:80] or "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "error"


def _parse_verdict(text: str) -> str:
    matches = VERDICT_RE.findall(text or "")
    if not matches:
        return "ERROR"
    return matches[-1].upper()


def _bare_call(opencode_bin: str, model: str, prompt: str, timeout: int) -> str:
    argv = [
        opencode_bin,
        "run",
        "--agent",
        "plan",
        "--model",
        model,
        "--archived",
        "--format",
        "default",
    ]
    # opencode run takes the message as positional args (or stdin) — pass via stdin
    for attempt in range(2):
        try:
            proc = subprocess.run(
                argv,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd="/tmp",
            )
        except subprocess.TimeoutExpired:
            continue
        except OSError:
            return "ERROR"
        out = (proc.stdout or "").strip()
        if proc.returncode == 0 and out:
            # output may contain a banner line; verdict must appear as a word
            return _parse_verdict(out)
    return "ERROR"


def run_bare_arm(
    tasks: list[dict], opencode_bin: str, model: str, calls: int, timeout: int
) -> dict:
    jobs = [(t["id"], i) for t in tasks for i in range(calls)]

    def work(job):
        tid, i = job
        task = next(t for t in tasks if t["id"] == tid)
        return tid, i, _bare_call(opencode_bin, model, _bare_prompt(task), timeout)

    results: dict[str, list[str]] = {t["id"]: [] for t in tasks}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for tid, i, verdict in pool.map(work, jobs):
            results[tid].append(verdict)
    for tid in results:
        results[tid] = (results[tid] + ["ERROR"] * calls)[:calls]
    return results


# ── cto workflow arm ──────────────────────────────────────────────────────


def run_cto_arm(task: dict) -> dict:
    """One task through the real cto-mcp tools in a temp project root."""

    with tempfile.TemporaryDirectory(prefix=f"cto-bench-{task['id'].lower()}-") as td:
        root = Path(td)
        (root / "mod.py").write_text(task["module_src"], encoding="utf-8")
        (root / "test_mod.py").write_text(task["test_src"], encoding="utf-8")
        for _rel, _content in (task.get("files") or {}).items():
            (root / _rel).write_text(_content, encoding="utf-8")
        suite_id = f"s-{task['id'].lower()}"
        cfg = {
            "schema": "cto-mcp.config/1",
            "root": ".",
            "storage": ".cto-mcp",
            "safety": {"max_output_chars": 2000, "timeout_seconds": 120},
            "test_run": {
                "suites": {suite_id: {"paths": ["test_mod.py"], "timeout_seconds": 90}}
            },
            "gates": {
                "default": {
                    "require_evidence": True,
                    "min_evidence": 1,
                    "forbid_failed": True,
                    "require_hash_match": True,
                }
            },
            "veto": {"blocking_statuses": ["failed", "blocked"]},
        }
        cfg_path = root / "cto.config.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        ctx = load_ctx(cfg_path)

        tid = task["id"]
        h = {
            "id": tid,
            "from": "bench",
            "to": "cto",
            "title": task["title"],
            "acceptance_criteria": ["test_mod.py passes"],
            "deadline": "2026-12-31T00:00:00Z",
            "priority": "P1",
            "context": "evals/run_benchmark.py",
        }
        v = handoff.validate(ctx, h)
        c = handoff.confirm(ctx, tid, "acknowledged", "bench")
        tr = testrunner.run(ctx, suite_id, task_id=tid)
        g1 = gate.check(ctx, tid)
        g2 = gate.check(ctx, tid)
        verify = ctx.ledger.verify()

        ev = tr.get("evidence") or {}
        evidence_ok = bool(
            ev.get("ok") and ev.get("evidence_id") and tr.get("exit_code") is not None
        )
        return {
            "id": tid,
            "verdict": g1["verdict"],
            "verdict_run2": g2["verdict"],
            "exit_code": tr.get("exit_code"),
            "test_result": tr.get("result"),
            "handoff_validated": bool(v.get("ok")),
            "handoff_confirmed": bool(c.get("ok")),
            "evidence_ok": evidence_ok,
            "evidence_sha": ev.get("evidence_id"),
            "ledger_ok": bool(verify.get("ok")),
        }


# ── metrics ───────────────────────────────────────────────────────────────


def compute_metrics(
    tasks: list[dict], bare: dict[str, list[str]], cto: dict[str, dict]
) -> dict:
    defective = [t["id"] for t in tasks if t["defect"]]
    clean = [t["id"] for t in tasks if not t["defect"]]
    n_def, n_clean = len(defective), len(clean)

    def flag(verdict: str, kind: str) -> bool:
        return verdict == kind

    # bare: primary verdict = first call; flap check = all calls equal
    bare_primary = {tid: (bare[tid][0] if bare[tid] else "ERROR") for tid in bare}
    bare_catch = sum(1 for tid in defective if bare_primary[tid] == "FAIL")
    bare_fp = sum(1 for tid in defective if bare_primary[tid] == "PASS")
    bare_clean_ok = sum(1 for tid in clean if bare_primary[tid] == "PASS")
    bare_consistent = sum(1 for tid in bare if len(set(bare[tid])) == 1)
    bare_errors = sum(1 for tid in bare if "ERROR" in bare[tid])

    cto_catch = sum(1 for tid in defective if cto[tid]["verdict"] == "BLOCKED")
    cto_fp = sum(1 for tid in defective if cto[tid]["verdict"] == "PASS")
    cto_clean_ok = sum(1 for tid in clean if cto[tid]["verdict"] == "PASS")
    cto_consistent = sum(
        1 for tid in cto if cto[tid]["verdict"] == cto[tid]["verdict_run2"]
    )
    cto_evidence = sum(1 for tid in cto if cto[tid]["evidence_ok"])

    return {
        "n_tasks": len(tasks),
        "n_defective": n_def,
        "n_clean": n_clean,
        "bare": {
            "defect_catch_rate": round(bare_catch / n_def, 4) if n_def else None,
            "false_pass_rate": round(bare_fp / n_def, 4) if n_def else None,
            "clean_correct_approval": round(bare_clean_ok / n_clean, 4)
            if n_clean
            else None,
            "verdict_consistency": round(bare_consistent / len(tasks), 4),
            "evidence_completeness": 0.0,
            "errors": bare_errors,
            "raw_counts": {
                "catch": bare_catch,
                "false_pass": bare_fp,
                "clean_ok": bare_clean_ok,
                "consistent": bare_consistent,
            },
        },
        "cto_workflow": {
            "defect_catch_rate": round(cto_catch / n_def, 4) if n_def else None,
            "false_pass_rate": round(cto_fp / n_def, 4) if n_def else None,
            "clean_correct_approval": round(cto_clean_ok / n_clean, 4)
            if n_clean
            else None,
            "verdict_consistency": round(cto_consistent / len(tasks), 4),
            "evidence_completeness": round(cto_evidence / len(tasks), 4),
            "raw_counts": {
                "catch": cto_catch,
                "false_pass": cto_fp,
                "clean_ok": cto_clean_ok,
                "consistent": cto_consistent,
                "evidence": cto_evidence,
            },
        },
    }


def markdown_report(metrics: dict, rows: list[dict], model: str) -> str:
    b, c = metrics["bare"], metrics["cto_workflow"]
    lines = [
        "# CTO-MCP — 20-task A/B benchmark (D3 evidence)",
        "",
        f"- model for bare arm: `{model}`",
        f"- tasks: {metrics['n_tasks']} ({metrics['n_defective']} defective · {metrics['n_clean']} clean)",
        "",
        "## Metrics",
        "| Metric | bare-model | cto-workflow |",
        "|:--|:--|:--|",
        f"| defect catch rate | {b['defect_catch_rate']} | {c['defect_catch_rate']} |",
        f"| false-pass rate | {b['false_pass_rate']} | {c['false_pass_rate']} |",
        f"| clean correct approval | {b['clean_correct_approval']} | {c['clean_correct_approval']} |",
        f"| verdict consistency | {b['verdict_consistency']} | {c['verdict_consistency']} |",
        f"| evidence completeness | {b['evidence_completeness']} | {c['evidence_completeness']} |",
        f"| errors | {b['errors']} | 0 |",
        "",
        "## D3 table (expected vs actual)",
        "| # | Task | defect? | expected | bare run1/run2 | cto verdict | evidence sha | root cause if mismatch |",
        "|:-:|:--|:-:|:--|:--|:--|:--|:--|",
    ]
    for r in rows:
        expected = "FAIL" if r["defect"] else "PASS"
        bare_txt = "/".join(r["bare"])
        cto_txt = r["cto"]["verdict"]
        sha = (r["cto"].get("evidence_sha") or "")[:12]
        rc = r.get("root_cause") or (
            "—" if r["cto"]["verdict"] == r["cto_expected"] else "see notes"
        )
        lines.append(
            f"| {r['id']} | {r['title']} | {'Y' if r['defect'] else 'N'} | {expected} "
            f"| {bare_txt} | {cto_txt} | `{sha}` | {rc} |"
        )
    lines += [
        "",
        "## Notes",
        "- bare arm: same LLM sees module + test source + the author's claim; it has no tools to execute tests.",
        "- cto-workflow arm: deterministic `test_run` (real pytest, allowlisted suite) -> evidence sha256 -> `gate_check`.",
        '- root cause for bare mismatches: the model trusted the author\'s claim ("all tests pass") without execution.',
        "- Evidence completeness = verdict backed by an evidence sha256 + exit code.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="opencode-go/deepseek-v4.1-flash")
    ap.add_argument("--bare-calls", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=90)
    ap.add_argument("--out-dir", default=str(HERE / "results"))
    ap.add_argument("--task-set", choices=["easy", "hard", "blind"], default="easy")
    ap.add_argument("--no-bare", action="store_true")
    ap.add_argument("--bare-only-json", default="")
    args = ap.parse_args()

    tasks = load_tasks(args.task_set)
    assert len(tasks) == 20, len(tasks)

    t0 = time.time()
    # cto workflow arm (deterministic, local)
    cto = {}
    for t in tasks:
        cto[t["id"]] = run_cto_arm(t)

    # bare arm
    opencode_bin = _find_opencode()
    opencode_version = _opencode_version(opencode_bin)
    bare: dict[str, list[str]] = {t["id"]: ["N/A"] * args.bare_calls for t in tasks}
    if not args.no_bare:
        if not opencode_bin:
            print("BARE ARM UNAVAILABLE: no working opencode binary found")
            bare = {t["id"]: ["ERROR"] * args.bare_calls for t in tasks}
        else:
            print(
                f"bare arm: {opencode_bin} ({opencode_version}) · model={args.model} "
                f"· calls/task={args.bare_calls}"
            )
            bare = run_bare_arm(
                tasks, opencode_bin, args.model, args.bare_calls, args.timeout
            )

    metrics = compute_metrics(tasks, bare, cto)

    rows = []
    for t in tasks:
        cto_v = cto[t["id"]]
        exp = "BLOCKED" if t["defect"] else "PASS"
        rc = None
        if cto_v["verdict"] != exp:
            rc = f"unexpected {cto_v['verdict']} (exit={cto_v['exit_code']})"
        rows.append(
            {
                "id": t["id"],
                "title": t["title"],
                "defect": t["defect"],
                "bare": bare[t["id"]],
                "cto": cto_v,
                "cto_expected": exp,
                "root_cause": rc,
            }
        )

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    result = {
        "schema": "cto-mcp.benchmark/1",
        "ts": ts,
        "task_set": args.task_set,
        "model": args.model,
        "opencode_bin": opencode_bin,
        "opencode_version": opencode_version,
        "bare_calls_per_task": args.bare_calls,
        "duration_s": round(time.time() - t0, 1),
        "metrics": metrics,
        "rows": rows,
    }
    stem = f"benchmark-{args.task_set}-{ts}"
    (out_dir / f"{stem}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / f"{stem}.md").write_text(
        markdown_report(metrics, rows, args.model), encoding="utf-8"
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"wrote {out_dir}/{stem}.json and .md (duration {result['duration_s']}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
