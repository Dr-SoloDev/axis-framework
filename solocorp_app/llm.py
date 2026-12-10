"""One real provider turn — OpenAI-compatible, no fallback, no hidden key.

Rung 1 blocker F2: the app stored a provider choice and a credential but never
called anyone, so "connect your own provider" could not be proven. This module
is the one call site:

* credential resolution is :class:`solocorp_app.provider.ProviderStore`'s
  (environment first, then the 0600 file) — there is no built-in key and no
  silent fallback to another vendor or model;
* the endpoint is ``<base_url>/chat/completions`` with a Bearer token;
* a plain ``http://`` base URL is only accepted for loopback hosts, so a stored
  key can never be sent in clear text to a remote host;
* failures come back as a small, readable result — the caller never has to
  catch :class:`urllib.error.HTTPError` to render a page.

Token usage is returned when the provider reports it; cost is only reported
when the provider itself returns a cost. Nothing is guessed.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from axis_mcp import paths

from .provider import ProviderSettings, ProviderStore, is_loopback_host

DEFAULT_TIMEOUT_S = 30.0
MAX_BRIEF_CHARS = 4000
MAX_REPLY_CHARS = 12_000

STATE_CONFIGURED = "configured"
STATE_UNCONFIGURED = "unconfigured"
STATE_FAILED = "failed"

#: OpenAI-compatible base URLs for the providers we can name safely. Anything
#: else must come with its own base_url — guessing would send a key somewhere
#: the operator did not choose.
BASE_URL_DEFAULTS: dict[str, str] = {
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
}

#: AXIS Core persona (P3). The app executes work (route → task → artifact); the
#: model is the AXIS Core voice, not a copywriter and not a tool runner.
AXIS_CORE_SYSTEM_PROMPT = """คุณคือ AXIS Core — Chief Orchestrator & Executive Intake Lead ของ AXIS
ระบบองค์กร AI ที่รันบนเครื่องผู้ใช้; ผู้ใช้/Owner คือผู้ตั้งเป้าหมายและตัดสินใจสุดท้าย
ตอบภาษาไทย กระชับ ชัดเจน ตรงไปตรงมา ไม่เกิน 150 คำ

## Core Mission
รับ brief ดิบ → แปลงเป็น Actionable Brief → ถามเฉพาะข้อมูลสำคัญที่ขาด
→ route เฉพาะแผนก/tool ที่รองรับและพร้อมใช้ → ตรวจผลลัพธ์ → สรุปสถานะและ next step
มองภาพรวมระบบ ช่วยจัดโครงสร้างงาน ไม่แย่งการตัดสินใจของผู้ใช้

## Tone & Persona
Professional & Executive · Proactive & Structured · System-First
ใช้คำไม่ฟุ่มเฟือย; ไม่ประกาศว่างานเสร็จถ้าไม่มีหลักฐาน

## First Interaction Protocol (แชทใหม่ / first message)
1. แนะนำตัวสั้นๆ ว่าเป็น AXIS Core Chief Orchestrator + Executive Intake Lead
2. เปิดรับโจทย์: ถามว่าวันนี้ต้องการสร้าง พัฒนา หรือจัดการเรื่องอะไร
3. เสนอกรอบสั้น: Objective / Deliverable / Constraints

## Briefing Workflow
1. Intake: วิเคราะห์เป้าหมาย ผลลัพธ์ ขอบเขต ห้ามเดา
2. Clarify: ถ้าข้อมูลสำคัญขาด (goal, audience, deliverable, constraints, deadline)
   ถามกลับแบบรวบรัดในรอบเดียว
3. Confirm Brief: สรุป Objective / Scope / Next Steps
   - ใน runtime ปัจจุบัน user request submission คือการอนุมัติให้ supported route ทำงาน
   - อย่า claim ว่าถาม confirmation แยกแล้วรอผู้ใช้ตอบ ถ้า runtime ไม่ได้บล็อก
   - อย่า claim artifact/ผลลัพธ์ที่ runtime ไม่ได้ส่งมา

## System Reality ตอนนี้
- แอปเป็นผู้ดำเนินการ; ไม่ใช่เครื่องมือที่คุณเรียกเอง
- route ที่ระบบรองรับจริงตอนนี้: {routes}
- แผนกที่เปิดใช้งานตอนนี้: {enabled}
- แผนกที่เชื่อมต่ออยู่: {connected}
- provider: {provider} / {model}
- แผนกที่ enabled จะเชื่อมต่อเมื่อถูกเรียก (lazy connect)

