"""Engineering module — artifact registration plus a sandboxed code generator.

The CTO MCP has no compiler and never executes generated code. What it can do
is run one LLM call through the repository gateway (``workers.llm_provider``,
imported lazily so this MCP stays standalone), validate the answer as a strict
file plan, and write it into ``central_bus/cto/builds/<project>/<build>/``.
Every written file is hashed and indexed in ``build_artifacts``.

Honest limits, by design:

* The generated code is **never executed** (``executes_generated_code: false``).
  Review and tests stay separate, explicit steps.
* A failed or unparseable generation writes **no files** and returns an
  ``error`` status with the reason — never a fake success.
* ``engineering_code_review`` still only records a review *request*; the
  reviewer is a separate agent.

``build_artifacts`` is written by the build path and by
:meth:`register_artifact`, which indexes a real file produced elsewhere.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from axis_mcp.cto.modules.base import BaseModule
from axis_mcp.cto.shared.db import db_manager

ROOT = Path(__file__).resolve().parent.parent.parent.parent

PROJECT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
ALLOWED_SUFFIXES = frozenset(
    {
        ".py",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".css",
        ".html",
        ".json",
        ".md",
        ".sql",
        ".toml",
        ".yml",
        ".yaml",
    }
)
MAX_FILES = 8
MAX_FILE_CHARS = 60_000
MAX_TOTAL_CHARS = 200_000
SPEC_MIN_CHARS = 10
SPEC_MAX_CHARS = 8_000

_BUILD_SYSTEM = (
    "คุณคือ Senior Engineer ของ SoloCorp ออกแบบโค้ดที่อ่านง่าย ปลอดภัย "
    "และรันได้จริง ตอบเป็น JSON array เท่านั้น ห้ามมีคำอธิบายนอก array: "
    '[{"path": "relative/path.ext", "content": "file body"}]. '
    f"สูงสุด {MAX_FILES} ไฟล์, path ต้องเป็น relative (ห้าม .. หรือ absolute), "
    "นามสกุลที่อนุญาต: " + ", ".join(sorted(ALLOWED_SUFFIXES))
)


class BuildError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


#: ``workers.llm_provider.think`` returns this text (instead of raising) when
#: every model is quota-locked. It is not a generation, so it must be reported
#: as an unavailable LLM, not as an unparseable answer.
_LLM_NOT_READY_MARKERS = ("⚠️ LLM", "LLM ไม่พร้อม", "LLM หมดโอกาส")


def _llm_not_ready(answer: str) -> str | None:
    text = str(answer or "").strip()
    if not text:
        return "LLM ตอบว่าง"
    if any(marker in text[:80] for marker in _LLM_NOT_READY_MARKERS):
        return text[:300]
    return None


async def _think(prompt: str, system_prompt: str) -> str:
    """One LLM call through the repo gateway (lazy import keeps MCP standalone)."""

    from workers.llm_provider import think

    return await think(
        prompt,
        system_prompt=system_prompt,
        max_tokens=3000,
        agent="cto-engineering",
    )


def _parse_file_plan(text: str) -> list[dict[str, str]]:
    """Extract and validate one file plan from a model answer.

    Validation happens before any write: a bad plan produces zero files.
    """

    raw = str(text or "")
    start, end = raw.find("["), raw.rfind("]")
    if start == -1 or end <= start:
        raise BuildError(
            "invalid_generation",
            f"คำตอบจากโมเดลไม่มี JSON array: {raw.strip()[:120]!r}",
        )
    try:
        data = json.loads(raw[start : end + 1])
    except json.JSONDecodeError as exc:
        raise BuildError("invalid_generation", f"JSON เสียรูป: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise BuildError("invalid_generation", "plan ต้องเป็น array ที่มีอย่างน้อย 1 ไฟล์")
    if len(data) > MAX_FILES:
        raise BuildError("invalid_generation", f"plan มีเกิน {MAX_FILES} ไฟล์")

    files: list[dict[str, str]] = []
    seen: set[str] = set()
    total = 0
    for item in data:
        if not isinstance(item, dict):
            raise BuildError("invalid_generation", "ทุกไฟล์ต้องเป็น object {path, content}")
        path = item.get("path")
        content = item.get("content")
        if not isinstance(path, str) or not path.strip():
            raise BuildError("invalid_path", "path ต้องเป็น string ที่ไม่ว่าง")
        if not isinstance(content, str) or not content:
            raise BuildError(
                "invalid_generation", f"content ของ {path} ว่างหรือไม่ใช่ string"
            )
        rel = PurePosixPath(path.strip().replace("\\", "/"))
        if (
            rel.is_absolute()
            or not rel.parts
            or any(part in ("..", "") for part in rel.parts)
        ):
            raise BuildError(
                "invalid_path", f"path ต้องเป็น relative และห้าม .. : {path!r}"
            )
        if rel.suffix.lower() not in ALLOWED_SUFFIXES:
            raise BuildError(
                "invalid_path", f"นามสกุลไม่ได้รับอนุญาต: {rel.suffix or '(none)'}"
            )
        key = str(rel)
        if key in seen:
            raise BuildError("invalid_path", f"path ซ้ำ: {key}")
        seen.add(key)
        if len(content) > MAX_FILE_CHARS:
            raise BuildError("too_large", f"{key} ใหญ่เกิน {MAX_FILE_CHARS} ตัวอักษร")
        total += len(content)
        if total > MAX_TOTAL_CHARS:
            raise BuildError("too_large", f"รวมเกิน {MAX_TOTAL_CHARS} ตัวอักษร")
        files.append({"path": key, "content": content})
    return files


class EngineeringModule(BaseModule):
    def __init__(self) -> None:
        super().__init__("engineering")

    async def _generate_build(
        self,
        kind: str,
        spec: str,
        project_id: str,
        trace_id: str | None = None,
    ) -> dict[str, Any]:
        """Generate, validate and persist a file plan; never executes it."""

        clean_spec = str(spec or "").strip()
        base_result: dict[str, Any] = {
            "module": "engineering",
            "submodule": kind,
            "project_id": project_id,
            "trace_id": trace_id,
            "implemented": False,
            "artifacts": [],
        }
        if not SPEC_MIN_CHARS <= len(clean_spec) <= SPEC_MAX_CHARS:
            return {
                **base_result,
                "status": "error",
                "error": "invalid_spec",
                "message": f"spec ต้องมี {SPEC_MIN_CHARS}–{SPEC_MAX_CHARS} ตัวอักษร",
            }
        if not PROJECT_ID_RE.fullmatch(str(project_id or "")):
            return {
                **base_result,
                "status": "error",
                "error": "invalid_project_id",
                "message": "project_id ใช้ a-z, 0-9, dash (ไม่เกิน 64)",
            }

        prompt = (
            f"งาน: {kind}\nรายละเอียด:\n{clean_spec}\n\n"
            "สร้างไฟล์ที่จำเป็นให้ครบทานต่อการทบทวน (ไม่ต้องรันเทสต์) "
            "ตอบเป็น JSON array เท่านั้น"
        )
        try:
            answer = await _think(prompt, _BUILD_SYSTEM)
        except Exception as exc:  # noqa: BLE001 - report, never fake a build
            return {
                **base_result,
                "status": "error",
                "error": "llm_unavailable",
                "message": f"{type(exc).__name__}: {exc}"[:300],
            }
        not_ready = _llm_not_ready(answer)
        if not_ready is not None:
            return {
                **base_result,
                "status": "error",
                "error": "llm_unavailable",
                "message": not_ready,
            }
        try:
            plan = _parse_file_plan(answer)
        except BuildError as exc:
            return {
                **base_result,
                "status": "error",
                "error": exc.code,
                "message": str(exc)[:300],
            }

        build_id = f"build-{uuid.uuid4().hex[:12]}"
        root = ROOT.resolve()
        base = (
            root / "central_bus" / "cto" / "builds" / project_id / build_id
        ).resolve()
        written: list[dict[str, Any]] = []
        for item in plan:
            target = (base / item["path"]).resolve()
            if not target.is_relative_to(base):
                return {
                    **base_result,
                    "status": "error",
                    "error": "invalid_path",
                    "message": f"path ออกนอก build dir: {item['path']!r}",
                }
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(item["content"], encoding="utf-8")
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            relative = target.relative_to(root).as_posix()
            artifact_id = f"ba-{uuid.uuid4().hex[:16]}"
            await db_manager.execute(
                "INSERT INTO build_artifacts "
                "(id, project_id, module, artifact_path, sha256, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    artifact_id,
                    project_id,
                    "engineering",
                    relative,
                    digest,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            written.append(
                {
                    "artifact_id": artifact_id,
                    "path": relative,
                    "sha256": digest,
                    "bytes": target.stat().st_size,
                }
            )

        return {
            **base_result,
            "status": "built",
            "implemented": True,
            "executes_generated_code": False,
            "build_id": build_id,
            "build_dir": base.relative_to(root).as_posix(),
            "artifacts": [entry["path"] for entry in written],
            "files": written,
            "note": "โค้ดที่สร้างยังไม่ถูก execute — ต้อง review และรันเทสต์แยก",
        }

    async def build_backend(
        self, spec: str, project_id: str, trace_id: str | None = None
    ) -> dict[str, Any]:
        """Generate backend files into the build sandbox (no execution)."""

        return await self._generate_build("backend", spec, project_id, trace_id)

    async def build_frontend(
        self, spec: str, project_id: str, trace_id: str | None = None
    ) -> dict[str, Any]:
        """Generate frontend files into the build sandbox (no execution)."""

        return await self._generate_build("frontend", spec, project_id, trace_id)

    async def code_review(
        self, build_artifact_ref: str, pr_description: str
    ) -> dict[str, Any]:
        """Record a review request; the review itself needs a reviewer."""

        return {
            "status": "not_implemented",
            "module": "engineering",
            "action": "code_review",
            "artifact_ref": build_artifact_ref,
            "implemented": False,
            "reason": (
                "No reviewer runs inside the CTO MCP. Use the code-review agent, "
                "then record the verdict with qa_record_evidence."
            ),
        }

    async def register_artifact(
        self, project_id: str, artifact_path: str, trace_id: str | None = None
    ) -> dict[str, Any]:
        """Index a real file as a build artifact (exists + hashed)."""

        path = (ROOT / artifact_path).resolve()
        if not path.is_relative_to(ROOT.resolve()):
            return {
                "status": "error",
                "error": "path_out_of_bounds",
                "message": "artifact_path must stay inside the repository",
            }
        if not path.is_file():
            return {
                "status": "error",
                "error": "artifact_missing",
                "message": f"no file at {artifact_path}",
            }

        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        artifact_id = f"ba-{uuid.uuid4().hex[:16]}"
        created_at = datetime.now(timezone.utc).isoformat()
        await db_manager.execute(
            "INSERT INTO build_artifacts "
            "(id, project_id, module, artifact_path, sha256, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                artifact_id,
                project_id,
                "engineering",
                path.relative_to(ROOT.resolve()).as_posix(),
                digest,
                created_at,
            ),
        )
        return {
            "status": "ok",
            "module": "engineering",
            "artifact_id": artifact_id,
            "project_id": project_id,
            "artifact_path": path.relative_to(ROOT.resolve()).as_posix(),
            "sha256": digest,
            "created_at": created_at,
            "trace_id": trace_id,
        }

    async def health_check(self) -> dict[str, Any]:
        return {
            "module": "engineering",
            "status": "healthy",
            "capability": "artifact_registration_and_codegen_sandbox",
            "implements_builds": True,
            "executes_generated_code": False,
        }
