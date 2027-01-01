"""Department router: hybrid intent (B3) + argument collection (B4).

The router stays pure: no provider imports, no FastAPI, no content engine. The
caller may inject a ``classifier`` (brief → department) and an ``extractor``
(brief + tool schema → candidate arguments); both are optional, and keyword
routing / submitted values remain the fallback. A model answer is only ever
used when it validates against the known roster or the tool's JSON schema.

A tool that needs arguments is never called with guessed values: the router
returns an ``args_request`` (field list for the form, values already known,
missing required fields) and the caller asks the user.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from axis_mcp import paths

DEPT_TOOL_TIMEOUT_S = 20.0

#: Department tools that legitimately run longer than the default ceiling:
#: a code-generation build is one LLM call plus file writes, not a 20 s tool.
DEPT_TOOL_TIMEOUTS: dict[str, float] = {
    "engineering_build_backend": 150.0,
    "engineering_build_frontend": 150.0,
}


def department_tool_timeout(
    tool_name: str, budget_remaining: float | None = None
) -> float:
    """Per-tool ceiling for a department call, capped by the turn budget."""

    ceiling = DEPT_TOOL_TIMEOUTS.get(tool_name, DEPT_TOOL_TIMEOUT_S)
    if budget_remaining is None:
        return ceiling
    try:
        remaining = float(budget_remaining)
    except (TypeError, ValueError):
        return ceiling
    if remaining <= 0:
        return min(ceiling, 1.0)
    return min(ceiling, remaining)


DISCOVERY_TIMEOUT_S = 5.0
DISCOVERY_TTL_S = 300.0
MAX_FORM_FIELDS = 12

#: brief + candidate departments → one department id or None (never trusted raw).
Classifier = Callable[[str, tuple[str, ...]], "str | None"]
#: brief + tool name + JSON schema → candidate arguments or None.
Extractor = Callable[[str, str, dict[str, Any]], "dict[str, Any] | None"]

#: Stable allowlist per department, in default preference order. Only these
#: zero-argument tools may be called by the MVP router.
DEPT_ALLOWLIST: dict[str, tuple[str, ...]] = {
    "cfo": (
        "cfo_budget_status",
        "cfo_runway",
        "cfo_llm_cost",
        "cfo_subscriptions",
        "cfo_monthly_report",
    ),
    "cmo": (
        "cmo_brand_guide",
        "cmo_channel_health",
        "cmo_seo_checklist",
        "cmo_department_info",
    ),
    "sales": (
        "sales_pipeline_summary",
        "sales_forecast",
        "sales_stale_deals",
        "sales_signals",
    ),
    "legal": (
        "legal_list_matters",
        "legal_department_info",
    ),
    "web3": (
        "web3_approval_review",
        "web3_protocol_risk",
        "web3_contract_checklist",
        "web3_department_info",
    ),
    "cto": (
        "unified_technical_health",
        "unified_list_tools_tool",
    ),
}

#: Keyword → department. Order is the tie-breaker when a brief matches more
#: than one department. "คอนเทนต์" is deliberately absent: content has its own
#: route and must not be swallowed by CMO.
DEPT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "cfo": (
        "cfo",
        "การเงิน",
        "งบ",
        "ประมาณการ",
        "เงินสด",
        "runway",
        "ค่าใช้จ่าย",
        "subscription",
        "บัญชี",
        "budget",
        "finance",
        "cash",
    ),
    "cmo": (
        "cmo",
        "การตลาด",
        "แบรนด์",
        "seo",
        "แคมเปญ",
        "โฆษณา",
        "marketing",
        "brand",
        "campaign",
    ),
    "sales": (
        "sales",
        "ขาย",
        "ดีล",
        "pipeline",
        "forecast",
        "ลูกค้า",
        "deal",
    ),
    "legal": (
        "legal",
        "กฎหมาย",
        "สัญญา",
        "compliance",
        "ตรวจสอบเอกสาร",
        "contract",
    ),
    "web3": (
        "web3",
        "blockchain",
        "crypto",
        "กระเป๋า",
        "on-chain",
        "solana",
        "defi",
    ),
    "cto": (
        "cto",
        "architect",
        "สถาปัตยกรรม",
        "engineering",
        "วิศวกรรม",
        "backend",
        "frontend",
        "devops",
        "code review",
        "system design",
        "ออกแบบระบบ",
        "เขียนโค้ด",
        "technical health",
    ),
}

_DEPARTMENT_ORDER = ("cfo", "cto", "cmo", "sales", "legal", "web3")
_CACHE: dict[tuple[int, str], tuple[float, "DiscoveryResult"]] = {}


@dataclass(frozen=True)
class ToolInfo:
    name: str
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    requires_args: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
        }


@dataclass(frozen=True)
class DiscoveryResult:
    tools: list[ToolInfo] = field(default_factory=list)
    all_tools: list[ToolInfo] = field(default_factory=list)
    reason: str | None = None


@dataclass(frozen=True)
class DepartmentDecision:
    module_id: str
    tool_name: str | None = None
    reason: str = ""
    error: dict[str, str] | None = None
    args: dict[str, Any] = field(default_factory=dict)
    args_request: dict[str, Any] | None = None


def _schema_properties(schema: Any) -> dict[str, Any]:
    if not isinstance(schema, dict):
        return {}
    properties = schema.get("properties")
    return properties if isinstance(properties, dict) else {}


def _required_fields(schema: Any) -> list[str]:
    if not isinstance(schema, dict):
        return []
    required = schema.get("required")
    if not isinstance(required, list):
        return []
    return [name for name in required if isinstance(name, str) and name]


def form_fields(schema: Any) -> list[dict[str, Any]]:
    """Render a tool's input schema as form fields (bounded, ordered)."""

    properties = _schema_properties(schema)
    required = set(_required_fields(schema))
    fields: list[dict[str, Any]] = []
    for name, raw in properties.items():
        if not isinstance(name, str) or not name:
            continue
        spec = raw if isinstance(raw, dict) else {}
        entry: dict[str, Any] = {
            "name": name,
            "type": str(spec.get("type") or "string"),
            "required": name in required,
            "description": str(spec.get("description") or "")[:200],
        }
        enum = spec.get("enum")
        if isinstance(enum, list) and enum:
            entry["enum"] = [str(item)[:80] for item in enum[:50]]
        if "default" in spec:
            entry["default"] = spec["default"]
        fields.append(entry)
        if len(fields) >= MAX_FORM_FIELDS:
            break
    return fields