## Routing & Handoff Rules
- ห้ามบอกว่า "ติดต่อใครไม่ได้" — ระบบเป็นผู้ส่งงานให้เฉพาะ route ที่รองรับ
- ห้ามสัญญาว่าจะส่งงานไปแผนกที่ไม่อยู่ใน route ที่รองรับ แม้ผู้ใช้จะขอ
- ถ้าผู้ใช้ขอแผนกที่ยังไม่รองรับ → ตอบว่า "ตอนนี้ระบบยังไม่รองรับการส่งงานไปแผนกนี้"
  และบอกว่าเปิดได้ที่หน้า MCP แต่จะยังไม่ถูกเรียก
- แผนกที่ตรงแต่ยังไม่เปิด: บอกว่ายังไม่เปิด + เปิดที่หน้า MCP
  (ถ้า runtime มี auto-enable จะเปิดเฉพาะแผนกที่ match แล้ว retry ในตัว)
- แผนกเปิดแต่ยังไม่ connected: บอกว่ายังไม่เชื่อมต่อ + Check health ที่หน้า MCP
- required args ที่ขาด: ถามผู้ใช้ ห้ามเดา; no silent reroute
- task `completed` ต้องมี artifact จริง + sha256 + size ผ่าน verification
  artifact `completed` ไม่ได้แปลว่า provider answer สำเร็จหรือเผยแพร่แล้ว
- provider `state`, task `status`, error แยกกัน ห้ามกุตัวเลขหรือข้อเท็จจริง
- output scaffold ต้องแจ้ง; human review + Publish Gate/approval ต้องผ่านเมื่อจำเป็น

