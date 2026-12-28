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

from .i18n import normalize_locale, strings_for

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
    "design": "engineering",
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
    "design": "ออกแบบ UX/UI แบบ design-only: brief, flow, design tokens, screen spec, WCAG 2.2 AA review, critique และ handoff ให้ CTO — ไม่เขียนโค้ด ไม่ deploy ไม่อนุมัติ",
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
    "design": "ทีมออกแบบ UX/UI และผู้พัฒนาที่ต้องการสเปกดีไซน์ที่ตรวจสอบได้",
}

_SUMMARIES_EN: dict[str, str] = {
    "solocorp": "Core MCP — the org hub: request routing, department directory and CEO-level commands",
    "central-bus": "Shared storage and handoff space between departments, with queues and routing rules",
    "content-creator": "Creates content drafts and media from a brief, behind a quality gate before publishing",
    "departments": "Read-only directory of departments and teams — find who owns what",
    "cto": "Architecture, engineering and QA: health checks, pipeline definitions, sandbox code generation and test evidence",
    "product": "Product and roadmap: PRDs, features and product decisions",
    "legal": "Legal matters, contracts and first-pass document review",
    "coo": "Daily operations, handoff policy and service status oversight",
    "cfo": "Reads budgets, expenses, subscriptions and LLM costs to answer money and runway questions",
    "sales": "Pipeline summaries, forecasts, stale deals and customer signals",
    "cmo": "Marketing direction, brand and content briefs for the creative team",
    "web3": "Offline on-chain address/protocol review — never holds keys, signs or moves funds",
    "caio": "AI model policy, quotas and usage-cost oversight across the org",
    "design": "Design-only UX/UI: briefs, user flows, design-system tokens, screen specs, WCAG 2.2 AA review, critique and handoff pack to CTO — never writes code, deploys or approves",
}

_SUMMARIES_ZH: dict[str, str] = {
    "solocorp": "核心 MCP — 组织中枢：请求路由、部门目录与 CEO 级命令",
    "central-bus": "部门间共享存储与交接空间，含队列与路由规则",
    "content-creator": "从 brief 生成内容草稿与媒体，发布前有质量门槛",
    "departments": "只读的部门与团队目录 — 快速查找谁负责什么",
    "cto": "架构、工程与 QA：健康检查、流水线定义、沙箱代码生成与测试证据",
    "product": "产品与路线图：PRD、功能与产品决策",
    "legal": "法律事项、合同与初步文档审查",
    "coo": "日常运营、交接规则与服务状态总览",
    "cfo": "读取预算、支出、订阅与 LLM 成本，回答财务与 runway 问题",
    "sales": "销售流水线摘要、预测、停滞交易与客户信号",
    "cmo": "市场方向、品牌与给创意团队的内容 brief",
    "web3": "离线链上地址/协议审查 — 不持密钥、不签名、不转账",
    "caio": "全组织的 AI 模型策略、配额与用量成本",
    "design": "仅设计的 UX/UI：设计简报、用户流程、设计系统 token、页面规格、WCAG 2.2 AA 审查、设计评审与交接给 CTO — 不写代码、不部署、不审批",
}

_SUITABLE_EN: dict[str, str] = {
    "solocorp": "Anyone who works through the CEO and cross-department briefs",
    "central-bus": "Work that must pass results between departments",
    "content-creator": "Creators and marketing teams producing content regularly",
    "departments": "New users learning the AXIS team structure",
    "cto": "Developers and technical teams designing, building and verifying software",
    "product": "Founders and product managers",
    "legal": "Contract work that needs screening before a lawyer",
    "coo": "Cross-department operators tracking daily work",
    "cfo": "Founders and budget owners who need fast, accurate money answers",
    "sales": "Sales teams and founders tracking pipeline and customers",
    "cmo": "Marketing teams needing brand direction and ready-to-produce briefs",
    "web3": "Digital-asset custodians reviewing risk before acting",
    "caio": "AI operators controlling model quotas and costs",
    "design": "UX/UI designers and developers who need verifiable design specs",
}

_SUITABLE_ZH: dict[str, str] = {
    "solocorp": "需要通过 CEO 和跨部门 brief 工作的人",
    "central-bus": "需要在部门之间传递成果的工作",
    "content-creator": "需要持续生产内容的创作者与营销团队",
    "departments": "还不熟悉 AXIS 团队结构的新用户",
    "cto": "需要设计、构建和检验软件的开发者与技术团队",
    "product": "创始人和产品经理",
    "legal": "需要先筛选再交律师的合同文档工作",
    "coo": "跨部门运营与日常工作跟进者",
    "cfo": "需要快速准确财务答案的创始人与预算负责人",
    "sales": "跟踪流水线与客户的销售团队和创始人",
    "cmo": "需要品牌方向和可直接制作 brief 的营销团队",
    "web3": "行动前审查风险的数字资产管理者",
    "caio": "管理模型配额与成本的 AI 运营者",
    "design": "需要可核查设计规范的 UX/UI 设计师与开发者",
}

_SUMMARIES_BY_LOCALE: dict[str, dict[str, str]] = {
    "th": _SUMMARIES,
    "en": _SUMMARIES_EN,
    "zh-CN": _SUMMARIES_ZH,
}
_SUITABLE_BY_LOCALE: dict[str, dict[str, str]] = {
    "th": _SUITABLE_FOR,
    "en": _SUITABLE_EN,
    "zh-CN": _SUITABLE_ZH,
}

#: Hero order for the MVP storefront ("แนะนำจาก Axis") — editorial, not a
#: popularity ranking (no real install/rating data exists yet).
FEATURED_ORDER: tuple[str, ...] = ("cto", "content-creator", "cfo", "sales", "cmo")


def build_catalog_entries(
    modules: list[dict[str, Any]],
    tools_by_id: dict[str, list[dict[str, str]]] | None = None,
    locale: str = "th",
) -> list[dict[str, Any]]:
    """Map the live module view onto storefront entries (pure, testable)."""

    locale = normalize_locale(locale)
    strings = strings_for(locale)
    summaries = _SUMMARIES_BY_LOCALE.get(locale, _SUMMARIES)
    suitable_by_id = _SUITABLE_BY_LOCALE.get(locale, _SUITABLE_FOR)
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
                "summary": summaries.get(module_id)
                or _SUMMARIES.get(module_id)
                or str(module.get("description") or module.get("name") or module_id),
                "suitable_for": suitable_by_id.get(module_id)
                or _SUITABLE_FOR.get(module_id, ""),
                "job_key": job_key,
                "job_label": strings.get(f"job_{job_key}")
                or _JOB_LABELS.get(job_key, job_key),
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
                "price_label": strings["installed_here"],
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


def entries_from_runtime(runtime: Any, locale: str = "th") -> list[dict[str, Any]]:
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
    return build_catalog_entries(modules, tools_by_id, locale=locale)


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


def job_options(
    entries: list[dict[str, Any]], locale: str = "th"
) -> list[dict[str, Any]]:
    """Filter options with real counts from the current entry set."""

    strings = strings_for(locale)
    counts: dict[str, int] = {}
    for entry in entries:
        key = str(entry.get("job_key") or "")
        counts[key] = counts.get(key, 0) + 1
    return [
        {
            "key": key,
            "label": strings.get(f"job_{key}") or label,
            "count": counts.get(key, 0),
        }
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
