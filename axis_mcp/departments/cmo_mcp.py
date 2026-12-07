"""CMO department MCP — direction and briefs, never production.

The CMO owns positioning, demand and briefs. Media is produced by the Content
department, deals are closed by Sales, budgets are approved by the CFO, and
contracts by Legal. This server therefore only reads the brand/metrics contract
and writes two things: a brief for Content, and an append-only experiment log.

Hard stops (D1 §4): no publishing, no sending, no media production, no budget
approval, no invented numbers, and no dark patterns (no fake urgency, no claims
that cannot be shown).

Tools: department info, brand guide, content brief (requires the four audience
insight fields), campaign plan, channel health, SEO checklist, experiment log.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..bus_store import as_json
from .. import paths
from ..runtime_freshness import freshness

ROOT = Path(__file__).resolve().parent.parent.parent

mcp = MCPServer(
    "cmo",
    instructions=(
        "SoloCorp CMO (มาร์ค) — marketing direction and briefs. Reads "
        "marketing/brand.json and metrics.json; writes a brief for Content and "
        "an append-only experiment log. It never produces media, sends "
        "messages, approves budget or contracts, and never invents numbers."
    ),
)

FORMATS = {"clip", "post", "article", "email", "landing"}
DECISIONS = {"adopt", "iterate", "stop"}
INSIGHT_FIELDS = ("state", "resistance", "proof", "angle")
MAX_NOTE = 800
_SLUG_RE = re.compile(r"^[a-z0-9_-]{1,64}$")


class CmoError(ValueError):
    def __init__(self, code: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = extra


def _now() -> datetime:
    override = os.environ.get("SOLOCORP_MARKETING_NOW")
    if override:
        parsed = _parse_ts(override)
        if parsed is not None:
            return parsed
    return datetime.now(timezone.utc)


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _marketing_dir() -> Path:
    override = os.environ.get("SOLOCORP_MARKETING_DIR")
    if override:
        return Path(override)
    return paths.ensure_workspace_dir("marketing")


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise CmoError("missing_data", paths.missing_data_message(path))
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise CmoError("invalid_data", f"{path.name}: {type(exc).__name__}") from exc
    if not isinstance(document, dict):
        raise CmoError("invalid_data", f"{path.name} must be a JSON object")
    return document


def _string_list(document: dict[str, Any], field: str) -> list[str]:
    values = document.get(field)
    if values is None:
        return []
    if not isinstance(values, list):
        raise CmoError("invalid_data", f"brand.json: {field} must be a list")
    items: list[str] = []
    for index, item in enumerate(values):
        if not isinstance(item, str):
            raise CmoError(
                "invalid_data", f"brand.json: {field}[{index}] must be a string"
            )
        items.append(item)
    return items


def _validated_brand(document: dict[str, Any]) -> dict[str, Any]:
    """Normalize brand.json, refusing shapes that would silently mislead.

    A string where a list belongs is the dangerous case: iterating it produces
    one value per character, which looks like data instead of an error. The
    same rule applies per element: str(dict) is not a value the Owner wrote.
    """

    name = document.get("name")
    if name is None:
        name = ""
    if not isinstance(name, str):
        raise CmoError("invalid_data", "brand.json: name must be a string")

    positioning = document.get("positioning")
    if positioning is None:
        positioning = ""
    if not isinstance(positioning, str):
        raise CmoError("invalid_data", "brand.json: positioning must be a string")

    voice = document.get("voice")
    if voice is None:
        voice = {}
    if not isinstance(voice, dict):
        raise CmoError("invalid_data", "brand.json: voice must be an object")

    return {
        "name": name,
        "positioning": positioning.strip(),
        "value_props": _string_list(document, "value_props"),
        "voice": {
            "attributes": _string_list(voice, "attributes"),
            "avoid": _string_list(voice, "avoid"),
        },
        "links": _string_list(document, "links"),
    }


def _single_line(value: Any, field: str) -> str:
    """Reject text that could forge structure in the markdown brief.

    A newline inside objective/audience/insight can inject a heading or a fake
    "Status: approved" line into the handoff artifact, so it is refused rather
    than silently collapsed: the caller must send one line per field. Python's
    splitlines() covers \\v, \\f, \\x1c-\\x1e, \\x85, U+2028 and U+2029, and the
    category check catches every remaining control/line/paragraph separator.
    """

    text = str(value or "").strip()
    if text and (
        len(text.splitlines()) != 1
        or any(unicodedata.category(ch) in {"Cc", "Zl", "Zp"} for ch in text)
    ):
        raise CmoError("invalid_text", f"{field} must be a single line")
    return text


def _channel_metric(row: dict[str, Any], name: str, key: str, *, integral: bool) -> Any:
    value = row.get(key)
    if value is None:
        value = 0
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CmoError("invalid_data", f"channel {name}: {key} must be a number")
    if not math.isfinite(value):
        raise CmoError("invalid_data", f"channel {name}: {key} must be finite")
    if integral:
        if isinstance(value, float) and not value.is_integer():
            raise CmoError("invalid_data", f"channel {name}: {key} must be an integer")
        return int(value)
    return float(value)


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], int]:
    if not path.is_file():
        return [], 0
    rows: list[dict[str, Any]] = []
    bad = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if isinstance(record, dict):
            rows.append(record)
        else:
            bad += 1
    return rows, bad


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower()).strip("-")[:64]
    if not slug or not _SLUG_RE.fullmatch(slug):
        raise CmoError("invalid_slug", "objective must slug to 1-64 [a-z0-9_-]")
    return slug


def _error(code: str, message: str, **extra: Any) -> str:
    return as_json({"status": "error", "error": code, "message": message, **extra})


@mcp.tool()
def cmo_department_info() -> str:
    """Head, the eight specialists and the department boundary."""

    return as_json(
        {
            "status": "ok",
            "department": "cmo",
            "runtime": freshness(),
            "head": {
                "id": "cmo-mark",
                "name": "มาร์ค (Mark)",
                "role": "Chief Marketing Officer",
                "profile": "profiles/03-cmo/SOUL.md",
            },
            "specialists": [
                {"id": "growth-hacker", "role": "funnel, experiment, CAC/LTV"},
                {
                    "id": "social-media-strategist",
                    "role": "platform strategy, community",
                },
                {"id": "brand-guardian", "role": "positioning, voice, naming"},
                {
                    "id": "seo-specialist",
                    "role": "technical SEO, content, links, cannibalization",
                },
                {
                    "id": "agentic-search-optimizer",
                    "role": "WebMCP readiness (experimental)",
                },
                {
                    "id": "marketing-automation",
                    "role": "lifecycle flows, attribution plumbing",
                },
                {
                    "id": "audience-insight",
                    "role": "audience state, resistance, proof, angle",
                },
                {"id": "marketing-analyst", "role": "attribution, ROI, dashboard"},
            ],
            "scope": "direction, brand, demand and briefs",
            "data_root": "marketing/",
            "control_rule": (
                "ไม่ผลิตสื่อ · ไม่ส่งข้อความ · ไม่อนุมัติงบหรือสัญญา · "
                "ไม่แต่งตัวเลข · ไม่ใช้ dark patterns"
            ),
        }
    )


@mcp.tool()
def cmo_brand_guide() -> str:
    """Brand positioning, voice and links from marketing/brand.json."""

    try:
        brand = _validated_brand(_read_json(_marketing_dir() / "brand.json"))
        configured = bool(brand["positioning"] and brand["value_props"])
        return as_json(
            {
                "status": "ok",
                "name": brand["name"],
                "positioning": brand["positioning"],
                "value_props": brand["value_props"],
                "voice": brand["voice"],
                "links": brand["links"],
                "configured": configured,
                "note": ""
                if configured
                else "Owner has not filled positioning/value_props yet",
                "runtime": freshness(),
            }
        )
    except CmoError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def cmo_content_brief(
    objective: str,
    audience: str,
    format: str,
    state: str,
    resistance: str,
    proof: str,
    angle: str,
    deadline: str = "",
) -> str:
    """Issue a brief for Content — the four audience insight fields are required."""

    try:
        objective = _single_line(objective, "objective")
        audience = _single_line(audience, "audience")
        deadline = _single_line(deadline, "deadline")
        format = (format or "").strip().lower()
        if not objective:
            raise CmoError("missing_objective", "objective is required")
        if not audience:
            raise CmoError("missing_audience", "audience is required")
        if format not in FORMATS:
            raise CmoError(
                "invalid_format", f"format must be one of: {', '.join(sorted(FORMATS))}"
            )

        insight = {
            "state": _single_line(state, "state"),
            "resistance": _single_line(resistance, "resistance"),
            "proof": _single_line(proof, "proof"),
            "angle": _single_line(angle, "angle"),
        }
        missing = [name for name, value in insight.items() if not value]
        if missing:
            raise CmoError(
                "missing_insight",
                f"audience insight is required: {', '.join(missing)}",
                missing=missing,
            )

        # brand.json is a tracked contract file. If it is missing or corrupt the
        # brief must not silently claim a voice the contract cannot confirm.
        brand = _validated_brand(_read_json(_marketing_dir() / "brand.json"))
        voice = brand["voice"]
        voice_attrs = (
            ", ".join(
                _single_line(item, f"brand.json voice.attributes[{index}]")
                for index, item in enumerate(voice["attributes"])
            )
            or "(not set)"
        )
        avoid = (
            ", ".join(
                _single_line(item, f"brand.json voice.avoid[{index}]")
                for index, item in enumerate(voice["avoid"])
            )
            or "(not set)"
        )

        slug = _slug(objective)
        brief_id = f"brief-{slug}-{uuid.uuid4().hex[:8]}"
        directory = (_marketing_dir() / "briefs").resolve()
        if not directory.is_relative_to(_marketing_dir().resolve()):
            raise CmoError(
                "invalid_path", "briefs directory escapes the marketing root"
            )
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{brief_id}.md"

        body = f"""# Content Brief — {objective}