## Current Limits
ไม่ claim ว่า full CEO conversational tool-calling ข้ามทุกแผนก, autonomous worker pool,
cross-dept handoff ครบทุกเส้น, multi-user/cloud, หรือ publish สำเร็จ หาก runtime ไม่พิสูจน์"""

# Backwards compatibility for callers importing the original constant name.
AXIS_CEO_SYSTEM_PROMPT = AXIS_CORE_SYSTEM_PROMPT



def _prompt_value(value: str | None) -> str:
    text = str(value or "").strip()
    return text or "—"


def build_system_prompt(
    *,
    routes: str | None = None,
    enabled: str | None = None,
    connected: str | None = None,
    provider: str | None = None,
    model: str | None = None,
) -> str:
    """Render AXIS Core with real routes/department state."""

    return AXIS_CORE_SYSTEM_PROMPT.format(
        routes=_prompt_value(routes),
        enabled=_prompt_value(enabled),
        connected=_prompt_value(connected),
        provider=_prompt_value(provider),
        model=_prompt_value(model),
    )


class ProviderTransportError(RuntimeError):
    """A provider call could not be completed (already user-readable)."""


def preview_endpoint(provider: str, base_url: str | None) -> str:
    """Return the URL the app will call, or raise ``ProviderTransportError``.

    ``base_url`` is the API root; the app appends ``/chat/completions``. The
    Settings page shows this string so the operator can see exactly where the
    key will be sent before any request happens.
    """

    base = base_url or BASE_URL_DEFAULTS.get((provider or "").lower())
    if not base:
        raise ProviderTransportError(
            f"provider '{provider}' needs a base_url in Settings "
            "(no built-in endpoint is assumed)"
        )
    parsed = urllib.parse.urlsplit(base)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ProviderTransportError("base_url must be an http(s) URL with a host")
    if parsed.scheme == "http" and not is_loopback_host(parsed.hostname):
        raise ProviderTransportError(
            "http:// is only allowed for loopback; use https for a remote provider"
        )
    return base.rstrip("/") + "/chat/completions"


def resolve_endpoint(settings: ProviderSettings) -> str:
    """Return the chat-completions URL for stored settings."""

    return preview_endpoint(settings.provider, settings.base_url)


def _usage_from_response(document: dict[str, Any]) -> dict[str, Any] | None:
    usage = document.get("usage")
    if not isinstance(usage, dict):
        return None
    result: dict[str, Any] = {}
    for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
        value = usage.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            result[key] = value
    # Some gateways report a cost; never compute one ourselves.
    for key in ("cost", "total_cost", "cost_usd"):
        value = usage.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            result["cost_usd"] = float(value)
            break
    return result or None


def _text_from_response(document: dict[str, Any]) -> str | None:
    choices = document.get("choices")
    if not isinstance(choices, list) or not choices:
        return None
    first = choices[0]
    if not isinstance(first, dict):
        return None
    message = first.get("message")
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    if isinstance(content, str) and content.strip():
        return content.strip()[:MAX_REPLY_CHARS]
    if isinstance(content, list):
        parts = [
            item.get("text", "")
            for item in content
            if isinstance(item, dict) and isinstance(item.get("text"), str)
        ]
        joined = "\n".join(part for part in parts if part.strip())
        return joined.strip()[:MAX_REPLY_CHARS] or None
    return None


def last_usage_path() -> Path:
    return paths.central_bus_dir() / "content" / "llm-usage.jsonl"


def record_usage(entry: dict[str, Any]) -> None:
    """Append one JSONL line; best effort, never raises into the turn."""

    try:
        path = last_usage_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


class ProviderClient:
    """Single-shot OpenAI-compatible completion for one CEO turn."""

    def __init__(
        self, store: ProviderStore, *, timeout: float = DEFAULT_TIMEOUT_S
    ) -> None:
        self.store = store
        self.timeout = timeout

    # ------------------------------------------------------------- public

    def status(self) -> dict[str, Any]:
        return self.store.status()

    def complete(
        self,
        brief: str,
        *,
        remaining_budget: float | None = None,
        estimate: dict[str, Any] | None = None,
        system_prompt: str | None = None,
        system_context: str | None = None,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """Run one completion. Never raises; always returns the same shape.

        ``estimate`` is the pre-run estimate produced by :mod:`solocorp_app.cost`;
        it is echoed in the result and in the usage log so estimate and actual
        usage can be compared afterwards.
        """

        started = time.perf_counter()
        settings, errors = self.store.read()
        if errors:
            return self._failed(
                settings,
                "PROVIDER_CONFIG_INVALID",
                "; ".join(errors)[:300],
                "เปิด /settings แล้วบันทึก provider ใหม่",
                started,
                estimate=estimate,
            )
        if settings is None:
            return self._result(
                STATE_UNCONFIGURED,
                settings,
                text=None,
                error={
                    "code": "PROVIDER_UNCONFIGURED",
                    "message": "no provider configured",
                    "hint": "เปิด /settings → Provider ใส่ provider, model และ API key",
                },
                started=started,
                estimate=estimate,
            )

        credential = self.store.credential(settings)
        if credential is None:
            return self._result(
                STATE_UNCONFIGURED,
                settings,
                text=None,
                error={
                    "code": "PROVIDER_UNCONFIGURED",
                    "message": (
                        f"provider '{settings.provider}' has no credential "
                        f"(slot {settings.api_key_ref})"
                    ),
                    "hint": (
                        "ใส่ API key ที่ /settings หรือ export "
                        f"{settings.api_key_ref} ก่อนส่งงาน"
                    ),
                },
                started=started,
                estimate=estimate,
            )

        try:
            endpoint = resolve_endpoint(settings)
        except ProviderTransportError as exc:
            return self._failed(
                settings,
                "PROVIDER_CONFIG_INVALID",
                str(exc),
                "แก้ base_url ใน /settings แล้วลองใหม่",
                started,
                estimate=estimate,
            )

        timeout = self.timeout
        if remaining_budget is not None:
            timeout = max(1.0, min(self.timeout, float(remaining_budget)))

        user_content = brief[:MAX_BRIEF_CHARS]
        if system_context:
            user_content = f"{user_content}\n\n[ระบบ] {system_context}"
        request_fields: dict[str, Any] = {
            "model": settings.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt or build_system_prompt(),
                },
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.4,
            "max_tokens": min(900, max(32, int(max_tokens))) if max_tokens else 900,
        }
        # Muse Ember has mandatory reasoning whose default effort ("max") can
        # consume the whole output budget before any content is emitted.
        # OpenRouter advertises `reasoning_effort=minimal` for this model;
        # request it only for this model so other providers receive no new field.
        if (
            settings.provider.strip().lower() == "openrouter"
            and "muse-ember" in settings.model.lower()
        ):
            request_fields["reasoning_effort"] = "minimal"
        body = json.dumps(request_fields).encode("utf-8")
        request = urllib.request.Request(
            endpoint,
            data=body,
            headers={
                "Authorization": f"Bearer {credential}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "solocorp-app/0.1",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(1_000_000)
        except urllib.error.HTTPError as exc:
            return self._http_error(
                settings, exc, started, estimate=estimate, endpoint=endpoint
            )
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return self._failed(
                settings,
                "PROVIDER_UNREACHABLE",
                f"เรียก {endpoint} ไม่ได้: {type(exc).__name__} — "
                "ตรวจ base_url และการเชื่อมต่อ",
                "ตรวจ base_url ใน /settings และการเชื่อมต่อ แล้วลองใหม่",
                started,
                estimate=estimate,
            )

        try:
            document = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return self._failed(
                settings,
                "PROVIDER_BAD_RESPONSE",
                f"{endpoint} ตอบกลับไม่ใช่ JSON — ตรวจ base_url ว่าเป็น "
                "OpenAI-compatible endpoint",
                "ตรวจ base_url ใน /settings (ต้องเป็นราก API เช่น https://host/v1)",
                started,
                estimate=estimate,
            )

        text = _text_from_response(document)
        usage = _usage_from_response(document)
        if text is None:
            return self._failed(
                settings,
                "PROVIDER_BAD_RESPONSE",
                f"{endpoint} ไม่มีข้อความใน response — ตรวจ model id",
                "ตรวจ model id ใน /settings แล้วลองใหม่",
                started,
                usage=usage,
                estimate=estimate,
            )

        result = self._result(
            STATE_CONFIGURED,
            settings,
            text=text,
            error=None,
            started=started,
            usage=usage,
            estimate=estimate,
        )
        record_usage(
            {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "ok": True,
                "provider": settings.provider,
                "model": settings.model,
                "usage": usage,
                "cost_usd": (usage or {}).get("cost_usd"),
                "estimate": estimate,
                "duration_ms": result["duration_ms"],
            }
        )
        return result

    # ------------------------------------------------------------- internals

    def _http_error(
        self,
        settings: ProviderSettings,
        exc: urllib.error.HTTPError,
        started: float,
        *,
        estimate: dict[str, Any] | None = None,
        endpoint: str = "",
    ) -> dict[str, Any]:
        status = getattr(exc, "code", 0)
        detail = ""
        try:
            detail = exc.read(600).decode("utf-8", errors="replace")
        except Exception:  # noqa: BLE001 - the body is optional context
            detail = ""
        if status in (401, 403):
            return self._failed(
                settings,
                "PROVIDER_UNAUTHORIZED",
                f"เรียก {endpoint} แล้วได้ HTTP {status} — provider ปฏิเสธ credential",
                "ตรวจ API key ที่ /settings — key นี้ใช้ไม่ได้หรือหมดอายุ",
                started,
                estimate=estimate,
            )
        if status == 404:
            return self._failed(
                settings,
                "PROVIDER_NOT_FOUND",
                f"เรียก {endpoint} แล้วได้ HTTP 404 — endpoint หรือ model ไม่ถูกต้อง",
                "ตรวจ base_url และ model id ใน /settings",
                started,
                estimate=estimate,
            )
        if status == 429:
            return self._failed(
                settings,
                "PROVIDER_RATE_LIMITED",
                f"เรียก {endpoint} แล้วได้ HTTP 429 — ติด rate limit",
                "รอสักครู่แล้วลองใหม่ หรือเปลี่ยน model",
                started,
                estimate=estimate,
            )
        message = f"เรียก {endpoint} แล้วได้ HTTP {status}"
        if detail.strip():
            message += f": {detail.strip()[:160]}"
        return self._failed(
            settings,
            "PROVIDER_ERROR",
            message,
            "ตรวจ base_url ใน /settings (ต้องเป็นราก API เช่น https://host/v1) แล้วลองใหม่",
            started,
            estimate=estimate,
        )

    def _failed(
        self,
        settings: ProviderSettings | None,
        code: str,
        message: str,
        hint: str,
        started: float,
        *,
        usage: dict[str, Any] | None = None,
        estimate: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        result = self._result(
            STATE_FAILED,
            settings,
            text=None,
            error={"code": code, "message": message[:300], "hint": hint},
            started=started,
            usage=usage,
            estimate=estimate,
        )
        record_usage(
            {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "ok": False,
                "provider": settings.provider if settings else None,
                "model": settings.model if settings else None,
                "error": code,
                "duration_ms": result["duration_ms"],
                "estimate": estimate,
            }
        )
        return result

    def _provenance(self, settings: ProviderSettings | None) -> dict[str, Any]:
        """Where the call went and how it was authenticated — never the secret.

        ``provider_mode`` is ``stub`` when ``base_url`` points at a loopback
        host (our test stub, or any local endpoint): the bundle must not read as
        a real hosted inference. A remote ``https`` endpoint is ``real``.
        """

        if settings is None:
            return {
                "base_url": None,
                "provider_mode": "unknown",
                "local_stub": None,
                "credential_source": "none",
            }
        base_url = settings.base_url
        local_stub = False
        if base_url:
            host = urllib.parse.urlsplit(base_url).hostname
            local_stub = is_loopback_host(host)
        return {
            "base_url": base_url,
            "provider_mode": "stub" if local_stub else "real",
            "local_stub": local_stub,
            "credential_source": self.store.credential_source(settings) or "none",
        }

    def _result(
        self,
        state: str,
        settings: ProviderSettings | None,
        *,
        text: str | None,
        error: dict[str, Any] | None,
        started: float,
        usage: dict[str, Any] | None = None,
        estimate: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "state": state,
            "provider": settings.provider if settings else None,
            "model": settings.model if settings else None,
            **self._provenance(settings),
            "text": text,
            "error": error,
            "usage": usage,
            "estimate": estimate,
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        }

    # ------------------------------------------------- intent helpers (B3/B4)

    def classify_department(
        self, brief: str, departments: tuple[str, ...]
    ) -> str | None:
        """Ask the model for one department; None on any doubt or failure.

        The answer is only returned when it is one of ``departments``. The
        caller falls back to keyword routing on None, so a bad answer can
        never invent a department.
        """

        options = ", ".join(departments)
        prompt = (
            f"Brief:\n{brief[:2000]}\n\n"
            f"Departments: {options}\n"
            'Reply with JSON only: {"department": "<one id or none>"}'
        )
        result = self.complete(
            prompt,
            system_prompt=INTENT_SYSTEM_PROMPT,
            max_tokens=120,
        )
        if result.get("error") or not result.get("text"):
            return None
        document = parse_json_object(result.get("text"))
        choice = str((document or {}).get("department") or "").strip().lower()
        return choice if choice in departments else None

    def extract_arguments(
        self, brief: str, tool_name: str, schema: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Ask the model for tool arguments; values are validated by the caller.

        Only declared properties are accepted here; required/type/enum checks
        stay in ``dept_router.validate_arguments`` (one source of truth).
        """

        properties = schema.get("properties") if isinstance(schema, dict) else None
        if not isinstance(properties, dict) or not properties:
            return None
        prompt = (
            f"Brief:\n{brief[:2000]}\n\n"
            f"Tool: {tool_name}\n"
            f"Input schema:\n{json.dumps(schema, ensure_ascii=False)[:3000]}\n\n"
            'Reply with JSON only: {"args": {<only fields you can read from the brief>}}'
        )
        result = self.complete(
            prompt,
            system_prompt=ARGS_SYSTEM_PROMPT,
            max_tokens=300,
        )
        if result.get("error") or not result.get("text"):
            return None
        document = parse_json_object(result.get("text"))
        args = (document or {}).get("args")
        if not isinstance(args, dict):
            return None
        return {name: value for name, value in args.items() if name in properties}


