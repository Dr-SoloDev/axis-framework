"""Guard tests for test-trust policy — locked / flaky / forbidden (SDLC phase2).

Policy: docs/plans/TEST-TRUST-POLICY-v1.0.md (EX-7)
- pytest.ini registers ``locked`` and ``flaky`` markers
- tests/locked-tests.txt has a strict one-entry-per-line format
- **bidirectional:** manifest entries == tests collected with ``-m locked``
- every manifest nodeid exists in the real pytest collection (no dangling)
- every ``@pytest.mark.locked`` test appears in the manifest
- every ``@pytest.mark.flaky`` test carries owner / ticket / deadline

7 locked tests are approved (CEO 2026-12-15) and marked in source.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from datetime import date
from functools import lru_cache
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


@lru_cache(maxsize=None)
def _collect_nodeids(marker_expr: str | None = None) -> frozenset[str]:
    """Collect real pytest nodeids (optionally with a -m marker expression)."""
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/",
        "--collect-only",
        "-q",
        "-o",
        "addopts=",
        "-p",
        "no:cacheprovider",
    ]
    if marker_expr:
        cmd += ["-m", marker_expr]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=240,
    )
    assert proc.returncode == 0, (
        f"pytest collection failed for marker={marker_expr!r}: "
        f"{(proc.stdout or '')[-400:]} {(proc.stderr or '')[-400:]}"
    )
    ids = {
        line.strip()
        for line in proc.stdout.splitlines()
        if "::" in line and line.strip().startswith("tests/")
    }
    assert ids, f"collection returned no nodeids for marker={marker_expr!r}"
    return frozenset(ids)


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


def test_manifest_and_locked_markers_are_bidirectional() -> None:
    """Manifest entries must equal the tests collected by ``-m locked``."""
    manifest_ids = {entry["nodeid"] for entry in _manifest_entries()}
    collected_locked = set(_collect_nodeids("locked"))
    missing_marker = sorted(manifest_ids - collected_locked)
    not_in_manifest = sorted(collected_locked - manifest_ids)
    assert not missing_marker, (
        "manifest entries not collected with -m locked (missing @pytest.mark.locked "
        f"or wrong nodeid): {missing_marker}"
    )
    assert not not_in_manifest, (
        f"tests marked @pytest.mark.locked but not in manifest: {not_in_manifest}"
    )


def test_locked_manifest_nodeids_exist_in_collection() -> None:
    """Every manifest nodeid must exist in the real pytest collection."""
    manifest_ids = {entry["nodeid"] for entry in _manifest_entries()}
    all_ids = set(_collect_nodeids(None))
    dangling = sorted(manifest_ids - all_ids)
    assert not dangling, f"dangling locked-tests.txt nodeids: {dangling}"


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

# ── Locked-tests diff gate (scripts/validate-locked-diff.py) ──────────────


def _load_locked_diff():
    import importlib.util

    script = REPO_ROOT / "scripts" / "validate-locked-diff.py"
    spec = importlib.util.spec_from_file_location("validate_locked_diff", script)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_diff_gate_allows_unrelated_changes() -> None:
    mod = _load_locked_diff()
    ok, msg = mod.evaluate_changes(
        {"docs/STATUS.md"}, set(), {"tests/test_auto_qa_gate.py"}
    )
    assert ok and "no locked test file changed" in msg


def test_diff_gate_requires_label_and_manifest_for_locked_test_change() -> None:
    mod = _load_locked_diff()
    locked = {"tests/test_auto_qa_gate.py"}
    changed = {"tests/test_auto_qa_gate.py"}

    ok, msg = mod.evaluate_changes(changed, set(), locked)
    assert not ok
    assert "test-change" in msg
    assert "tests/locked-tests.txt" in msg

    ok, msg = mod.evaluate_changes(changed, {"test-change"}, locked)
    assert not ok and "tests/locked-tests.txt" in msg

    ok, msg = mod.evaluate_changes(changed | {"tests/locked-tests.txt"}, set(), locked)
    assert not ok and "test-change" in msg

    ok, msg = mod.evaluate_changes(
        changed | {"tests/locked-tests.txt"}, {"test-change"}, locked
    )
    assert ok and "allowed" in msg


def test_diff_gate_reads_locked_files_from_manifest() -> None:
    mod = _load_locked_diff()
    locked = mod.locked_test_files()
    assert "tests/test_auto_qa_gate.py" in locked
    assert "tests/locked-tests.txt" not in locked