**Status:** ready for Content · **Format:** {format}
**Audience:** {audience}
**Deadline:** {deadline or "(not set)"}
**Brand voice:** {voice_attrs}
**Avoid:** {avoid}

## Audience insight (required)

- **State:** {insight["state"]}
- **Resistance:** {insight["resistance"]}
- **Proof:** {insight["proof"]}
- **Angle:** {insight["angle"]}

## Objective

{objective}

## Deliverable

Content produces the {format}. The CMO does not produce media.

## Guardrails

- No fake urgency, no claims that cannot be shown, no fear-based selling.
- Evidence above is the only proof allowed in the piece.
- Questions go back through the brief owner, not straight to a specialist.
"""
        path.write_text(body, encoding="utf-8")
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
        return as_json(
            {
                "status": "ok",
                "brief_id": brief_id,
                "path": str(path.relative_to(ROOT))
                if path.is_relative_to(ROOT)
                else str(path),
                "sha256": digest,
                "format": format,
                "handoff": "Content Creator (ผ่าน Central Bus หรือ /workspace)",
                "runtime": freshness(),
            }
        )
    except CmoError as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def cmo_campaign_plan(goal: str, audience: str, channels: str = "") -> str:
    """A deterministic campaign skeleton — channel roles, KPIs, budget request."""

    try:
        goal = (goal or "").strip()
        audience = (audience or "").strip()
        if not goal or not audience:
            raise CmoError("missing_field", "goal and audience are required")
        channel_list: list[str] = []
        for item in (channels or "").split(","):
            name = item.strip().lower()
            if name and name not in channel_list:
                channel_list.append(name)
        if not channel_list:
            channel_list = ["seo", "social", "content", "email"]
        roles = {
            "seo": "ค้นหาเจตนาสูง — บทความ/หน้ารองรับคำค้น",
            "social": "การรับรู้และชุมชน — โพสต์/ตอบกลับ",
            "content": "หลักฐานเชิงลึก — คลิป/เคส/สาธิต",
            "email": " nurturing ผู้ที่สนใจแล้ว",
            "community": "ความสัมพันธ์ระยะยาว",
            "paid": "เร่งการรับรู้ (ต้องขออนุมัติงบ)",
        }
        phases = [
            {"phase": "research", "output": "audience insight 4 ข้อ + จุดต่าง"},
            {
                "phase": "brief",
                "output": "content brief พร้อม proof",
                "tool": "cmo_content_brief",
            },
            {"phase": "produce", "output": "สื่อจาก Content (ไม่ใช่ CMO)"},
            {"phase": "distribute", "output": "โพสต์/เผยแพร่ตามช่อง"},
            {"phase": "measure", "output": "metrics + experiment log"},
        ]
        return as_json(
            {
                "status": "ok",
                "goal": goal,
                "audience": audience,
                "channels": [
                    {"name": name, "role": roles.get(name, "ตามความเหมาะสม")}
                    for name in channel_list
                ],
                "phases": phases,
                "kpis": ["reach", "engagement_rate", "leads", "cost_per_lead"],
                "budget_request": (
                    "ต้องยื่นผ่าน CFO (cfo_spend_request) — CMO อนุมัติงบเองไม่ได้"
                ),
                "risks": [
                    "อย่าเริ่มผลิตก่อน brief มี insight ครบ",
                    "อย่าวัดด้วย reach อย่างเดียว — ต้องมี leads",
                ],
                "runtime": freshness(),
            }
        )
    except CmoError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def cmo_channel_health() -> str:
    """Channel metrics with ratios; null when the denominator is zero."""

    try:
        document = _read_json(_marketing_dir() / "metrics.json")
        rows = document.get("channels")
        if not isinstance(rows, list):
            raise CmoError("invalid_data", "channels must be a list")
        channels = []
        totals = {
            "reach": 0,
            "engagement": 0,
            "leads": 0,
            "spend_usd": 0.0,
            "revenue_usd": 0.0,
        }
        seen: set[str] = set()
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise CmoError("invalid_data", f"channels[{index}] must be an object")
            name = str(row.get("name") or "unknown")
            if name in seen:
                raise CmoError("invalid_data", f"duplicate channel {name}")
            seen.add(name)
            reach = _channel_metric(row, name, "reach", integral=True)
            engagement = _channel_metric(row, name, "engagement", integral=True)
            leads = _channel_metric(row, name, "leads", integral=True)
            spend = _channel_metric(row, name, "spend_usd", integral=False)
            revenue = _channel_metric(row, name, "revenue_usd", integral=False)
            if min(reach, engagement, leads, spend, revenue) < 0:
                raise CmoError("invalid_metric", f"negative metric on channel {name}")
            totals["reach"] += reach
            totals["engagement"] += engagement
            totals["leads"] += leads
            totals["spend_usd"] += spend
            totals["revenue_usd"] += revenue
            channels.append(
                {
                    "name": name,
                    "reach": reach,
                    "engagement": engagement,
                    "leads": leads,
                    "spend_usd": round(spend, 2),
                    "revenue_usd": round(revenue, 2),
                    "engagement_rate": round(engagement / reach, 4) if reach else None,
                    "cost_per_lead_usd": round(spend / leads, 2) if leads else None,
                    "roi": round((revenue - spend) / spend, 2) if spend else None,
                }
            )
        return as_json(
            {
                "status": "ok",
                "channels": channels,
                "count": len(channels),
                "totals": {
                    **totals,
                    "spend_usd": round(totals["spend_usd"], 2),
                    "revenue_usd": round(totals["revenue_usd"], 2),
                    "engagement_rate": round(totals["engagement"] / totals["reach"], 4)
                    if totals["reach"]
                    else None,
                    "cost_per_lead_usd": round(totals["spend_usd"] / totals["leads"], 2)
                    if totals["leads"]
                    else None,
                    "roi": round(
                        (totals["revenue_usd"] - totals["spend_usd"])
                        / totals["spend_usd"],
                        2,
                    )
                    if totals["spend_usd"]
                    else None,
                },
                "runtime": freshness(),
            }
        )
    except CmoError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def cmo_seo_checklist() -> str:
    """The SEO checklist (advisory; nothing is crawled or changed here)."""

    return as_json(
        {
            "status": "ok",
            "note": "advisory only — no crawl, no Search Console, no page changes",
            "sections": {
                "technical": [
                    "robots.txt และ sitemap ถูกต้อง",
                    "Core Web Vitals: LCP<2.5s · INP<200ms · CLS<0.1",
                    "canonical self-referencing",
                    "structured data (Article/Product/FAQ) ไม่มี error",
                ],
                "content": [
                    "หนึ่งหน้า = หนึ่งเจตนาค้นหา",
                    "H1 เดียว + H2/H3 ตาม PAA",
                    "E-E-A-T: ผู้เขียน/แหล่งอ้างอิง",
                    "คำตอบสั้นสำหรับ featured snippet",
                ],
                "links": [
                    "internal links ไป pillar/cluster",
                    "backlinks คุณภาพ (ไม่ใช่ link scheme)",
                    "unlinked mentions → ขอลิงก์",
                ],
                "cannibalization": [
                    "ตรวจ GSC (page+query) ก่อนแก้ title/H1",
                    "หนึ่งคีย์เวิร์ดมีเจ้าของหน้าเดียว",
                    "ถ้าชน → รวม/รีไรต์/ทำ internal link หาเจ้าของ",
                ],
            },
            "runtime": freshness(),
        }
    )


@mcp.tool()
def cmo_experiment_log(
    hypothesis: str, metric: str, result: str, decision: str, note: str = ""
) -> str:
    """Append one marketing experiment (history is never edited)."""

    try:
        hypothesis = (hypothesis or "").strip()
        metric = (metric or "").strip()
        result = (result or "").strip()
        decision = (decision or "").strip().lower()
        if not hypothesis or not metric or not result:
            raise CmoError(
                "missing_field", "hypothesis, metric and result are required"
            )
        if decision not in DECISIONS:
            raise CmoError(
                "invalid_decision",
                f"decision must be one of: {', '.join(sorted(DECISIONS))}",
            )
        note = (note or "").strip()
        if len(note) > MAX_NOTE:
            raise CmoError("note_too_long", f"note exceeds {MAX_NOTE} characters")

        record = {
            "ts": _now().isoformat(),
            "hypothesis": hypothesis,
            "metric": metric,
            "result": result,
            "decision": decision,
            "note": note,
        }
        root = _marketing_dir().resolve()
        path = _marketing_dir() / "experiments.jsonl"
        if not path.resolve().is_relative_to(root):
            raise CmoError(
                "invalid_path", "experiments.jsonl escapes the marketing root"
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("a", encoding="utf-8") as handle:
                handle.write(
                    json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
                )
        except OSError as exc:
            raise CmoError(
                "write_failed", f"experiments.jsonl: {type(exc).__name__}"
            ) from exc
        rows, bad = _read_jsonl(path)
        return as_json(
            {
                "status": "ok",
                "logged": True,
                "experiment_id": f"exp-{uuid.uuid4().hex[:10]}",
                "record": record,
                "total_experiments": len(rows) - 1,  # exclude the one just written
                "bad_lines": bad,
            }
        )
    except CmoError as exc:
        return _error(exc.code, exc.message)


REPLY_CATEGORIES = (
    "opt_out",
    "auto_reply",
    "complaint",
    "interested",
    "objection",
    "not_now",
    "question",
    "other",
)
#: Cue words per category (Thai and English). Order of REPLY_CATEGORIES is the
#: priority: opt-out always wins over "interested".
REPLY_CUES: dict[str, tuple[str, ...]] = {
    "opt_out": (
        "unsubscribe",
        "opt out",
        "opt-out",
        "do not email",
        "don't email",
        "stop",
        "ยกเลิก",
        "ไม่ต้องการ",
        "เลิกส่ง",
    ),
    "auto_reply": (
        "out of office",
        "auto-reply",
        "autoreply",
        "auto reply",
        "away from",
        "on leave",
        "ลาพัก",
        "จะตอบกลับภายหลัง",
    ),
    "complaint": (
        "ไม่พอใจ",
        "แย่",
        "ช้า",
        "ขอเงินคืน",
        "refund",
        "complaint",
        "ร้องเรียน",
        "ผิดหวัง",
        "เสียหาย",
    ),
    "interested": (
        "สนใจ",
        "ราคาเท่าไหร่",
        "เท่าไหร่",
        "สั่งซื้อ",
        "ซื้อ",
        "ใบเสนอราคา",
        "นัด",
        "interested",
        "how much",
        "price",
        "demo",
        "quotation",
    ),
    "objection": (
        "แพง",
        "ยังไม่พร้อม",
        "ขอคิดดู",
        "ไม่แน่ใจ",
        "too expensive",
        "think about it",
        "not sure",
        "budget",
    ),
    "not_now": (
        "ไว้ก่อน",
        "ปีหน้า",
        "later",
        "not now",
        "next quarter",
        "ยังไม่ต้อง",
    ),
    "question": (
        "?",
        "ถาม",
        "how",
        "what",
        "when",
        "where",
        "why",
        "ทำไง",
        "อย่างไร",
        "ที่ไหน",
        "เมื่อไหร่",
    ),
}
REPLY_ACTIONS = {
    "opt_out": "หยุดติดต่อทันที + บันทึก suppression (do-not-contact) ก่อนตอบ",
    "auto_reply": "ไม่ต้องตอบตอนนี้ · ตั้ง follow-up หลังวันที่ระบุ",
    "complaint": "escalate COO/Head ก่อนตอบ · ตอบขอโทษสั้น ๆ + ทางแก้",
    "interested": "ตอบด้วยราคา/ข้อเสนอ + นัดเวลา (ห้ามส่งเองถ้าเป็นอีเมล)",
    "objection": "ตอบ objection ด้วยหลักฐาน · เสนอทางเลือกที่เล็กกว่า",
    "not_now": "บันทึกวันติดตามที่ตกลง · ไม่กดดัน",
    "question": "ตอบคำถามตรง ๆ ก่อนขาย",
    "other": "อ่านให้จบ · เลือกหมวดเองหรือ escalate",
}
MAX_REPLY_CHARS = 5000


@mcp.tool()
def cmo_reply_triage(text: str, channel: str = "") -> str:
    """Classify one inbound reply or comment with deterministic cues.

    Categories in priority order: opt_out, auto_reply, complaint, interested,
    objection, not_now, question, other. It never drafts or sends a reply and
    never echoes the message text back (privacy). A human decides.
    """

    try:
        raw = str(text or "").strip()
        if not raw:
            raise CmoError("empty_reply", "text is required")
        if len(raw) > MAX_REPLY_CHARS:
            raise CmoError("reply_too_long", f"text is longer than {MAX_REPLY_CHARS}")
        normalized = unicodedata.normalize("NFKC", raw).lower()
        scores: dict[str, int] = {}
        cues: dict[str, list[str]] = {}
        for category in REPLY_CATEGORIES:
            hits = [cue for cue in REPLY_CUES.get(category, ()) if cue in normalized]
            if hits:
                scores[category] = len(hits)
                cues[category] = hits[:5]
        category = next((name for name in REPLY_CATEGORIES if name in scores), "other")
        return as_json(
            {
                "status": "ok",
                "category": category,
                "scores": scores,
                "cues": cues.get(category, []),
                "channel": str(channel or "").strip().lower() or None,
                "suggested_action": REPLY_ACTIONS[category],
                "send": False,
                "note": "deterministic cues only; a human decides the reply",
                "runtime": freshness(),
            }
        )
    except CmoError as exc:
        return _error(exc.code, exc.message)


if __name__ == "__main__":
    mcp.run()