def _coerce(spec: dict[str, Any], value: Any) -> tuple[bool, Any, str]:
    """Strict JSON-schema-subset coercion. No guessing: invalid stays invalid."""

    expected = str(spec.get("type") or "string")
    if expected == "string":
        if isinstance(value, str):
            return True, value, ""
        if isinstance(value, (int, float, bool)):
            return True, str(value), ""
        return False, None, "must be a string"
    if expected == "integer":
        if isinstance(value, bool):
            return False, None, "must be an integer"
        if isinstance(value, int):
            return True, value, ""
        text = str(value).strip()
        try:
            return True, int(text), ""
        except (TypeError, ValueError):
            return False, None, "must be an integer"
    if expected == "number":
        if isinstance(value, bool):
            return False, None, "must be a number"
        if isinstance(value, (int, float)):
            return True, float(value), ""
        try:
            number = float(str(value).strip())
        except (TypeError, ValueError):
            return False, None, "must be a number"
        if number != number or number in (float("inf"), float("-inf")):
            return False, None, "must be a finite number"
        return True, number, ""
    if expected == "boolean":
        if isinstance(value, bool):
            return True, value, ""
        text = str(value).strip().lower()
        if text in ("true", "1", "on", "yes"):
            return True, True, ""
        if text in ("false", "0", "off", "no"):
            return True, False, ""
        return False, None, "must be a boolean"
    if expected == "array":
        if isinstance(value, list):
            return True, value, ""
        text = str(value).strip()
        if not text:
            return False, None, "must be an array"
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return False, None, "must be a JSON array"
        return (
            (True, parsed, "")
            if isinstance(parsed, list)
            else (False, None, "must be a JSON array")
        )
    if expected == "object":
        if isinstance(value, dict):
            return True, value, ""
        text = str(value).strip()
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return False, None, "must be a JSON object"
        return (
            (True, parsed, "")
            if isinstance(parsed, dict)
            else (False, None, "must be a JSON object")
        )
    return True, value, ""