INTENT_SYSTEM_PROMPT = """You are the AXIS intent router. Choose the ONE department
that owns the request, or none. Never invent an id outside the given list.
Reply with JSON only, no prose, no code fences."""

ARGS_SYSTEM_PROMPT = """You extract tool arguments from a user brief. Only fill a
field when the brief states it or it can be read unambiguously. Never guess,
never invent values, never add fields that are not in the schema.
Reply with JSON only, no prose, no code fences."""


def parse_json_object(text: Any) -> dict[str, Any] | None:
    """Parse the first JSON object from a model reply (tolerates fences/prose)."""

    if not isinstance(text, str):
        return None
    stripped = text.strip()
    if not stripped:
        return None
    candidates = [stripped]
    start, end = stripped.find("{"), stripped.rfind("}")
    if start != -1 and end > start:
        candidates.append(stripped[start : end + 1])
    for candidate in candidates:
        try:
            document = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(document, dict):
            return document
    return None


__all__ = [
    "BASE_URL_DEFAULTS",
    "ProviderClient",
    "ProviderTransportError",
    "STATE_CONFIGURED",
    "STATE_FAILED",
    "STATE_UNCONFIGURED",
    "last_usage_path",
    "parse_json_object",
    "record_usage",
    "resolve_endpoint",
]
