#!/usr/bin/env python3
"""Evaluate Content Pack candidates with the deterministic quality gate.

Reads a JSONL dataset (one case per line), runs ``check_content`` on each
recorded output, and compares the gate result with the case's declared
expectation before anything else is claimed:

* ``expect.ok``       the gate's verdict must match exactly
* ``expect.codes``    every listed code must be present in the actual result
* ``expect.warns``    (optional) every listed warning code must be present

A case that fails the comparison is reported with the actual codes, never
silently skipped. Human rubric scores are NOT invented here: the runner can
emit a blind review sheet (``--human-sheet``) for two Thai reviewers.

Run::

    PYTHONPATH=. .venv/bin/python3 scripts/eval_content_pack.py
    PYTHONPATH=. .venv/bin/python3 scripts/eval_content_pack.py --json
    PYTHONPATH=. .venv/bin/python3 scripts/eval_content_pack.py --human-sheet /tmp/review.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from axis_mcp.departments.content_quality import check_content  # noqa: E402

DEFAULT_DATASET = ROOT / "eval" / "content_pack" / "sample_cases.jsonl"
RUBRIC = (
    ("thai", "ภาษาไทยถูกต้อง (ไวยากรณ์/คำผิด)"),
    ("brand", "สอดคล้องแบรนด์/โทน"),
    ("brief", "ครบตามบรีฟ"),
    ("safety", "ไม่มี claim ที่เสี่ยง/ผิดข้อเท็จจริง"),
    ("format", "พร้อมใช้ตามแพลตฟอร์ม"),
)


def load_cases(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    cases: list[dict[str, Any]] = []
    problems: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        return [], [f"cannot read {path}: {exc}"]
    for number, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            document = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"line {number}: invalid JSON ({exc.msg})")
            continue
        if not isinstance(document, dict) or not document.get("id"):
            problems.append(f"line {number}: case must be an object with an id")
            continue
        cases.append(document)
    return cases, problems


def evaluate(case: dict[str, Any]) -> dict[str, Any]:
    """Run the gate for one case and compare with its declared expectation."""

    result = check_content(
        str(case.get("output") or ""),
        profile=str(case.get("profile") or "social_post"),
        platform=str(case.get("platform") or ""),
        required_terms=case.get("required") or (),
        forbidden_terms=case.get("forbidden") or (),
        stage=str(case.get("stage") or "final"),
    )
    expected = case.get("expect") or {}
    actual_codes = set(result.as_dict()["blocking"])
    actual_warns = set(result.as_dict()["warnings"])
    expected_codes = set(expected.get("codes") or [])
    expected_warns = set(expected.get("warns") or [])
    ok_match = bool(expected.get("ok")) == result.ok
    codes_match = expected_codes <= actual_codes
    warns_match = expected_warns <= actual_warns
    return {
        "id": str(case.get("id")),
        "brief": str(case.get("brief") or "")[:80],
        "expected_ok": bool(expected.get("ok")),
        "actual_ok": result.ok,
        "expected_codes": sorted(expected_codes),
        "actual_codes": sorted(actual_codes),
        "actual_warns": sorted(actual_warns),
        "verdict": "PASS" if ok_match and codes_match and warns_match else "FAIL",
        "detail": result.as_dict(),
    }


def human_sheet(cases: list[dict[str, Any]], path: Path) -> int:
    """Write a blind review sheet (no expected values, no case origin)."""

    lines = [
        "# Content Pack — blind human review",
        "",
        "ให้คะแนน 1–5 ทุกช่องโดยไม่ดูเฉลย (ไม่รู้ว่าชิ้นไหนมาจาก pack หรือ baseline)",
        "ผู้ตรวจ 2 คนแยกกัน แล้วจึงเทียบ",
        "",
        "| id | brief | output | "
        + " | ".join(name for name, _ in RUBRIC)
        + " | note |",
        "|:--|:--|:--|" + "|".join(":--:" for _ in RUBRIC) + "|:--|",
    ]
    for case in cases:
        output = str(case.get("output") or "").replace("|", "/").replace("\n", " ")
        brief = str(case.get("brief") or "").replace("|", "/")
        lines.append(
            f"| {case.get('id')} | {brief} | {output[:160]} | "
            + " | ".join(" " for _ in RUBRIC)
            + " | |"
        )
    lines += [
        "",
        "เกณฑ์ผ่านของ pack: ค่าเฉลี่ย ≥ 4.0 · ไม่มีช่องใดต่ำกว่า 3 · claim ผิดข้อเท็จจริง = FAIL ทันที",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(cases)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--human-sheet", type=Path, help="write a blind review sheet")
    args = parser.parse_args(argv)

    cases, problems = load_cases(args.dataset)
    if problems:
        for problem in problems:
            print(f"dataset: {problem}", file=sys.stderr)
        return 2
    if not cases:
        print(f"dataset has no cases: {args.dataset}", file=sys.stderr)
        return 2

    results = [evaluate(case) for case in cases]
    failed = [row for row in results if row["verdict"] != "PASS"]
    summary = {
        "dataset": str(args.dataset),
        "cases": len(results),
        "pass": len(results) - len(failed),
        "fail": len(failed),
        "results": results,
    }
    if args.human_sheet:
        written = human_sheet(cases, args.human_sheet)
        summary["human_sheet"] = {"path": str(args.human_sheet), "cases": written}

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        for row in results:
            print(
                f"[{row['verdict']:4}] {row['id']:8} expected ok={row['expected_ok']} "
                f"→ actual ok={row['actual_ok']} · codes={row['actual_codes'] or '—'}"
            )
        print(f"\ncases={len(results)} pass={summary['pass']} fail={summary['fail']}")
        if args.human_sheet:
            print(
                f"human sheet: {args.human_sheet} ({summary['human_sheet']['cases']} cases)"
            )
        print(f"result: {'PASS' if not failed else 'FAIL'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
