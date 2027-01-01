#!/usr/bin/env python3
"""Project isolation check (SOP-08 §2 ขั้นที่ 4 · ADR-048 project isolation).

Fail-closed guard: repo นี้ต้องเก็บเฉพาะงานของ project ตัวเอง
(1 repo = 1 project). ตรวจ 3 อย่าง:

  1. `.solocorp-project-id` ตรงกับ env `SOLOCORP_PROJECT_ID` (ถ้ามีการ set)
  2. ไม่มี tracked/untracked path ที่มีชื่อ external project (default: ginva)
  3. path ที่ยกเว้น (ถ้ามี) ต้องประกาศใน config ชัดเจน ไม่ใช่ซ่อนเงียบ ๆ

Config (optional): config/project-isolation.json
    {"external_projects": ["ginva"], "allow_paths": ["bus/dispatch/"]}

Usage:
    python scripts/check-project-isolation.py [--json] [--quiet]

Exit codes: 0 = clean · 1 = violation · 2 = ตรวจไม่ได้ (fail-closed)
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_REL = "config/project-isolation.json"
ID_FILE = ".solocorp-project-id"
ENV_ID = "SOLOCORP_PROJECT_ID"
DEFAULT_PROJECT = "solocorp"
DEFAULT_EXTERNAL = ["ginva"]


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=False
    )


def _load_config() -> dict:
    path = ROOT / CONFIG_REL
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"FAIL: {CONFIG_REL} ไม่ใช่ JSON ที่ถูกต้อง: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    if not isinstance(data, dict):
        print(f"FAIL: {CONFIG_REL} ต้องเป็น object", file=sys.stderr)
        raise SystemExit(2)
    return data


def _project_id() -> tuple[str, list[str]]:
    notes: list[str] = []
    path = ROOT / ID_FILE
    file_id = path.read_text(encoding="utf-8").strip() if path.exists() else ""
    if not file_id:
        notes.append(f"ADVISORY: ไม่มี {ID_FILE} — ใช้ default '{DEFAULT_PROJECT}'")
        file_id = DEFAULT_PROJECT
    return file_id, notes


def _changed_paths() -> list[str]:
    """tracked + untracked paths จาก working tree (rename เอา path ปลายทาง)."""
    out = _git("status", "--porcelain=v1", "-uall", "-z").stdout
    tokens = out.split("\0")
    paths: list[str] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if not token:
            continue
        code, path = token[:2], token[3:]
        if "D" in code:  # ไฟล์ถูกลบ/ย้ายออกแล้ว ไม่ใช่การปน
            continue
        paths.append(path)
        if code[0] in "RC":  # rename/copy: token ถัดไปคือ path เดิม
            i += 1
    return paths


def _tracked_paths() -> list[str]:
    out = _git("ls-files", "-z").stdout
    return [p for p in out.split("\0") if p]


def _matches_external(path: str, slugs: list[str]) -> str | None:
    parts = path.lower().replace("\\", "/").split("/")
    for slug in slugs:
        needle = slug.lower()
        if any(needle in part for part in parts):
            return slug
    return None


def _is_allowed(path: str, allow_paths: list[str]) -> bool:
    norm = path.replace("\\", "/")
    return any(norm.startswith(prefix) for prefix in allow_paths)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="พิมพ์ผลเป็น JSON")
    parser.add_argument("--quiet", action="store_true", help="พิมพ์เฉพาะเมื่อ FAIL")
    args = parser.parse_args(argv)

    config = _load_config()
    slugs = config.get("external_projects", DEFAULT_EXTERNAL)
    allow_paths = config.get("allow_paths", [])
    violations: list[str] = []
    notes: list[str] = []

    project_id, id_notes = _project_id()
    notes.extend(id_notes)

    env_id = os.environ.get(ENV_ID, "").strip()
    if env_id and env_id != project_id:
        violations.append(f"mismatch: {ENV_ID}='{env_id}' แต่ {ID_FILE}='{project_id}'")

    top = _git("rev-parse", "--show-toplevel")
    if top.returncode != 0:
        print(
            f"FAIL: {ROOT} ไม่ใช่ git repo — ตรวจ boundary ไม่ได้ (fail-closed)",
            file=sys.stderr,
        )
        return 2

    for kind, paths in (
        ("tracked", _tracked_paths()),
        ("working-tree", _changed_paths()),
    ):
        for path in paths:
            slug = _matches_external(path, slugs)
            if slug is None or _is_allowed(path, allow_paths):
                continue
            violations.append(f"{kind}: {path} (external project: {slug})")

    result = {
        "status": "FAIL" if violations else "PASS",
        "repo": str(ROOT),
        "project": project_id,
        "external_projects": slugs,
        "allow_paths": allow_paths,
        "violations": violations,
        "notes": notes,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif violations or not args.quiet:
        print(f"Project isolation check — repo {ROOT} · project '{project_id}'")
        for note in notes:
            print(f"  {note}")
        for violation in violations:
            print(f"  FAIL: {violation}")
        if not violations:
            print("  PASS: ไม่พบ path ของ project อื่น")

    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
