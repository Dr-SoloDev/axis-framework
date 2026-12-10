"""MCP Catalog (Marketplace MVP) — storefront entries over the module registry.

Phase 1 of the marketplace brief (``docs/plans/MCP-MARKETPLACE-BRIEF-v1.0.md``):
the storefront shows only MCPs already registered on this machine. Entries are
derived from the live registry view, never a hard-coded second list, so the
catalog cannot drift from what the app can actually run.

Honesty rules baked into the data:

* Ratings/install counts are ``None`` until a real source exists — the
  template renders "no reviews yet" instead of invented stars.
* Tools are listed only when the module is connected and ``tools/list``
  succeeded; otherwise the entry says tools are not known yet.
* Every entry is an AXIS-published MCP in this phase (``publisher_type``
  exists so community entries can join later without reshaping the card).
"""

from __future__ import annotations

import re
from typing import Any

_MODULE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

#: Job categories in display order (filter chips). ``platform`` is the
#: catch-all for the org infrastructure itself.
JOB_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("content", "คอนเทนต์และการตลาด"),
    ("finance", "การเงินและบัญชี"),
    ("sales", "การขายและลูกค้า"),
    ("engineering", "พัฒนาและ QA"),
    ("legal", "กฎหมายและสัญญา"),
    ("web3", "Web3 และบล็อกเชน"),
    ("platform", "แพลตฟอร์มและการทำงาน"),
)
_JOB_LABELS = dict(JOB_CATEGORIES)
_JOB_ORDER = {key: index for index, (key, _label) in enumerate(JOB_CATEGORIES)}

#: module_id -> job category. Unmapped modules fall back to ``platform``.
MODULE_JOBS: dict[str, str] = {
    "content-creator": "content",
    "cmo": "content",
    "cfo": "finance",
    "sales": "sales",
    "cto": "engineering",
    "product": "engineering",
    "legal": "legal",
    "web3": "web3",
    "solocorp": "platform",
    "central-bus": "platform",
    "departments": "platform",
    "coo": "platform",
    "caio": "platform",
}

#: Editorial one-liners (Axis-authored copy, factual about each department).
_SUMMARIES: dict[str, str] = {
    "solocorp": "Core MCP — ศูนย์กลางองค์กร: โรดติ้งคำขอ ข้อมูลแผนก และคำสั่งระดับ CEO",
    "central-bus": "พื้นที่เก็บและแลกเปลี่ยนผลงานระหว่างแผนก พร้อมคิวงานและกฎการส่งต่อ",
    "content-creator": "สร้างดราฟต์คอนเทนต์และสื่อจากบรีฟ พร้อมประตูตรวจคุณภาพก่อนเผยแพร่",
    "departments": "สารบัญแผนกและทีมงานขององค์กร — ค้นหาได้ทันทีว่าใครดูแลงานอะไร",
    "cto": "สถาปัตยกรรม วิศวกรรม และ QA: ตรวจสุขภาพระบบ วางไปป์ไลน์ สร้างไฟล์โค้ดลง sandbox และบันทึกหลักฐานทดสอบ",
    "product": "ผลิตภัณฑ์และโรดแมป: PRD ฟีเจอร์ และการตัดสินใจเรื่องผลิตภัณฑ์",
    "legal": "เรื่องกฎหมาย สัญญา และการคัดกรองเอกสารเบื้องต้น",
    "coo": "ดูแลปฏิบัติการประจำวัน กติกาการส่งต่องาน และภาพรวมสถานะบริการ",
    "cfo": "อ่านงบประมาณ รายจ่าย ค่าสมัครสมาชิก และต้นทุน LLM เพื่อตอบเรื่องเงินและ runway",
    "sales": "สรุปไปป์ไลน์ขาย การพยากรณ์ ดีลที่ค้าง และสัญญาณลูกค้า",
    "cmo": "ทิศทางการตลาด แบรนด์ และบรีฟคอนเทนต์ให้ทีมสร้างสรรค์",
    "web3": "รีวิวที่อยู่และโปรโตคอล on-chain แบบออฟไลน์ — ไม่ถือคีย์ ไม่เซ็น ไม่โอนเงิน",
    "caio": "นโยบายโมเดล AI โควตา และต้นทุนการใช้งาน AI ข้ามทั้งองค์กร",
}

