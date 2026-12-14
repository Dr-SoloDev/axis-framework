"""Guard tests for test-trust policy — locked / flaky / forbidden (SDLC phase2).

Policy: docs/plans/TEST-TRUST-POLICY-v1.0.md (EX-7)
- pytest.ini registers ``locked`` and ``flaky`` markers
- tests/locked-tests.txt has a strict one-entry-per-line format
- every ``@pytest.mark.locked`` test appears in the manifest
- every ``@pytest.mark.flaky`` test carries owner / ticket / deadline

No test is locked or marked flaky yet — the manifest is intentionally empty
until CEO/CTO approve the proposed candidate list in the policy doc.
"""

from __future__ import annotations

import ast
import re
from datetime import date
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
PYTEST_INI = REPO_ROOT / "pytest.ini"
MANIFEST = REPO_ROOT / "tests" / "locked-tests.txt"
TESTS_DIR = REPO_ROOT / "tests"

ENTRY_RE = re.compile(
    r"^(?P<nodeid>[^\s|]+)\s*\|\s*owner=(?P<owner>[^|]+?)\s*\|\s*"
    r"date=(?P<date>\d{4}-\d{2}-\d{2})\s*\|\s*reason=(?P<reason>.+?)\s*$"
)


def _manifest_entries() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for raw in MANIFEST.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = ENTRY_RE.match(line)
        if not match:
            pytest.fail(f"locked-tests.txt: malformed line: {raw!r}")
        entry = match.groupdict()
        entry["owner"] = entry["owner"].strip()
        entry["reason"] = entry["reason"].strip()
        entries.append(entry)
    return entries


def _decorator_name(node: ast.AST) -> str:
    """Return dotted name for a decorator expression (best effort)."""
    parts: list[str] = []
    cur: ast.AST | None = node
    while isinstance(cur, ast.Call):
        cur = cur.func
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def _iter_test_files() -> list[Path]:
    return sorted(p for p in TESTS_DIR.glob("test_*.py"))


def _locked_marked_nodeids() -> set[str]:
    marked: set[str] = set()
    for path in _iter_test_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        rel = str(path.relative_to(REPO_ROOT))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not node.name.startswith("test_"):
                continue
            names = [_decorator_name(d) for d in node.decorator_list]
            if not any(n.endswith("mark.locked") for n in names):
                continue
            # find enclosing class if any
            owners = [
                parent
                for parent in ast.walk(tree)
                if isinstance(parent, ast.ClassDef) and node in parent.body
            ]
            if owners:
                marked.add(f"{rel}::{owners[0].name}::{node.name}")
            else:
                marked.add(f"{rel}::{node.name}")
    return marked


def _flaky_decorators() -> list[tuple[str, ast.AST]]:
    found: list[tuple[str, ast.AST]] = []
    for path in _iter_test_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        rel = str(path.relative_to(REPO_ROOT))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                if _decorator_name(dec).endswith("mark.flaky"):
                    found.append((f"{rel}::{node.name}", dec))
    return found


def test_pytest_ini_declares_locked_and_flaky_markers() -> None:
    ini = PYTEST_INI.read_text(encoding="utf-8")
    markers_block = ini.split("markers =", 1)[1] if "markers =" in ini else ""
    assert re.search(r"^\s*locked:", markers_block, re.MULTILINE), (
        "locked marker missing"
    )
    assert re.search(r"^\s*flaky:", markers_block, re.MULTILINE), "flaky marker missing"
    assert re.search(r"^\s*live:", markers_block, re.MULTILINE), "live marker missing"


def test_locked_manifest_exists_and_format_is_valid() -> None:
    assert MANIFEST.is_file(), "tests/locked-tests.txt missing"
    seen: set[str] = set()
    for entry in _manifest_entries():
        nodeid = entry["nodeid"]
        assert nodeid not in seen, f"duplicate locked entry: {nodeid}"
        seen.add(nodeid)
        file_part = nodeid.split("::", 1)[0]
        assert (REPO_ROOT / file_part).is_file(), (
            f"locked nodeid points to missing file: {nodeid}"
        )
        assert entry["owner"], f"owner empty: {nodeid}"
        assert entry["reason"], f"reason empty: {nodeid}"
        try:
            date.fromisoformat(entry["date"])
        except ValueError as exc:
            pytest.fail(f"bad date for {nodeid}: {entry['date']!r} ({exc})")


def test_locked_marked_tests_must_be_in_manifest() -> None:
    manifest_ids = {entry["nodeid"] for entry in _manifest_entries()}
    marked = _locked_marked_nodeids()
    missing = sorted(marked - manifest_ids)
    assert not missing, (
        "tests marked @pytest.mark.locked must be listed in tests/locked-tests.txt: "
        f"{missing}"
    )


def test_flaky_marked_tests_must_carry_owner_ticket_deadline() -> None:
    for nodeid, dec in _flaky_decorators():
        assert isinstance(dec, ast.Call), (
            f"{nodeid}: @pytest.mark.flaky must carry owner=, ticket=, deadline="
        )
        kwargs = {kw.arg: kw.value for kw in dec.keywords if kw.arg}
        for field in ("owner", "ticket", "deadline"):
            assert field in kwargs, f"{nodeid}: flaky marker missing {field}="
            value = kwargs[field]
            assert isinstance(value, ast.Constant) and str(value.value).strip(), (
                f"{nodeid}: flaky {field}= must be a non-empty constant"
            )
        deadline = kwargs["deadline"].value
        try:
            date.fromisoformat(str(deadline))
        except ValueError as exc:
            pytest.fail(f"{nodeid}: bad flaky deadline {deadline!r} ({exc})")