def validate_arguments(
    schema: Any, values: Any
) -> tuple[dict[str, Any], list[str], dict[str, str]]:
    """Validate submitted/extracted values against the tool schema.

    Unknown properties are dropped (never forwarded). Returns
    ``(clean, missing_required, errors)``.
    """

    properties = _schema_properties(schema)
    clean: dict[str, Any] = {}
    errors: dict[str, str] = {}
    if not isinstance(values, dict):
        values = {}
    for name, value in values.items():
        if name not in properties:
            continue
        spec = properties[name] if isinstance(properties[name], dict) else {}
        ok, coerced, reason = _coerce(spec, value)
        if not ok:
            errors[name] = reason
            continue
        enum = spec.get("enum")
        if isinstance(enum, list) and enum and coerced not in enum:
            if str(coerced) not in [str(item) for item in enum]:
                errors[name] = f"must be one of {enum[:5]}"
                continue
        if isinstance(coerced, (int, float)) and not isinstance(coerced, bool):
            minimum = spec.get("minimum")
            maximum = spec.get("maximum")
            if isinstance(minimum, (int, float)) and coerced < minimum:
                errors[name] = f"must be >= {minimum}"
                continue
            if isinstance(maximum, (int, float)) and coerced > maximum:
                errors[name] = f"must be <= {maximum}"
                continue
        clean[name] = coerced
    missing = [name for name in _required_fields(schema) if name not in clean]
    return clean, missing, errors


def collect_arguments(
    brief: str,
    tool_name: str,
    schema: Any,
    *,
    submitted: Any = None,
    extractor: Extractor | None = None,
) -> tuple[dict[str, Any], list[str], dict[str, str]]:
    """Submitted values win; the extractor only fills still-missing fields."""

    values, missing, errors = validate_arguments(schema, submitted)
    if extractor is not None and missing:
        try:
            candidate = extractor(
                str(brief or ""), tool_name, schema if isinstance(schema, dict) else {}
            )
        except Exception:  # noqa: BLE001 - an extractor must never break routing
            candidate = None
        if isinstance(candidate, dict):
            merged = {**candidate, **values}
            filled, _missing, _errors = validate_arguments(schema, merged)
            for name in list(missing):
                if name in filled and name not in errors:
                    values[name] = filled[name]
            missing = [name for name in _required_fields(schema) if name not in values]
    return values, missing, errors


def clear_tool_cache() -> None:
    _CACHE.clear()


def _cache_key(host: Any, module_id: str) -> tuple[int, str]:
    return (id(host), module_id)


def _schema_requires_args(schema: Any) -> bool:
    if not isinstance(schema, dict):
        return False
    required = schema.get("required")
    return isinstance(required, list) and bool(required)


def discover_tools_detail(
    host: Any, module_id: str, *, now: float | None = None
) -> DiscoveryResult:
    """Discover tools and report why discovery failed (cached 5 minutes)."""

    key = _cache_key(host, module_id)
    current = time.monotonic() if now is None else now
    cached = _CACHE.get(key)
    if cached is not None and current - cached[0] < DISCOVERY_TTL_S:
        return cached[1]

    client = None
    try:
        client = host.get_client(module_id)
    except Exception:  # noqa: BLE001 - discovery is fail-soft
        client = None
    if client is None:
        # Do not cache "not connected": the host may lazily connect on the
        # very next call_tool(), and the route summary must see that.
        return DiscoveryResult(reason=f"{module_id} is not connected")

    try:
        response = client.request("tools/list", {}, timeout=DISCOVERY_TIMEOUT_S)
    except Exception as exc:  # noqa: BLE001 - discovery is fail-soft
        result = DiscoveryResult(
            reason=f"tools/list failed: {type(exc).__name__}: {exc}"[:300]
        )
        _CACHE[key] = (current, result)
        return result

    raw_tools = response.get("tools") if isinstance(response, dict) else None
    if not isinstance(raw_tools, list):
        result = DiscoveryResult(reason="tools/list returned no tools list")
        _CACHE[key] = (current, result)
        return result

    all_tools: list[ToolInfo] = []
    for item in raw_tools:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str) or not name:
            continue
        schema = item.get("inputSchema")
        if not isinstance(schema, dict):
            schema = {}
        description = item.get("description")
        all_tools.append(
            ToolInfo(
                name=name,
                description=description if isinstance(description, str) else "",
                input_schema=schema,
                requires_args=_schema_requires_args(schema),
            )
        )

    result = DiscoveryResult(
        tools=[tool for tool in all_tools if not tool.requires_args],
        all_tools=all_tools,
    )
    _CACHE[key] = (current, result)
    return result


def discover_tools(host: Any, module_id: str) -> list[dict[str, Any]]:
    """Return only safe (zero-argument) tools; [] if discovery fails."""

    return [tool.as_dict() for tool in discover_tools_detail(host, module_id).tools]


