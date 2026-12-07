"""Content pack eval runner: expectations are declared and compared, never skipped."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "eval_content_pack.py"
spec = importlib.util.spec_from_file_location("eval_content_pack", SCRIPT)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def _case(**overrides) -> dict:
    case = {
        "id": "c1",
        "brief": "โพสต์ขายของ",
        "profile": "social_post",
        "output": "เสื้อยืดคอตตอน สั่งซื้อได้เลยที่ลิงก์ #cotton #shirt",
        "expect": {"ok": True, "codes": []},
    }
    case.update(overrides)
    return case


def test_load_cases_skips_comments_and_reports_bad_lines(tmp_path: Path) -> None:
    path = tmp_path / "cases.jsonl"
    path.write_text(
        "# comment\n\n"
        + json.dumps(_case())
        + "\n{not json\n"
        + json.dumps({"no": "id"})
        + "\n",
        encoding="utf-8",
    )
    cases, problems = runner.load_cases(path)
    assert len(cases) == 1
    assert any("invalid JSON" in problem for problem in problems)
    assert any("must be an object with an id" in problem for problem in problems)


def test_load_cases_missing_file_is_a_problem(tmp_path: Path) -> None:
    cases, problems = runner.load_cases(tmp_path / "nope.jsonl")
    assert cases == []
    assert problems and "cannot read" in problems[0]


def test_evaluate_matches_expectation() -> None:
    row = runner.evaluate(_case())
    assert row["verdict"] == "PASS"
    assert row["actual_ok"] is True


def test_evaluate_flags_a_wrong_expectation() -> None:
    row = runner.evaluate(_case(expect={"ok": False, "codes": ["banned_claim"]}))
    assert row["verdict"] == "FAIL"
    assert row["actual_ok"] is True
    assert row["expected_codes"] == ["banned_claim"]


def test_evaluate_requires_expected_codes_to_be_present() -> None:
    case = _case(
        output="ครีมนี้รักษาโรคหายขาด สั่งซื้อเลย",
        profile="ad_copy",
        expect={"ok": False, "codes": ["placeholder_left"]},
    )
    row = runner.evaluate(case)
    assert row["verdict"] == "FAIL"  # banned_claim is there, placeholder_left is not
    assert "banned_claim" in row["actual_codes"]


def test_human_sheet_is_blind(tmp_path: Path) -> None:
    path = tmp_path / "sheet.md"
    written = runner.human_sheet([_case(), _case(id="c2")], path)
    text = path.read_text(encoding="utf-8")
    assert written == 2
    assert "blind human review" in text
    assert "expected" not in text.lower()
    assert "| c1 |" in text and "| c2 |" in text


def test_main_exit_codes(tmp_path: Path, capsys) -> None:
    good = tmp_path / "good.jsonl"
    good.write_text(json.dumps(_case()) + "\n", encoding="utf-8")
    assert runner.main(["--dataset", str(good), "--json"]) == 0

    bad = tmp_path / "bad.jsonl"
    bad.write_text(json.dumps(_case(expect={"ok": False})) + "\n", encoding="utf-8")
    assert runner.main(["--dataset", str(bad)]) == 1
    assert "result: FAIL" in capsys.readouterr().out

    broken = tmp_path / "broken.jsonl"
    broken.write_text("{nope\n", encoding="utf-8")
    assert runner.main(["--dataset", str(broken)]) == 2