_SUITABLE_FOR: dict[str, str] = {
    "solocorp": "ผู้ใช้ที่ต้องคุยกับ CEO และสั่งงานข้ามแผนก",
    "central-bus": "งานที่ต้องส่งต่อผลงานหลายแผนก",
    "content-creator": "ครีเอเตอร์และทีมการตลาดที่ต้องผลิตคอนเทนต์ประจำ",
    "departments": "ผู้ใช้ใหม่ที่ยังไม่รู้จักโครงสร้างทีม AXIS",
    "cto": "นักพัฒนาและทีมเทคนิคที่ต้องออกแบบ สร้าง และตรวจคุณภาพซอฟต์แวร์",
    "product": "ผู้ก่อตั้งและผู้จัดการผลิตภัณฑ์",
    "legal": "งานเอกสารและสัญญาที่ต้องคัดกรองก่อนส่งทนาย",
    "coo": "ผู้ควบคุมงานข้ามแผนกและติดตามสถานะงานประจำวัน",
    "cfo": "ผู้ก่อตั้งและคนทำงบที่ต้องการภาพเงินแบบเร็วและแม่น",
    "sales": "ทีมขายและผู้ก่อตั้งที่ติดตามไปป์ไลน์และลูกค้า",
    "cmo": "ทีมการตลาดที่ต้องการทิศทางแบรนด์และบรีฟที่พร้อมผลิต",
    "web3": "ผู้ดูแลสินทรัพย์ดิจิทัลที่ต้องการรีวิวความเสี่ยงก่อนตัดสินใจ",
    "caio": "ผู้ดูแลการใช้งาน AI ที่ต้องคุมโควตาและต้นทุนโมเดล",
}

#: Hero order for the MVP storefront ("แนะนำจาก Axis") — editorial, not a
#: popularity ranking (no real install/rating data exists yet).
FEATURED_ORDER: tuple[str, ...] = ("cto", "content-creator", "cfo", "sales", "cmo")


def build_catalog_entries(
    modules: list[dict[str, Any]],
    tools_by_id: dict[str, list[dict[str, str]]] | None = None,
) -> list[dict[str, Any]]:
    """Map the live module view onto storefront entries (pure, testable)."""

    tools_by_id = tools_by_id or {}
    entries: list[dict[str, Any]] = []
    for module in modules or []:
        if not isinstance(module, dict):
            continue
        module_id = str(module.get("id") or "")
        if not _MODULE_ID_RE.fullmatch(module_id):
            continue
        job_key = MODULE_JOBS.get(module_id, "platform")
        tools = list(tools_by_id.get(module_id) or [])
        entries.append(
            {
                "id": module_id,
                "name": str(module.get("name") or module_id),
                "description": str(
                    module.get("description") or module.get("name") or module_id
                ),
                "summary": _SUMMARIES.get(module_id)
                or str(module.get("description") or module.get("name") or module_id),
                "suitable_for": _SUITABLE_FOR.get(module_id, ""),
                "job_key": job_key,
                "job_label": _JOB_LABELS.get(job_key, job_key),
                "version": module.get("version"),
                "enabled": bool(module.get("enabled")),
                "core": bool(module.get("core")),
                "observation": module.get("observation"),
                "status_text": str(module.get("status_text") or "disabled"),
                "transport": module.get("transport"),
                "capabilities": list(module.get("capabilities") or []),
                "dependencies": list(module.get("dependencies") or []),
                "permissions": list(module.get("permissions") or []),
                "entry_repo": module.get("entry_repo"),
                "publisher_name": "AXIS",
                "publisher_type": "axis",
                "publisher_label": "AXIS Official",
                "price_label": "ติดตั้งในเครื่องนี้แล้ว",
                "tools": tools,
                "tools_known": module_id in tools_by_id,
                "tool_count": len(tools) if module_id in tools_by_id else None,
                # Real stats do not exist yet — None renders honestly.
                "rating": None,
                "rating_count": None,
                "installs": None,
                "detail_url": f"/catalog/{module_id}",
            }
        )
    entries.sort(
        key=lambda entry: (
            _JOB_ORDER.get(str(entry["job_key"]), len(JOB_CATEGORIES)),
            str(entry["name"]).lower(),
            str(entry["id"]),
        )
    )
    return entries