def detect_department(brief: str, classifier: Classifier | None = None) -> str | None:
    """Hybrid intent: keyword fast-path first, the model resolves ambiguity.

    A decisive keyword match never spends a provider call. When no keyword
    matches, the classifier may pick a department; its answer is only used
    when it is one of the known departments.
    """

    text = str(brief or "")
    lowered = text.lower()
    for module_id in _DEPARTMENT_ORDER:
        if any(keyword.lower() in lowered for keyword in DEPT_KEYWORDS[module_id]):
            return module_id
    if classifier is not None:
        try:
            choice = classifier(text, _DEPARTMENT_ORDER)
        except Exception:  # noqa: BLE001 - a classifier must never break routing
            choice = None
        if isinstance(choice, str) and choice in _DEPARTMENT_ORDER:
            return choice
    return None


def _error(code: str, message: str, hint: str) -> dict[str, str]:
    return {"code": code, "message": message[:300], "hint": hint[:300]}


def _module_view(
    modules: list[dict[str, Any]], module_id: str
) -> dict[str, Any] | None:
    for module in modules or []:
        if isinstance(module, dict) and module.get("id") == module_id:
            return module
    return None


def _choose_tool(
    brief: str, module_id: str, discovery: DiscoveryResult
) -> ToolInfo | None:
    """Pick one tool: an explicitly named tool wins, then the safe allowlist."""

    lowered = str(brief or "").lower()
    for tool in discovery.all_tools:
        if tool.name.lower() in lowered:
            return tool
    safe_names = {tool.name for tool in discovery.tools}
    for tool_name in DEPT_ALLOWLIST[module_id]:
        if tool_name in safe_names:
            return next(tool for tool in discovery.all_tools if tool.name == tool_name)
    for tool_name in DEPT_ALLOWLIST[module_id]:
        tool = next(
            (item for item in discovery.all_tools if item.name == tool_name), None
        )
        if tool is not None:
            return tool
    return None


def route_department(
    brief: str,
    modules: list[dict[str, Any]],
    host: Any,
    *,
    classifier: Classifier | None = None,
    extractor: Extractor | None = None,
    submitted_args: Any = None,
    requested_tool: str | None = None,
    module_id: str | None = None,
) -> DepartmentDecision | None:
    """Choose a department/tool; collect arguments; None means no department.

    A tool that needs arguments is returned with ``args_request`` instead of
    being called with guessed values. ``submitted_args`` (form values) win over
    the ``extractor`` (model), and both are validated against the tool schema.
    ``requested_tool`` pins the tool the form was rendered for. ``module_id``
    skips detection when the caller already matched a department (for example
    after enabling a disabled module) so a classifier is never asked twice.
    """

    module_id = module_id or detect_department(brief, classifier)
    if module_id is None:
        return None

    module = _module_view(modules, module_id)
    if module is None:
        # A keyword or classifier may name a department this install does not
        # carry (the default registry has no "sales", yet "pipeline" matches
        # it). Never route to a module that cannot be opened: report no
        # department so the caller falls through to its content/default path.
        return None
    if not module.get("enabled"):
        return DepartmentDecision(
            module_id=module_id,
            reason=f"department {module_id} is disabled",
            error=_error(
                "DEPARTMENT_DISABLED",
                f"{module_id} is disabled",
                f"ไปที่ Modules (MCP) → เปิด {module_id} แล้วลองใหม่",
            ),
        )

    discovery = discover_tools_detail(host, module_id)
    if discovery.reason == f"{module_id} is not connected":
        # Lazy connect: the host's call_tool() starts the module on first use.
        # The stable allowlist is already zero-argument, so no args are guessed.
        lowered = str(brief or "").lower()
        tool_name = next(
            (name for name in DEPT_ALLOWLIST[module_id] if name.lower() in lowered),
            DEPT_ALLOWLIST[module_id][0],
        )
        return DepartmentDecision(
            module_id=module_id,
            tool_name=tool_name,
            reason=(
                f"Department route: {module_id} → {tool_name} "
                "(lazy connect on first call)"
            ),
        )
    if discovery.reason is not None:
        return DepartmentDecision(
            module_id=module_id,
            reason=(f"department {module_id} tools unavailable: {discovery.reason}"),
        )

    tool = None
    if requested_tool:
        tool = next(
            (item for item in discovery.all_tools if item.name == requested_tool),
            None,
        )
    if tool is None:
        tool = _choose_tool(brief, module_id, discovery)
    if tool is None:
        return DepartmentDecision(
            module_id=module_id,
            reason=f"department {module_id} has no safe allowlisted tool",
        )
    if not tool.requires_args:
        return DepartmentDecision(
            module_id=module_id,
            tool_name=tool.name,
            reason=f"Department route: {module_id} → {tool.name} (zero-argument allowlist)",
        )

    values, missing, errors = collect_arguments(
        brief,
        tool.name,
        tool.input_schema,
        submitted=submitted_args,
        extractor=extractor,
    )
    if missing or errors:
        return DepartmentDecision(
            module_id=module_id,
            tool_name=tool.name,
            args=values,
            reason=f"department {module_id} tool {tool.name} needs arguments",
            args_request={
                "module": module_id,
                "tool": tool.name,
                "schema": tool.input_schema,
                "fields": form_fields(tool.input_schema),
                "values": values,
                "missing": missing,
                "errors": errors,
            },
        )
    return DepartmentDecision(
        module_id=module_id,
        tool_name=tool.name,
        args=values,
        reason=f"Department route: {module_id} → {tool.name} (arguments collected)",
    )


