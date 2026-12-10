"""Phase 2 CEO loop helpers: pure router, timeout budget, error mapping.

Pure by design (R1/R2): no ``axis_mcp.departments.*``, no content engine,
no Concat/ffmpeg, no FastAPI, no busd. Only stdlib. All I/O lives in
``solocorp_app.runtime`` which calls these helpers.
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

BRIEF_MAX_CHARS = 2000

# P2-08: preview budget for API echo (raw stays on disk for debug).
BRIEF_PREVIEW_CHARS = 120

# P2-08: secret warning surfaced next to validate_brief (hint only, not a
# validation failure — the turn still runs so DoD 1-5 stay green).
BRIEF_SECRET_HINT = (
    "อย่าใส่ secret/API key ใน brief (เช่น sk-...); เก็บ key ไว้ใน Settings → Provider แทน"
)

CEO_TURN_BUDGET_S = 180.0

TOOL_TIMEOUTS: dict[str, float] = {
    "default": 60.0,
    "render_*": 150.0,
    "tools/list": 5.0,
}

#: The one Content tool that produces a file artifact. Routing uses this name
#: explicitly: the old capability scan fell back to ``content_department_info``
#: (a status tool), which "completed" a task without producing anything.
CONTENT_MODULE = "content-creator"
DRAFT_TOOL = "create_content_draft"

#: Routes the deterministic router actually supports. The CEO prompt renders
#: this exact tuple, so the model cannot promise a route the app does not have.
SUPPORTED_ROUTES: tuple[tuple[str, str], ...] = ((CONTENT_MODULE, DRAFT_TOOL),)

DEFAULT_AUDIENCE = "general business audience"
MAX_TITLE_CHARS = 80

# Keyword → content_type. Order matters: social markers first (a social post
# mentioning "article" is still a social post).
_CONTENT_TYPE_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "social_post",
        (
            "social post",
            "linkedin",
            "facebook",
            "instagram",
            "tiktok",
            "tweet",
            "thread",
            "caption",
            "โพสต์",
            "แคปชัน",
            "ทวีต",
        ),
    ),
    (
        "newsletter",
        ("newsletter", "email campaign", "อีเมล", "จดหมายข่าว"),
    ),
)

_AUDIENCE_PATTERNS = (
    re.compile(r"(?:สำหรับ|ให้กับ|ถึง)\s*([^\n.,;]{1,80})"),
    re.compile(r"\bfor\s+([^\n.,;]{1,80})", re.IGNORECASE),
)


def validate_brief(brief: Any) -> str:
    """Trim and validate a CEO brief; raise ValueError when unusable.

    P2-08 hint: never put secrets (``sk-...``, ``api_key``, bearer tokens)
    in the brief — see :data:`BRIEF_SECRET_HINT`. Validation itself only
    checks length (1-2000 chars); secret filtering happens at API echo time
    via :func:`redact_brief_for_api` so the raw stays on disk for debug.
    """

    if not isinstance(brief, str):
        raise ValueError("brief must be 1-2000 characters")
    trimmed = brief.strip()
    if not trimmed or len(trimmed) > BRIEF_MAX_CHARS:
        raise ValueError("brief must be 1-2000 characters")
    return trimmed


_SK_TOKEN_RE = re.compile(r"sk-[A-Za-z0-9_\-\.]{4,}")
_BEARER_RE = re.compile(r"bearer\s+[A-Za-z0-9_\-\.]+", re.IGNORECASE)
_APIKEY_RE = re.compile(r"api[_-]?key\s*[:=]\s*\S+", re.IGNORECASE)


def contains_possible_secret(text: Any) -> bool:
    """Heuristic secret detector for brief text (P2-08, hint only)."""

    if not isinstance(text, str) or not text:
        return False
    low = text.lower()
    if "sk-" in low:
        return True
    if _BEARER_RE.search(text) is not None:
        return True
    if _APIKEY_RE.search(text) is not None:
        return True
    return False


def redact_brief_for_api(brief: Any) -> str:
    """Redacted brief for single-task API echo (P2-08 strict).

    Raw stays in TaskTracker JSON on disk for debug; the API must never
    echo the full secret. Rules:

    - non-string/empty → ``""``
    - contains a possible secret → secret tokens replaced with
      ``[redacted]``; any leftover ``sk-`` fragment forces ``[redacted]``
    - longer than :data:`BRIEF_PREVIEW_CHARS` → preview + ``" [redacted]"``
    - otherwise → trimmed text as-is (no secret inside)
    """

    if not isinstance(brief, str):
        return ""
    text = brief.strip()
    if not text:
        return ""
    redacted = _SK_TOKEN_RE.sub("[redacted]", text)
    redacted = _BEARER_RE.sub("[redacted]", redacted)
    redacted = _APIKEY_RE.sub("[redacted]", redacted)
    if "sk-" in redacted.lower():
        # Fallback for bare "sk-" fragments the token regex missed.
        redacted = re.sub(r"sk-\S*", "[redacted]", redacted, flags=re.IGNORECASE)
    if len(redacted) > BRIEF_PREVIEW_CHARS:
        return redacted[:BRIEF_PREVIEW_CHARS] + " [redacted]"
    return redacted


def timeout_for_tool(tool_name: str, budget_remaining: float | None = None) -> float:
    """Per-tool ceiling, capped by the remaining turn budget."""

    if tool_name == "tools/list":
        ceiling = TOOL_TIMEOUTS["tools/list"]
    elif tool_name.startswith("render_"):
        ceiling = TOOL_TIMEOUTS["render_*"]
    else:
        ceiling = TOOL_TIMEOUTS["default"]
    if budget_remaining is None:
        return ceiling
    try:
        remaining = float(budget_remaining)
    except (TypeError, ValueError):
        return ceiling
    if remaining <= 0:
        return min(ceiling, 1.0)
    return min(ceiling, remaining)


def derive_draft_args(brief: str) -> dict[str, Any]:
    """Derive ``create_content_draft`` arguments from a free-text brief.

    Deterministic and pure (no model call): the brief is the topic, its first
    line is the title, the audience comes from an explicit ``สำหรับ/for``
    phrase when present, and the content type from keywords. Nothing here
    guesses silently about what the user asked for — every derivation is
    reported in ``route_reason``.
    """

    text = brief.strip() if isinstance(brief, str) else ""
    first_line = text.splitlines()[0].strip() if text else ""
    title = (first_line or "Content draft")[:MAX_TITLE_CHARS]

    low = text.lower()
    content_type = "article"
    for kind, markers in _CONTENT_TYPE_RULES:
        if any(marker in low for marker in markers):
            content_type = kind
            break

    audience = DEFAULT_AUDIENCE
    for pattern in _AUDIENCE_PATTERNS:
        match = pattern.search(text)
        if match:
            candidate = match.group(1).strip()
            if candidate:
                audience = candidate[:80]
                break

    return {
        "title": title,
        "topic": text,
        "target_audience": audience,
        "content_type": content_type,
        "campaign_id": "",
    }


def no_artifact_error(module_id: str, tool_name: str) -> dict[str, str]:
    """The fail-closed error for "tool returned no file we can verify"."""

    return {
        "code": "NO_ARTIFACT",
        "message": (
            f"{module_id}/{tool_name} returned no artifact file; "
            "the task is not complete"
        )[:200],
        "hint": (
            "ตรวจว่า content-creator เปิดอยู่และ tool คืน path ของไฟล์จริง; "
            "ถ้าเป็น status tool ให้ route ไป create_content_draft"
        ),
    }


FIRST_INTERACTION_MESSAGE = """สวัสดีครับ ผมคือ AXIS Core — Chief Orchestrator ผู้ดูแลภาพรวมระบบและรับบรีฟงานหลัก
วันนี้คุณต้องการสร้าง พัฒนา หรือจัดการเรื่องอะไรครับ?

