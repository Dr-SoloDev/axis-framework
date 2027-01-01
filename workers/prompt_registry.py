"""Prompt registry + A/B assignment — versioning foundation (Task #6).

แนวคิด:
- ทุก prompt version มี sha256 ใน `prompts/registry.json` — ไฟล์ถูกแก้ลับ ๆ
  จะ verify ไม่ผ่าน (fail-closed) แทนที่จะรัน prompt ที่ไม่รู้ที่มา
- `active` ชี้ version ปัจจุบัน การ activate ต้องผ่าน `activate()` ซึ่งคำนวณ
  sha ใหม่และเขียนกลับ registry (atomic-ish: write ทั้งไฟล์ครั้งเดียว)
- A/B assignment แบบ deterministic: bucket = sha256(exp:session) % 100
  session เดิมได้ variant เดิมเสมอ (วัดผลแฟร์ ไม่ใชสุ่มทุกครั้ง)
- การวัดผล: ผู้เรียกส่ง `prompt_version=` ให้ `llm_provider.think()`
  → ledger บันทึก → `llm_metrics` แยก by_prompt_version ให้เทียบ A/B

หมายเหตุขอบเขต: registry คือ source of truth ฝั่ง workers/Python
ฝั่ง OpenCode agents ใช้ `{file:...}` ใน `opencode.jsonc` —
การ activate ต้องเปลี่ยนทั้งสองที่ (prompt-admin.py เตือนไว้ให้)
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REGISTRY = REPO_ROOT / "prompts" / "registry.json"


class RegistryError(Exception):
    """registry พัง/ไฟล์หาย/hash ไม่ตรง — fail-closed ห้ามเดาต่อ"""


def load_registry(path: str | Path = DEFAULT_REGISTRY) -> dict:
    p = Path(path)
    if not p.exists():
        raise RegistryError(f"registry not found: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise RegistryError(f"registry invalid JSON: {e}") from e
    if "prompts" not in data:
        raise RegistryError("registry missing 'prompts' key")
    return data


def _save_registry(data: dict, path: str | Path = DEFAULT_REGISTRY) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _resolve(repo_root: Path, rel_path: str) -> Path:
    p = Path(rel_path)
    return p if p.is_absolute() else repo_root / p


def get_prompt_entry(
    prompt_id: str, registry: Optional[dict] = None, path: str | Path = DEFAULT_REGISTRY
) -> dict:
    registry = registry if registry is not None else load_registry(path)
    prompts = registry.get("prompts", {})
    if prompt_id not in prompts:
        raise RegistryError(f"unknown prompt_id: {prompt_id}")
    return prompts[prompt_id]


def resolve_prompt(
    prompt_id: str,
    version: Optional[str] = None,
    *,
    registry: Optional[dict] = None,
    registry_path: str | Path = DEFAULT_REGISTRY,
    repo_root: Path = REPO_ROOT,
    verify: bool = True,
) -> dict:
    """คืน {version, path, text, sha256} ของ prompt — verify sha ก่อนใช้เสมอ

    version=None → active version. hash ไม่ตรง = RegistryError (fail-closed)
    """
    entry = get_prompt_entry(prompt_id, registry, registry_path)
    ver = version or entry.get("active")
    versions = entry.get("versions", {})
    if ver not in versions:
        raise RegistryError(f"prompt {prompt_id} has no version {ver}")
    meta = versions[ver]
    file_path = _resolve(repo_root, meta["path"])
    if not file_path.exists():
        raise RegistryError(f"prompt file missing: {file_path}")
    actual_sha = _sha256_file(file_path)
    if verify and actual_sha != meta.get("sha256"):
        raise RegistryError(
            f"sha256 mismatch for {prompt_id}@{ver}: registry={meta.get('sha256')} actual={actual_sha}"
        )
    return {
        "prompt_id": prompt_id,
        "version": ver,
        "path": str(file_path),
        "sha256": actual_sha,
        "text": file_path.read_text(encoding="utf-8"),
    }


def verify_all(
    registry: Optional[dict] = None,
    registry_path: str | Path = DEFAULT_REGISTRY,
    repo_root: Path = REPO_ROOT,
) -> list[dict]:
    """ตรวจทุก version ทุก prompt — คืน list ของปัญหา (ว่าง = สะอาด)"""
    registry = registry if registry is not None else load_registry(registry_path)
    problems: list[dict] = []
    for prompt_id, entry in registry.get("prompts", {}).items():
        for ver, meta in entry.get("versions", {}).items():
            file_path = _resolve(repo_root, meta["path"])
            if not file_path.exists():
                problems.append(
                    {
                        "prompt_id": prompt_id,
                        "version": ver,
                        "problem": f"missing file: {meta['path']}",
                    }
                )
                continue
            actual = _sha256_file(file_path)
            if actual != meta.get("sha256"):
                problems.append(
                    {
                        "prompt_id": prompt_id,
                        "version": ver,
                        "problem": "sha256 mismatch",
                        "registry": meta.get("sha256"),
                        "actual": actual,
                    }
                )
        active = entry.get("active")
        if active and active not in entry.get("versions", {}):
            problems.append(
                {
                    "prompt_id": prompt_id,
                    "version": active,
                    "problem": "active version not registered",
                }
            )
    return problems


def register_version(
    prompt_id: str,
    version: str,
    rel_path: str,
    *,
    status: str = "candidate",
    note: str = "",
    registry_path: str | Path = DEFAULT_REGISTRY,
    repo_root: Path = REPO_ROOT,
) -> dict:
    """ลงทะเบียน version ใหม่ — คำนวณ sha จากไฟล์จริง ห้ามกรอกมือ"""
    file_path = _resolve(repo_root, rel_path)
    if not file_path.exists():
        raise RegistryError(f"prompt file missing: {file_path}")
    registry = load_registry(registry_path)
    prompts = registry.setdefault("prompts", {})
    entry = prompts.setdefault(prompt_id, {"active": None, "versions": {}})
    versions = entry.setdefault("versions", {})
    if version in versions:
        raise RegistryError(
            f"{prompt_id}@{version} already registered — ห้าม overwrite, สร้าง version ใหม่"
        )
    meta = {
        "path": rel_path,
        "sha256": _sha256_file(file_path),
        "status": status,
        "created_at": datetime.now(timezone.utc).date().isoformat(),
        "note": note,
    }
    versions[version] = meta
    _save_registry(registry, registry_path)
    log.info(f"registered {prompt_id}@{version} status={status}")
    return meta


def activate(
    prompt_id: str,
    version: str,
    *,
    registry_path: str | Path = DEFAULT_REGISTRY,
    repo_root: Path = REPO_ROOT,
) -> dict:
    """สลับ active version — verify sha ของ version ปลายทางก่อนเสมอ

    หมายเหตุ: ต้องเปลี่ยน `{file:}` ใน opencode.jsonc ให้ตรงกันด้วย
    (ฝั่ง OpenCode agents ไม่ได้อ่าน registry นี้โดยตรง)
    """
    resolved = resolve_prompt(
        prompt_id,
        version,
        registry_path=registry_path,
        repo_root=repo_root,
        verify=True,
    )
    registry = load_registry(registry_path)
    registry["prompts"][prompt_id]["active"] = version
    _save_registry(registry, registry_path)
    log.info(f"activated {prompt_id}@{version}")
    return resolved


# ── A/B assignment (deterministic) ───────────────────────────


def assign_variant(
    experiment_id: str,
    session_id: str,
    variants: list[dict[str, Any]],
) -> str:
    """เลือก variant แบบ deterministic จากน้ำหนัก (weights รวมต้อง = 100)

    bucket = int(sha256(f"{experiment_id}:{session_id}")[:8], 16) % 100
    session เดิม + experiment เดิม → variant เดิมเสมอ (วัดผลแบบคงที่)
    """
    if not variants:
        raise RegistryError("variants must not be empty")
    total = sum(int(v.get("weight", 0)) for v in variants)
    if total != 100:
        raise RegistryError(f"variant weights must sum to 100, got {total}")
    digest = hashlib.sha256(f"{experiment_id}:{session_id}".encode()).hexdigest()
    bucket = int(digest[:8], 16) % 100
    cumulative = 0
    for v in variants:
        cumulative += int(v.get("weight", 0))
        if bucket < cumulative:
            return str(v["version"])
    return str(variants[-1]["version"])  # unreachable เมื่อ weights รวม 100


def bucket_distribution(
    experiment_id: str, variants: list[dict[str, Any]], n: int = 1000
) -> dict[str, int]:
    """ช่วยตรวจสัดส่วนจริงของ assignment (ใช้ใน CLI/เทสต์)"""
    counts: dict[str, int] = {}
    for i in range(n):
        ver = assign_variant(experiment_id, f"distribution-probe-{i}", variants)
        counts[ver] = counts.get(ver, 0) + 1
    return counts