def entries_from_runtime(runtime: Any) -> list[dict[str, Any]]:
    """Storefront entries from a live runtime (fail-open on tools discovery)."""

    modules = runtime.modules()
    try:
        catalog = runtime.tools_catalog()
    except Exception:  # noqa: BLE001 - the storefront still renders modules
        catalog = []
    tools_by_id = {
        str(module.get("id")): list(module.get("tools") or [])
        for module in catalog
        if isinstance(module, dict) and module.get("id")
    }
    return build_catalog_entries(modules, tools_by_id)


def filter_entries(
    entries: list[dict[str, Any]], query: str = "", job: str = "all"
) -> list[dict[str, Any]]:
    """Filter by job category and free text (name/summary/tools)."""

    job_key = str(job or "all").strip()
    needle = str(query or "").strip().lower()
    out: list[dict[str, Any]] = []
    for entry in entries:
        if job_key != "all" and entry.get("job_key") != job_key:
            continue
        if needle:
            haystack = " ".join(
                [
                    str(entry.get("id") or ""),
                    str(entry.get("name") or ""),
                    str(entry.get("summary") or ""),
                    str(entry.get("description") or ""),
                    str(entry.get("job_label") or ""),
                    " ".join(
                        str(tool.get("name") or "") for tool in entry.get("tools") or []
                    ),
                ]
            ).lower()
            if needle not in haystack:
                continue
        out.append(entry)
    return out


def job_options(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filter options with real counts from the current entry set."""

    counts: dict[str, int] = {}
    for entry in entries:
        key = str(entry.get("job_key") or "")
        counts[key] = counts.get(key, 0) + 1
    return [
        {"key": key, "label": label, "count": counts.get(key, 0)}
        for key, label in JOB_CATEGORIES
    ]


def recommended_entries(
    entries: list[dict[str, Any]], limit: int = 5
) -> list[dict[str, Any]]:
    """Hero picks for the MVP: curated order, then core, then enabled."""

    by_id = {str(entry.get("id")): entry for entry in entries}
    picked: list[dict[str, Any]] = []
    seen: set[str] = set()

    def take(entry: dict[str, Any]) -> None:
        entry_id = str(entry.get("id"))
        if entry_id not in seen and len(picked) < limit:
            seen.add(entry_id)
            picked.append(entry)

    for module_id in FEATURED_ORDER:
        if module_id in by_id:
            take(by_id[module_id])
    for entry in entries:
        if entry.get("core"):
            take(entry)
    for entry in entries:
        if entry.get("enabled"):
            take(entry)
    return picked


def get_entry(entries: list[dict[str, Any]], module_id: str) -> dict[str, Any] | None:
    if not _MODULE_ID_RE.fullmatch(module_id or ""):
        return None
    for entry in entries:
        if entry.get("id") == module_id:
            return entry
    return None


__all__ = [
    "FEATURED_ORDER",
    "JOB_CATEGORIES",
    "MODULE_JOBS",
    "build_catalog_entries",
    "entries_from_runtime",
    "filter_entries",
    "get_entry",
    "job_options",
    "recommended_entries",
]