เล่ามาได้เลย หรือใช้กรอบสั้นๆ:
• เป้าหมายหลัก (Objective): ต้องการทำอะไร หรือแก้ปัญหาเรื่องไหน
• ผลลัพธ์ที่ต้องการ (Deliverable): อยากได้งานออกมาในรูปแบบใด
• เงื่อนไขสำคัญ (Constraints): กรอบเวลา ขอบเขต งบประมาณ หรือข้อจำกัด"""

SMALL_TALK_REPLY = FIRST_INTERACTION_MESSAGE

#: CEO reply when nothing in the brief matches a department and no explicit
#: Content request was made. Deterministic (no model, no task, no artifact).
CEO_NO_ROUTE_LEAD = "ผม AXIS Core ครับ — ไม่มีแผนกที่รับงานนี้"
CEO_NO_ROUTE_HINT = "ลองระบุแผนกหรือรายละเอียดงานเพิ่มเติมครับ"


def no_route_reply(enabled_departments: list[str] | None = None) -> str:
    """CEO no-route reply; enabled department names are best-effort context."""

    names = [
        str(name).strip()
        for name in (enabled_departments or [])
        if str(name or "").strip()
    ]
    reply = CEO_NO_ROUTE_LEAD
    if names:
        reply += f" · แผนกที่เปิดใช้งานอยู่: {', '.join(names[:8])}"
    return f"{reply} · {CEO_NO_ROUTE_HINT}"


#: Thai words that mark an explicit Content request. Without one of these (or
#: CLI ``draft_args``) a brief with no matching department is answered by the
#: CEO instead of silently becoming a content task.
CONTENT_REQUEST_MARKERS_TH: tuple[str, ...] = (
    "คอนเทนต์",
    "โพสต์",
    "แคปชัน",
    "บทความ",
    "สคริปต์",
    "วิดีโอ",
    "จดหมายข่าว",
    "ทวีต",
)

#: English Content markers, matched on word boundaries so "javascript" is not
#: read as "script" and "postgres" is not read as "post".
_CONTENT_REQUEST_RE = re.compile(
    r"(?<![a-z])("
    r"content|post|caption|article|script|video|newsletter|blog|"
    r"linkedin|facebook|instagram|tiktok|youtube|twitter|tweet|reel|podcast"
    r")(?![a-z])",
    re.IGNORECASE,
)


def is_content_request(brief: str) -> bool:
    """True only when the brief explicitly asks for Content work."""

    text = str(brief or "").lower()
    if not text:
        return False
    if any(marker in text for marker in CONTENT_REQUEST_MARKERS_TH):
        return True
    return _CONTENT_REQUEST_RE.search(text) is not None


_GREETINGS = {
    "สวัสดี",
    "สวัสดีครับ",
    "สวัสดีค่ะ",
    "hello",
    "hi",
    "hey",
    "ดีครับ",
    "ดีค่ะ",
    "test",
}

#: If any of these appear, the brief is treated as work even if it starts with a
#: greeting ("สวัสดี ช่วยเขียนโพสต์..."). Keep "ceo"/"axis" out so a greeting to
#: the CEO is still small talk.
_WORK_KEYWORDS = (
    "เขียน",
    "โพสต์",
    "บทความ",
    "สคริปต์",
    "สรุป",
    "รายงาน",
    "ตรวจ",
    "วิเคราะห์",
    "วางแผน",
    "สร้าง",
    "ทำ",
    "ช่วย",
    "ส่ง",
    "เรียก",
    "เปิด",
    "ปิด",
    "ตั้ง",
    "อัปเดต",
    "แก้",
    "เพิ่ม",
    "ลบ",
    "คำนวณ",
    "การเงิน",
    "งบ",
    "การตลาด",
    "ขาย",
    "ลูกค้า",
    "สัญญา",
    "กฎหมาย",
    "content",
    "brief",
    "cfo",
    "cmo",
    "sales",
    "legal",
    "web3",
    "write",
    "create",
    "make",
    "check",
    "send",
    "report",
    "draft",
    "post",
    "plan",
    "analyze",
    "summary",
    "budget",
    "forecast",
    "pipeline",
    "customer",
    "contract",
    "compliance",
    "marketing",
    "seo",
    "wallet",
    "crypto",
    "blockchain",
)


def _normalize_text(value: str) -> str:
    return re.sub(r"[\s\W_]+", "", value.lower(), flags=re.UNICODE)


def is_small_talk(brief: str) -> bool:
    """True for greetings/tests that should not create a task or artifact."""

    raw = str(brief or "").strip()
    if not raw:
        return False
    lowered = raw.lower()
    normalized = _normalize_text(raw)
    if any(keyword in lowered or keyword in normalized for keyword in _WORK_KEYWORDS):
        return False
    if normalized in _GREETINGS:
        return True
    if normalized.startswith("สวัสดี"):
        return True
    match = re.match(r"^(hello|hi|hey)\b(.*)$", lowered)
    if match:
        rest = re.sub(r"[^a-z0-9]+", " ", match.group(2)).split()
        if all(word in {"there", "axis", "ceo", "owner", "team"} for word in rest):
            return True
    return len(normalized) < 12


#: CEO-level quick intents for the home-page shortcut buttons. These are
#: answered by the AXIS Core inside the app from local state only — they must
#: never create a task/artifact or call a department tool/provider. Matching
#: is exact after stripping a small set of polite prefixes/suffixes, so a
#: work brief with trailing content ("สรุปสถานะวันนี้เป็นโพสต์ LinkedIn")
#: still flows to the normal department routing.
CEO_QUICK_INTENT_TODAY_STATUS = "today_status"
CEO_QUICK_INTENT_PENDING_TASKS = "pending_tasks"
CEO_QUICK_INTENT_MCP_CATALOG = "mcp_catalog"

_CEO_QUICK_KEYS: dict[str, str] = {
    "สรุปสถานะวันนี้": CEO_QUICK_INTENT_TODAY_STATUS,
    "ดูงานค้าง": CEO_QUICK_INTENT_PENDING_TASKS,
    "เปิดแคตตาล็อกmcp": CEO_QUICK_INTENT_MCP_CATALOG,
    "เปิดแคตตาล็อก": CEO_QUICK_INTENT_MCP_CATALOG,
    "ดูแคตตาล็อกmcp": CEO_QUICK_INTENT_MCP_CATALOG,
    "openmcpcatalog": CEO_QUICK_INTENT_MCP_CATALOG,
    "showmcpcatalog": CEO_QUICK_INTENT_MCP_CATALOG,
    "mcpcatalog": CEO_QUICK_INTENT_MCP_CATALOG,
}

_CEO_QUICK_PREFIXES = ("กรุณา", "โปรด", "ช่วย", "ขอ")
_CEO_QUICK_SUFFIXES = (
    "ให้หน่อยครับ",
    "ให้หน่อยค่ะ",
    "หน่อยครับ",
    "หน่อยค่ะ",
    "นะครับ",
    "ให้หน่อย",
    "ครับ",
    "ค่ะ",
    "คะ",
    "หน่อย",
    "นะ",
)


def _normalize_quick_text(value: str) -> str:
    """Lowercase + drop whitespace/punctuation, keep Thai combining marks.

    ``_normalize_text`` strips Thai vowel/tone marks (they are not ``\\w``),
    which would mangle every Thai shortcut phrase, so quick intents use
    this category-based normalization instead.
    """

    lowered = value.lower()
    return "".join(
        char
        for char in lowered
        if not char.isspace() and not unicodedata.category(char).startswith("P")
    )


def ceo_quick_intent(brief: str) -> str | None:
    """Return the CEO quick intent for an exact shortcut phrase, else None.

    Only the three home-page shortcut phrases (plus polite variants such as
    "ช่วยสรุปสถานะวันนี้ให้หน่อยครับ") match. Anything with extra work
    content after the phrase returns ``None`` and keeps the normal routing.
    """

    raw = str(brief or "").strip()
    if not raw:
        return None
    key = _normalize_quick_text(raw)
    for prefix in _CEO_QUICK_PREFIXES:
        if key.startswith(prefix) and len(key) > len(prefix):
            key = key[len(prefix) :]
            break
    changed = True
    while changed:
        changed = False
        for suffix in _CEO_QUICK_SUFFIXES:
            if key.endswith(suffix) and len(key) > len(suffix):
                key = key[: -len(suffix)]
                changed = True
                break
    return _CEO_QUICK_KEYS.get(key)


def is_ceo_quick_intent(brief: str) -> bool:
    return ceo_quick_intent(brief) is not None


def _ceo_quick_num(value: Any) -> str:
    if value is None or isinstance(value, bool):
        return "—"
    try:
        return str(int(value))
    except (TypeError, ValueError):
        return "—"


def ceo_quick_reply(intent: str, stats: dict[str, Any] | None = None) -> str:
    """Thai AXIS Core reply for a quick intent from local stats (fail-soft).

    ``stats`` keys (all optional, missing → ``—``, never invented):
    ``modules_enabled``, ``modules_connected``, ``modules_total``,
    ``tasks_total``, ``tasks_pending``, ``queue_depth``.
    """

    values = stats or {}
    connected = _ceo_quick_num(values.get("modules_connected"))
    enabled = _ceo_quick_num(values.get("modules_enabled"))
    total_modules = _ceo_quick_num(values.get("modules_total"))
    tasks_total = _ceo_quick_num(values.get("tasks_total"))
    tasks_pending = _ceo_quick_num(values.get("tasks_pending"))
    queue_depth = _ceo_quick_num(values.get("queue_depth"))
    mcp_line = f"โมดูลเปิดใช้งาน {enabled} (เชื่อมต่อ {connected}/{total_modules})"
    tasks_line = f"งานทั้งหมด {tasks_total} · รอดำเนินการ {tasks_pending}"
    if intent == CEO_QUICK_INTENT_PENDING_TASKS:
        return (
            "ผม AXIS Core ครับ — งานค้างตอนนี้: "
            f"{tasks_line} · {mcp_line} · งานค้างในคิว {queue_depth} ครับ "
            "ดูรายการงานได้ที่หน้า งาน (/tasks) ครับ"
        )
    if intent == CEO_QUICK_INTENT_MCP_CATALOG:
        return (
            "ผม AXIS Core ครับ — แคตตาล็อก MCP: "
            f"{mcp_line} · {tasks_line} · งานค้างในคิว {queue_depth} ครับ "
            "เปิดดูโมดูลและเครื่องมือทั้งหมดได้ที่หน้า MCP (/modules) ครับ"
        )
    return (
        "ผม AXIS Core ครับ — สรุปสถานะวันนี้: "
        f"{mcp_line} · {tasks_line} · งานค้างในคิว {queue_depth} ครับ "
        "ดูรายละเอียดได้ที่หน้า MCP (/modules) และ งาน (/tasks) ครับ"
    )


def route_brief(
    brief: str, modules_view: list[dict[str, Any]]
) -> tuple[str, str, dict[str, Any], str]:
    """Deterministic content route: ``content-creator`` → ``create_content_draft``.

    Pure (no I/O): reads only ``modules_view`` (``runtime.modules()``). The tool
    is fixed, not chosen from declared capabilities: a capability list says
    *what a module offers*, not *which tool produces the artifact*, and using it
    as a router is what made the chat complete tasks without a file.

    Never reroutes silently (R4): when content-creator is not usable the caller
    still gets ``content-creator`` back with a ``no enabled...`` reason so the
    turn ends as ``failed`` with a hint, not a silent hop.
    """

    trimmed = brief.strip() if isinstance(brief, str) else ""
    entry: dict[str, Any] | None = None
    for module in modules_view or []:
        if isinstance(module, dict) and module.get("id") == CONTENT_MODULE:
            entry = module
            break

    args = derive_draft_args(trimmed)

    if entry is None:
        reason = f"no enabled department available; {CONTENT_MODULE} is missing"
    elif not entry.get("enabled"):
        reason = f"no enabled department available; {CONTENT_MODULE} is disabled"
    else:
        observation = entry.get("observation")
        if observation == "error":
            reason = f"no enabled department available; {CONTENT_MODULE} is error"
        elif observation in ("connected", "connecting", None):
            reason = (
                "Phase2 content route: brief → create_content_draft "
                f"(content_type={args['content_type']}, scaffold + human review); "
                "content-creator is the only enabled department"
            )
        else:
            state = observation or "disconnected"
            reason = f"no enabled department available; {CONTENT_MODULE} is {state}"

    if len(reason) > 500:
        reason = reason[:500]
    return (CONTENT_MODULE, DRAFT_TOOL, args, reason)


def tool_payload(result: Any) -> dict[str, Any]:
    """Unwrap a tool result into the JSON document the tool returned.

    FastMCP wraps a string-returning tool as ``{"result": "<json text>"}``.
    A dict may also arrive directly (older servers, tests), and an error may be
    reported *inside* the payload as ``{"status": "error", ...}`` rather than
    as an MCP ``isError`` — the caller must treat that as a failure.
    """

    if not isinstance(result, dict):
        return {}
    inner = result.get("result")
    if isinstance(inner, str):
        try:
            decoded = json.loads(inner)
        except json.JSONDecodeError:
            return result
        return decoded if isinstance(decoded, dict) else result
    return result


def payload_error(result: Any) -> str | None:
    """Return a human-readable error when the tool reported one, else None."""

    payload = tool_payload(result)
    if not payload:
        return None
    status = payload.get("status")
    if isinstance(status, str) and status.lower() == "error":
        message = payload.get("message") or payload.get("error") or "tool error"
        return str(message)[:300]
    if payload.get("isError") is True:
        return str(payload.get("message") or "tool error")[:300]
    return None


def artifact_candidates(result: Any) -> list[str]:
    """Path-like strings a tool returned, in priority order (no verification).

    Verification (exists on disk, sha256) is I/O and belongs to the runtime —
    this helper only reads the payload so the rule "completed needs a verified
    artifact" can be unit-tested with plain dicts.
    """

    payload = tool_payload(result)
    if not payload:
        return []

    candidates: list[str] = []

    def _add(value: Any) -> None:
        if isinstance(value, str) and value.strip():
            candidates.append(value.strip())

    for key in ("path", "artifact", "filename", "manifest", "result_ref"):
        _add(payload.get(key))

    for key in ("artifacts", "assets", "outputs"):
        value = payload.get(key)
        if isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    _add(item)
                elif isinstance(item, dict):
                    for nested_key in ("path", "artifact", "filename"):
                        _add(item.get(nested_key))

    # De-duplicate, keep order.
    seen: set[str] = set()
    unique: list[str] = []
    for candidate in candidates:
        if candidate not in seen:
            seen.add(candidate)
            unique.append(candidate)
    return unique


def artifact_refs_from_result(result: Any) -> list[str]:
    """Deprecated shim: path candidates only, still unverified."""

    return artifact_candidates(result)


def artifact_refs_from_result(result: Any) -> list[str]:
    """Extract artifact refs from a tool result; empty when nothing usable."""

    if result is None:
        return []
    if isinstance(result, dict):
        refs = result.get("artifact_refs")
        if isinstance(refs, list) and all(isinstance(item, str) for item in refs):
            return [item for item in refs if item][:20]
        for key in ("filenames", "artifacts"):
            value = result.get(key)
            if isinstance(value, list) and all(isinstance(item, str) for item in value):
                return [item for item in value if item][:20]
        for key in ("filename", "result_ref", "artifact", "path", "manifest"):
            value = result.get(key)
            if isinstance(value, str) and value.strip():
                return [value.strip()]
        return []
    if isinstance(result, list):
        strings = [item for item in result if isinstance(item, str) and item.strip()]
        return strings[:20]
    if isinstance(result, str) and result.strip():
        return [result.strip()[:500]]
    return []


def map_error(
    exc: BaseException,
    module_id: str = "content-creator",
    observation: str | None = None,
) -> dict[str, str]:
    """Map any turn failure to the PRD §2.4 vocabulary (6 codes only)."""

    name = type(exc).__name__
    detail = str(exc).strip().replace("\n", " ") if str(exc) else name
    low = detail.lower()
    prefix = module_id or "content-creator"

    if "brief must be 1-2000" in low or "brief must be 1" in low:
        return {
            "code": "BRIEF_INVALID",
            "message": "brief must be 1-2000 characters",
            "hint": "พิมพ์ brief 1–2000 ตัวอักษรแล้วส่งใหม่",
        }
    if "disabled" in low or "is disabled" in low:
        return {
            "code": "MODULE_DISABLED",
            "message": f"{prefix} is disabled",
            "hint": "ไปที่ Modules → Enable content-creator แล้วส่ง brief ใหม่อีกครั้ง",
        }
    if (
        "not connected" in low
        or "is not connected" in low
        or "not-connected" in low
        or "no enabled module" in low
        or "no enabled department" in low
        or "no_route" in low
        or "no route" in low
    ):
        state = observation or "disconnected"
        message = f"{prefix} is not connected ({state})"
        return {
            "code": "MODULE_DISCONNECTED",
            "message": message[:200],
            "hint": "ไปที่ Modules → กด Check ที่ content-creator; ถ้ายัง error ดู last_error ในหน้า Modules",
        }
    if "provider" in low or "unconfigured" in low:
        return {
            "code": "INTERNAL",
            "message": f"internal error: {name}"[:200],
            "hint": "ไปที่ Settings ตั้งค่า provider แล้วส่ง brief ใหม่อีกครั้ง",
        }
    if (
        "timed out" in low
        or "timeout" in low
        or "timedout" in low
        or "exited" in low
        or "malformed" in low
        or "non-object result" in low
    ):
        if observation in ("connected", "connecting", None) and (
            "timed out" in low or "timeout" in low
        ):
            # Timeout during an established call -> tool failure path.
            return {
                "code": "TOOL_FAILED",
                "message": f"content tool failed: {detail[:120]}",
                "hint": "ลอง brief ใหม่อีกครั้ง; ถ้ายังล้มให้ย่อ brief ให้สั้นลงแล้วส่งใหม่",
            }
        return {
            "code": "MODULE_ERROR",
            "message": f"{prefix} unavailable: {detail[:120]}",
            "hint": "ดู last_error ในหน้า Modules แล้วกด Check อีกครั้ง; ถ้ายังล้มให้เก็บ log มาส่ง feedback",
        }
    if (
        "unavailable" in low
        or "connect" in low
        or "handshake" in low
        or "no command" in low
        or "invalid tools" in low
        or "not found in registry" in low
        or "unknown module" in low
    ):
        return {
            "code": "MODULE_ERROR",
            "message": f"{prefix} unavailable: {detail[:120]}",
            "hint": "ดู last_error ในหน้า Modules แล้วกด Check อีกครั้ง; ถ้ายังล้มให้เก็บ log มาส่ง feedback",
        }
    if observation not in ("connected", "connecting", None) and observation is not None:
        # Call attempted while the observation was already bad.
        return {
            "code": "MODULE_DISCONNECTED",
            "message": f"{prefix} is not connected ({observation})"[:200],
            "hint": "ไปที่ Modules → กด Check ที่ content-creator; ถ้ายัง error ดู last_error ในหน้า Modules",
        }
    return {
        "code": "TOOL_FAILED",
        "message": f"content tool failed: {detail[:120]}",
        "hint": "ลอง brief ใหม่อีกครั้ง; ถ้ายังล้มให้ย่อ brief ให้สั้นลงแล้วส่งใหม่",
    }


__all__ = [
    "BRIEF_MAX_CHARS",
    "BRIEF_PREVIEW_CHARS",
    "BRIEF_SECRET_HINT",
    "CEO_NO_ROUTE_HINT",
    "CEO_NO_ROUTE_LEAD",
    "CEO_TURN_BUDGET_S",
    "CONTENT_MODULE",
    "CONTENT_REQUEST_MARKERS_TH",
    "DEFAULT_AUDIENCE",
    "DRAFT_TOOL",
    "TOOL_TIMEOUTS",
    "artifact_candidates",
    "artifact_refs_from_result",
    "contains_possible_secret",
    "derive_draft_args",
    "is_content_request",
    "map_error",
    "no_route_reply",
    "no_artifact_error",
    "payload_error",
    "redact_brief_for_api",
    "route_brief",
    "is_small_talk",
    "is_ceo_quick_intent",
    "ceo_quick_intent",
    "ceo_quick_reply",
    "CEO_QUICK_INTENT_MCP_CATALOG",
    "CEO_QUICK_INTENT_PENDING_TASKS",
    "CEO_QUICK_INTENT_TODAY_STATUS",
    "SMALL_TALK_REPLY",
    "SUPPORTED_ROUTES",
    "timeout_for_tool",
    "tool_payload",
    "validate_brief",
]