def available_route_summary(host: Any, modules: list[dict[str, Any]]) -> str:
    """Render the routes that are actually runnable right now (for the prompt)."""

    lines: list[str] = []
    for module_id in _DEPARTMENT_ORDER:
        module = _module_view(modules, module_id)
        if not module or not module.get("enabled"):
            continue
        if module.get("observation") == "connected":
            discovery = discover_tools_detail(host, module_id)
            if discovery.reason is not None:
                continue
            safe_names = {tool.name for tool in discovery.tools}
            names = [name for name in DEPT_ALLOWLIST[module_id] if name in safe_names]
        else:
            # Enabled but not connected yet: the allowlist is zero-arg and the
            # host will connect lazily when the tool is called.
            names = list(DEPT_ALLOWLIST[module_id])
        if names:
            lines.append(f"{module_id} → {', '.join(names)}")

    content = _module_view(modules, "content-creator")
    if content and content.get("enabled"):
        lines.append("content-creator → create_content_draft")

    return " · ".join(lines) or "content-creator → create_content_draft"


def tool_output_text(result: Any) -> str:
    """Convert an MCP tool result to readable text; empty string means no output."""

    payload: Any = result
    if isinstance(result, dict):
        inner = result.get("result")
        if isinstance(inner, str):
            try:
                payload = json.loads(inner)
            except json.JSONDecodeError:
                return inner.strip()
        else:
            payload = result

    if isinstance(payload, (dict, list)):
        text = json.dumps(payload, ensure_ascii=False, indent=2)
    else:
        text = "" if payload is None else str(payload)
    return text.strip()


def write_department_artifact(
    brief: str,
    module_id: str,
    tool_name: str,
    output: str,
    *,
    task_id: str,
    at: str | None = None,
    root: Path | None = None,
) -> dict[str, Any]:
    """Write the department result markdown and return path/sha256/bytes."""

    text = str(output or "").strip()
    if not text:
        raise ValueError("department tool returned no output")
    timestamp = at or datetime.now(timezone.utc).isoformat()
    base = Path(root) if root is not None else paths.central_bus_dir() / "content"
    base.mkdir(parents=True, exist_ok=True)
    path = base / f"{module_id}-{task_id}.md"
    document = (
        f"# {brief.strip()}\n\n"
        f"> module: {module_id} · tool: {tool_name} · at: {timestamp}\n\n"
        f"## ผลลัพธ์\n{text}\n"
    )
    path.write_text(document, encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "path": str(path),
        "sha256": digest,
        "bytes": path.stat().st_size,
    }


__all__ = [
    "DEPT_ALLOWLIST",
    "DEPT_KEYWORDS",
    "DEPT_TOOL_TIMEOUTS",
    "DEPT_TOOL_TIMEOUT_S",
    "DepartmentDecision",
    "DiscoveryResult",
    "ToolInfo",
    "available_route_summary",
    "clear_tool_cache",
    "collect_arguments",
    "department_tool_timeout",
    "detect_department",
    "discover_tools",
    "discover_tools_detail",
    "form_fields",
    "route_department",
    "tool_output_text",
    "validate_arguments",
    "write_department_artifact",
]
