"""FastAPI application for the local SoloCorp App shell (Phase 1).

Pages: CEO chat (placeholder), Modules, Task history, Settings.
Mutations: enable/disable a module, health check, save provider settings.

Everything here is server-rendered with Jinja and shipped with two small
static files; there is no SPA build step (design note §7). All mutations are
POST + redirect + GET, so a reload never re-submits a toggle.
"""

from __future__ import annotations

import asyncio
import hashlib
import re
import time
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

from fastapi import APIRouter, Depends, FastAPI, Request, status
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from axis_mcp import paths
from axis_mcp.module_registry import CORE_MODULE_IDS, is_core_module

from . import APP_VERSION
from .automations import (
    ACTIVE as AUTOMATION_ACTIVE,
    AutomationError,
    AutomationRunner,
    AutomationStore,
    build_record_input,
    compute_next_due,
    due_at,
    list_with_views,
    now_utc,
    parse_iso,
    run_forever as automations_run_forever,
    to_iso,
)
from .catalog import (
    entries_from_runtime,
    filter_entries,
    get_entry,
    job_options,
    recommended_entries,
)
from .ceo_loop import redact_brief_for_api
from .conversations import ConversationStore, participant_of
from .cost import estimate_from_store, estimate_tokens
from .i18n import (
    LANG_COOKIE,
    LOCALES,
    LOCALE_LABELS,
    locale_from_request,
    normalize_locale,
    strings_for,
)
from .live import live_status, queue_depths
from .provider import PROVIDER_PRESETS, ProviderError
from .runtime import AppRuntime, UnknownModuleError
from .live_events import router as live_events_router
from .security import (
    CSRF_COOKIE,
    DEFAULT_HEADERS,
    check_origin,
    host_is_loopback,
    new_csrf_token,
    require_csrf,
)
from .auth import TokenStore, auth_router
from .pairing import pairing_router, DeviceStore, reset_default_device_store
from .device import device_router
from .files import file_router, FileStore
from .network import network_info
from .cert import CertManager, cert_router

PACKAGE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = PACKAGE_DIR / "templates"
STATIC_DIR = PACKAGE_DIR / "static"

MODULE_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def _endpoint_preview(provider: str, base_url: str) -> str | None:
    """Best-effort "where will this call go" for the Settings form."""

    from .llm import preview_endpoint

    try:
        return preview_endpoint(
            (provider or "").strip().lower(), (base_url or "").strip() or None
        )
    except Exception:  # noqa: BLE001 - a preview must not break the page
        return None


NAV_ITEMS = (
    {"key": "home", "href": "/", "label": "Home"},
    {"key": "modules", "href": "/modules", "label": "Modules", "mobile_label": "MCP"},
    {
        "key": "catalog",
        "href": "/catalog",
        "label": "MCP Catalog",
        "mobile_label": "ตลาด",
    },
    {"key": "tasks", "href": "/tasks", "label": "Task History", "mobile_label": "งาน"},
    {"key": "automations", "href": "/automations", "label": "Automations"},
    {"key": "live", "href": "/live", "label": "Live"},
    {
        "key": "settings",
        "href": "/settings",
        "label": "Settings",
        "mobile_label": "ตั้งค่า",
    },
)

#: M1 (AXIS-HOME-DESIGN-v1 §1): the four bottom tabs, selected from NAV_ITEMS so
#: hrefs/labels have one source. ``mobile_label`` shortens a label for mobile.
MOBILE_TAB_KEYS = ("home", "modules", "tasks", "settings")
MOBILE_TABS = tuple(item for item in NAV_ITEMS if item["key"] in MOBILE_TAB_KEYS)

#: Breadcrumb label per page (sidebar/topbar shell, mockup wording).
PAGE_LABELS: dict[str, str] = {
    "home": "หน้าแรก",
    "modules": "MCP",
    "catalog": "ตลาด MCP",
    "tasks": "งาน",
    "automations": "ออโตเมชั่น",
    "live": "Live",
    "settings": "ตั้งค่า",
}

#: Sidebar navigation — flat feature links (P2), each a real full page. Labels
#: follow the mockup wording; order is the Owner-approved feature order.
#: Home is deliberately absent: the Home page and New chat are the same place,
#: and old rooms stay reachable from history or New chat. It stays in
#: ``NAV_ITEMS`` above because ``MOBILE_TABS`` is sourced from the same tuple.
#: Settings is deliberately absent here too: its single link lives at the
#: bottom of the sidebar (``.settings-row`` in ``_sidebar.html``).
SIDEBAR_LABELS: dict[str, str] = {
    "modules": "MCP tools",
    "catalog": "ตลาด MCP",
    "tasks": "งาน",
    "automations": "ออโตเมชั่น",
    "live": "Live",
}
#: Sidebar destination overrides. The MCP entry opens the hub's tools section
#: (the anchor the old standalone ``MCP tools`` button used); ``NAV_ITEMS``
#: keeps ``/modules`` so the mobile tab bar is unchanged.
SIDEBAR_HREFS: dict[str, str] = {"modules": "/modules#tools"}
SIDEBAR_ITEMS = tuple(
    {
        **item,
        "href": SIDEBAR_HREFS.get(item["key"], item["href"]),
        "label": SIDEBAR_LABELS[item["key"]],
    }
    for item in NAV_ITEMS
    if item["key"] in SIDEBAR_LABELS
)

# Fixed notice vocabulary: query strings never inject free text into a page.
NOTICES: dict[str, dict[str, str]] = {
    "module-enabled": {
        "kind": "ok",
        "text": "Module enabled — the app is starting its process now.",
    },
    "module-disabled": {
        "kind": "ok",
        "text": "Module disabled — the connection was closed and the config updated.",
    },
    "module-checked": {
        "kind": "ok",
        "text": "Health check finished — see the module status below.",
    },
    "module-locked": {
        "kind": "warn",
        "text": (
            "Module locked — the AXIS default modules (Core MCP, Central Bus, "
            "CTO) are always enabled and cannot be turned off."
        ),
    },
    "module-unknown": {
        "kind": "error",
        "text": "That module is not declared in the registry config.",
    },
    "module-failed": {
        "kind": "error",
        "text": "The module could not be changed — see the status detail below.",
    },
    "provider-saved": {
        "kind": "ok",
        "text": "Provider settings saved. The credential is stored outside git.",
    },
    "provider-cleared": {
        "kind": "ok",
        "text": "Stored credential removed from the local credentials file.",
    },
    "provider-nothing": {
        "kind": "ok",
        "text": "No stored credential to remove — nothing changed.",
    },
    "provider-error": {
        "kind": "error",
        "text": "Provider settings were not saved — see the errors on the form.",
    },
}

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
# F07: presets are rendered server-side; the (CSP-safe) static JS only
# copies a preset's data-base-url into the input.
templates.env.globals["provider_presets"] = PROVIDER_PRESETS


def _short_ts(value: Any) -> str:
    """Render an ISO timestamp without the microseconds, or a dash."""

    if not isinstance(value, str) or not value:
        return "—"
    return value[:19].replace("T", " ")


templates.env.filters["short_ts"] = _short_ts


def _local_ts(value: Any) -> str:
    """Render an ISO timestamp in the operator's local time, or a dash."""

    if not isinstance(value, str) or not value:
        return "—"
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return value[:19].replace("T", " ")
    if parsed.tzinfo is None:
        return value[:19].replace("T", " ")
    return parsed.astimezone().strftime("%Y-%m-%d %H:%M")


templates.env.filters["local_ts"] = _local_ts


class LoopbackBoundary(BaseHTTPMiddleware):
    """Refuse non-loopback ``Host`` values and cross-site origins.

    Runs outside the router so a DNS-rebinding request is rejected before any
    handler touches the registry. The CSRF token is enforced separately as a
    per-route dependency (``require_csrf``).
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if not host_is_loopback(request.headers.get("host")):
            return JSONResponse(
                {
                    "detail": (
                        "SoloCorp App only answers loopback Host headers "
                        "(127.0.0.1, localhost, ::1)."
                    )
                },
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        try:
            check_origin(request)
        except Exception:  # noqa: BLE001 - converted to an explicit 403 below
            return JSONResponse(
                {"detail": "cross-origin request refused"},
                status_code=status.HTTP_403_FORBIDDEN,
            )

        # Issue the token before the handler renders, so the first page load
        # already carries a usable hidden field (the cookie is only stored by
        # the browser once this response returns).
        existing_token = request.cookies.get(CSRF_COOKIE)
        token = existing_token or new_csrf_token()
        request.state.csrf_token = token

        response = await call_next(request)
        for name, value in DEFAULT_HEADERS.items():
            response.headers.setdefault(name, value)
        if existing_token != token:
            response.set_cookie(
                CSRF_COOKIE,
                token,
                httponly=True,
                samesite="strict",
                path="/",
            )
        return response


def create_app(
    runtime: AppRuntime | None = None,
    *,
    install_lifespan: bool = True,
    static_dir: Path | None = None,
) -> FastAPI:
    """Build the app. The app owns the runtime it is given.

    ``install_lifespan=False`` is for tests that drive the runtime themselves;
    the default lifespan starts the health poller and closes every module
    connection on shutdown.
    """

    app_runtime = runtime or AppRuntime()
    if not hasattr(app_runtime, "conversations"):
        app_runtime.conversations = ConversationStore()
    # Automations follow the same attach pattern as conversations: the store
    # and runner live on the runtime so pages, API routes and tests share one.
    if not hasattr(app_runtime, "automations"):
        app_runtime.automations = AutomationStore()
    if not hasattr(app_runtime, "automation_runner"):
        app_runtime.automation_runner = AutomationRunner(
            app_runtime.automations, app_runtime.run_ceo_turn
        )
    if not hasattr(app_runtime, "auth_store"):
        app_runtime.auth_store = TokenStore()
    if not hasattr(app_runtime, "device_store"):
        app_runtime.device_store = DeviceStore()
    if not hasattr(app_runtime, "file_store"):
        app_runtime.file_store = FileStore()
    if not hasattr(app_runtime, "cert_manager"):
        app_runtime.cert_manager = CertManager()

    lifespan = None
    if install_lifespan:

        @asynccontextmanager
        async def lifespan(_app: FastAPI):
            app_runtime.start()
            automation_stop = asyncio.Event()
            automation_loop = asyncio.create_task(
                automations_run_forever(
                    app_runtime.automation_runner, stop_event=automation_stop
                )
            )
            try:
                yield
            finally:
                automation_stop.set()
                automation_loop.cancel()
                with suppress(asyncio.CancelledError):
                    await automation_loop
                app_runtime.close()

    app = FastAPI(
        title="SoloCorp App",
        version=APP_VERSION,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.state.runtime = app_runtime
    app.add_middleware(LoopbackBoundary)
    app.mount(
        "/static",
        StaticFiles(directory=str(static_dir or STATIC_DIR)),
        name="static",
    )

    _register_routes(app, app_runtime, static_dir or STATIC_DIR)
    app.include_router(auth_router)
    app.include_router(pairing_router)
    app.include_router(device_router)
    app.include_router(file_router)
    app.include_router(cert_router)
    return app


def _base_context(request: Request, active_page: str) -> dict[str, Any]:
    runtime = getattr(request.app.state, "runtime", None)
    locale = locale_from_request(request)
    shell = _shell_context(runtime, locale)
    strings = strings_for(locale)
    crumb_key = f"crumb_{active_page}"
    if crumb_key in strings:
        shell["page_label"] = strings[crumb_key]
    elif active_page == "settings":
        shell["page_label"] = strings["nav_settings"]
    else:
        shell["page_label"] = PAGE_LABELS.get(active_page, "AXIS")
    return {
        "request": request,
        "active_page": active_page,
        "nav": NAV_ITEMS,
        "sidebar_nav": SIDEBAR_ITEMS,
        "mobile_tabs": MOBILE_TABS,
        "mobile_status": {
            "tone": shell["status_tone"],
            "label": shell["status_label"],
        },
        "shell": shell,
        "panel_enabled": False,
        # ``panel_enabled`` only means "this page renders a right panel";
        # ``panel_open`` is the initial open state and defaults closed.
        # The panel opens on load only via the one-time ``?panel=result``
        # signal (see ``_turn_has_visible_artifact``), never from an old
        # latest task/artifact already present on the page.
        "panel_open": False,
        # Room-bound panel state; the index route replaces it with the real
        # tasks of the open room. Empty elsewhere so the template stays safe.
        "panel": {
            "tasks": [],
            "selected": "",
            "requested": None,
            "requested_valid": False,
        },
        "app_version": APP_VERSION,
        "locale": locale,
        "strings": strings_for(locale),
        "csrf_token": getattr(request.state, "csrf_token", "")
        or request.cookies.get(CSRF_COOKIE, ""),
    }


def _notice(request: Request) -> dict[str, str] | None:
    code = request.query_params.get("notice", "")
    if code == "language-saved":
        # Localized with the just-saved preference (the cookie now carries it).
        text = strings_for(locale_from_request(request))["language_saved"]
        return {"kind": "ok", "text": text}
    return NOTICES.get(code)


def _automation_items(runtime: AppRuntime, locale: str = "th") -> list[dict[str, Any]]:
    """Rule views plus the effective next-run time (a retry wins)."""

    items = list_with_views(runtime.automations, locale)
    for item in items:
        due = due_at(item)
        item["due_at"] = to_iso(due) if due else None
    return items


async def _automation_payload(request: Request) -> tuple[dict[str, Any], bool]:
    """Read a create request as JSON (API) or a form (page); no free text echoes."""

    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            data = await request.json()
        except Exception:  # noqa: BLE001 - malformed JSON is a 400 downstream
            data = None
        return (data if isinstance(data, dict) else {}), True
    form = await request.form()
    return (
        {
            key: value
            for key, value in form.items()
            if isinstance(key, str) and isinstance(value, str)
        },
        False,
    )


def _task_view(task: dict[str, Any]) -> dict[str, Any]:
    task_id = str(task.get("task_id") or "")
    kind = str(
        task.get("task_type") or task.get("module") or task.get("dept") or "task"
    )
    when = str(task.get("completed_at") or task.get("created_at") or "")
    return {
        "task_id": task_id,
        "label": f"{kind} · {task_id[-6:]}" if task_id else kind,
        "status": str(task.get("status") or "unknown"),
        "when": when,
        "result_ref": task.get("result_ref"),
        "artifact_refs": list(task.get("artifact_refs") or []),
        "error_detail": task.get("error_detail"),
    }


MCP_CARD_LABEL = "MCP พร้อมใช้งาน"


def _mcp_card(
    modules: list[dict[str, Any]] | None = None,
    *,
    counts: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Single source for the sidebar/mobile MCP card.

    ``m`` is the number of enabled modules; ``n`` is the number of connected
    modules (runtime health) clamped so ``n <= m`` always. Names are the
    connected modules, capped at four; when ``n == 0`` the card shows its
    fallback and no names (including the ``m == 0`` case).
    ``counts`` exists only for legacy callers that have no module list.
    """

    if modules is not None:
        total = sum(1 for module in modules if module.get("enabled"))
        connected = [
            module for module in modules if module.get("observation") == "connected"
        ]
        connected_count = min(len(connected), total)
        names = (
            [str(module.get("name") or module.get("id")) for module in connected][:4]
            if connected_count
            else []
        )
    elif counts is not None:
        total = int(counts.get("enabled", counts.get("total", 0)) or 0)
        connected_count = min(int(counts.get("connected", 0) or 0), total)
        names = []
    else:
        total = connected_count = 0
        names = []

    return {
        "label": MCP_CARD_LABEL,
        "count": f"{connected_count}/{total}",
        "connected": connected_count,
        "enabled": total,
        "names": names,
        "tone": "ok" if connected_count > 0 else "warn",
    }


def _status_copy(
    registry: dict[str, Any],
    counts: dict[str, int],
    provider_state: str,
    locale: str = "th",
) -> tuple[str, str, str]:
    """One status vocabulary for the desktop home topbar and mobile header.

    Returns ``(tone, label, mcp_label)``; every surface reads the same values so
    the mobile header cannot drift from the desktop pill.
    """

    s = strings_for(locale)
    if not registry.get("valid"):
        tone, label = "bad", s["status_registry_error"]
    elif counts["error"]:
        tone, label = "warn", s["status_mcp_error"].format(count=counts["error"])
    elif provider_state != "configured":
        tone, label = "warn", s["status_no_provider"]
    elif counts["connected"] == 0:
        tone, label = "warn", s["status_no_mcp"]
    else:
        tone, label = "ok", s["status_ready"]

    if not registry.get("valid") or counts["error"]:
        mcp_label = s["mcp_problem"]
    elif counts["connected"] == 0:
        mcp_label = s["mcp_not_ready"]
    else:
        mcp_label = s["mcp_ready"]
    return tone, label, mcp_label


def _mobile_status(runtime: AppRuntime | None, locale: str = "th") -> dict[str, str]:
    """Status pill for the mobile header (shared logic; fail-open)."""

    if runtime is None:
        return {"tone": "warn", "label": "—"}
    try:
        counts = runtime.counts()
        provider_state = str(runtime.provider.status().get("state") or "unknown")
        tone, label, _ = _status_copy(
            runtime.registry_health(), counts, provider_state, locale
        )
        return {"tone": tone, "label": label}
    except Exception:  # noqa: BLE001 - a header must never break a page
        return {"tone": "warn", "label": "—"}


def _summary_cards(
    runtime: AppRuntime,
    mcp: dict[str, Any] | None = None,
    locale: str = "th",
) -> list[dict[str, str]]:
    """M2 summary cards. Each source is read independently and fails to ``—``.

    * CEO: รอตรวจ = tasks whose stored status is exactly ``pending`` (the
      app-level queue before execution; there is no review workflow yet).
    * MCP = connected / enabled from :func:`_mcp_card` (never a second formula).
    * งานค้าง = total lines across the bus queue files.
    * CI = no in-app data source → always ``—`` (the design allows hiding it;
      we keep the fourth card so the 2×2 grid is stable and honest).
    """

    try:
        tasks = runtime.tasks()
        review_value = str(
            sum(1 for task in tasks if str(task.get("status") or "") == "pending")
        )
    except Exception:  # noqa: BLE001
        review_value = "—"

    if mcp is None:
        try:
            mcp = _mcp_card(runtime.modules())
        except Exception:  # noqa: BLE001 - legacy callers may only expose counts
            try:
                mcp = _mcp_card(counts=runtime.counts())
            except Exception:  # noqa: BLE001
                mcp = None
    mcp_value = str(mcp["count"]) if mcp else "—"

    try:
        queue = queue_depths()
        if str(queue.get("queue_source") or "") == "unavailable":
            queue_value = "—"
        else:
            queue_value = str(int(queue.get("total") or 0))
    except Exception:  # noqa: BLE001
        queue_value = "—"

    strings = strings_for(locale)
    return [
        {"key": "ceo", "label": strings["summary_ceo"], "value": review_value},
        {"key": "mcp", "label": strings["summary_mcp"], "value": mcp_value},
        {"key": "queue", "label": strings["summary_queue"], "value": queue_value},
        {"key": "ci", "label": "CI", "value": "—"},
    ]


def _task_groups(
    tasks: list[dict[str, Any]], locale: str = "th"
) -> list[dict[str, Any]]:
    """Group task views by today / yesterday / last 7 days / older."""

    strings = strings_for(locale)
    today = datetime.now().astimezone().date()
    groups: dict[str, list[dict[str, Any]]] = {}
    for task in tasks[:60]:
        view = _task_view(task)
        try:
            day = datetime.fromisoformat(view["when"]).astimezone().date()
        except (TypeError, ValueError):
            day = None
        if day == today:
            label = strings["group_today"]
        elif day == today - timedelta(days=1):
            label = strings["group_yesterday"]
        elif day is not None and day >= today - timedelta(days=7):
            label = strings["group_last7"]
        else:
            label = strings["group_older"]
        groups.setdefault(label, []).append(view)

    order = (
        strings["group_today"],
        strings["group_yesterday"],
        strings["group_last7"],
        strings["group_older"],
    )
    return [
        {"label": label, "tasks": groups[label][:8]}
        for label in order
        if groups.get(label)
    ]


def _conversation_groups(
    entries: list[dict[str, Any]], locale: str = "th"
) -> list[dict[str, Any]]:
    """Group conversation index entries by today / yesterday / last 7 days."""

    strings = strings_for(locale)
    today = datetime.now().astimezone().date()
    groups: dict[str, list[dict[str, Any]]] = {}
    for entry in entries[:60]:
        try:
            day = (
                datetime.fromisoformat(str(entry.get("updated_at") or ""))
                .astimezone()
                .date()
            )
        except (TypeError, ValueError):
            day = None
        if day == today:
            label = strings["group_today"]
        elif day == today - timedelta(days=1):
            label = strings["group_yesterday"]
        elif day is not None and day >= today - timedelta(days=7):
            label = strings["group_last7"]
        else:
            continue
        groups.setdefault(label, []).append(entry)

    order = (strings["group_today"], strings["group_yesterday"], strings["group_last7"])
    # No per-group cap: the sidebar collapses to the first 7 items and the
    # "show more" toggle reveals the rest (still bounded by entries[:60]).
    return [
        {"label": label, "conversations": groups[label]}
        for label in order
        if groups.get(label)
    ]


CONTEXT_USAGE_KEYS = ("prompt_tokens", "input_tokens", "total_tokens")


def _format_token_count(count: int) -> str:
    """Compact token display for the topbar meter (636000 -> 636k)."""

    if count >= 1000:
        text = f"{count / 1000:.1f}".rstrip("0").rstrip(".")
        return text + "k"
    return str(count)


def _context_meter(
    conversation: dict[str, Any] | None, locale: str = "th"
) -> dict[str, Any] | None:
    """Honest context-size badge for the current room, or None to hide it.

    Real provider usage wins when a stored turn carries it (the usage dict the
    provider client returns); otherwise the only source is the room's own text
    and the badge is a declared estimate (characters / 4), always prefixed with
    "≈". No provider or MCP call is made here, and with no trusted context
    limit in config there is no ring percentage.
    """

    if not isinstance(conversation, dict):
        return None
    turns = conversation.get("turns")
    if not isinstance(turns, list) or not turns:
        return None

    real: int | None = None
    for turn in reversed(turns):
        if not isinstance(turn, dict):
            continue
        usage = turn.get("usage")
        if not isinstance(usage, dict):
            continue
        for key in CONTEXT_USAGE_KEYS:
            value = usage.get(key)
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                real = value
                break
        if real is not None:
            break

    if real is not None:
        return {
            "tokens": real,
            "exact": True,
            "display": _format_token_count(real),
            "tooltip": strings_for(locale)["ctx_real_tooltip"],
        }

    text = "\n".join(
        str(turn.get("text") or "") for turn in turns if isinstance(turn, dict)
    )
    tokens = estimate_tokens(text)
    if tokens <= 0:
        return None
    return {
        "tokens": tokens,
        "exact": False,
        "display": f"≈ {_format_token_count(tokens)}",
        "tooltip": strings_for(locale)["ctx_est_tooltip"],
    }


def _error_text(error: dict[str, Any], *, prefix: str) -> str:
    code = str(error.get("code") or "ERROR")
    message = str(error.get("message") or "").strip()
    hint = str(error.get("hint") or "").strip()
    text = f"{prefix}: {code}"
    if message:
        text += f" — {message}"
    if hint:
        text += f" ({hint})"
    return text


def _assistant_text(turn: dict[str, Any]) -> str:
    """Readable assistant turn, including provider/task failures."""

    provider = turn.get("provider")
    if isinstance(provider, dict):
        text = provider.get("text")
        if isinstance(text, str) and text.strip():
            return text.strip()
        error = provider.get("error")
        if isinstance(error, dict):
            return _error_text(error, prefix="ผู้ช่วยตอบไม่ได้")

    error = turn.get("error")
    if isinstance(error, dict):
        task = turn.get("task") if isinstance(turn.get("task"), dict) else {}
        module = str(task.get("module") or "").upper()
        code = str(error.get("code") or "")
        if code == "DEPARTMENT_DISABLED":
            return (
                f"{module} ยังไม่เปิดใช้งาน — เปิดได้ที่หน้า MCP (/modules); "
                "ยังไม่รองรับการส่งงานจนกว่าจะเปิดใช้งาน (DEPARTMENT_DISABLED)"
            )
        if code == "DEPARTMENT_UNAVAILABLE":
            detail = str(error.get("message") or "").strip()
            return f"{module} ใช้งานไม่ได้ตอนนี้ — {detail} (ตรวจ MCP ที่หน้า MCP (/modules))"
        return _error_text(error, prefix="งานล้มเหลว")

    request = turn.get("args_request")
    if isinstance(request, dict):
        missing = ", ".join(str(name) for name in request.get("missing") or [])
        return (
            f"ต้องใช้ข้อมูลเพิ่มสำหรับ {request.get('tool') or 'tool'}"
            + (f": {missing}" if missing else "")
            + " — กรอกในฟอร์มด้านล่างแล้วส่งอีกครั้ง"
        )

    task = turn.get("task") if isinstance(turn.get("task"), dict) else {}
    status = str(task.get("status") or "")
    if status == "completed":
        return "งานเสร็จแล้ว แต่ไม่มีข้อความตอบกลับจาก provider"
    return "ไม่ได้รับข้อความตอบกลับ"


TEXT_ARTIFACT_SUFFIXES = {
    ".md",
    ".txt",
    ".json",
    ".jsonl",
    ".log",
    ".csv",
    ".tsv",
    ".yaml",
    ".yml",
    ".toml",
    ".xml",
    ".html",
    ".srt",
    ".vtt",
}
ARTIFACT_PREVIEW_BYTES = 200_000


def _task_stages(task: dict[str, Any]) -> list[dict[str, Any]]:
    """Timeline from fields the record actually has. Never invents a stage."""

    stages: list[dict[str, Any]] = []
    if task.get("created_at"):
        stages.append(
            {
                "name": "CEO brief",
                "state": "done",
                "at": task.get("created_at"),
                "detail": str(task.get("task_type") or "task"),
            }
        )
    if task.get("module"):
        stages.append(
            {
                "name": f"route → {task.get('module')}",
                "state": "done",
                "at": task.get("started_at"),
                "detail": str(task.get("route_reason") or ""),
            }
        )
    artifacts = task.get("artifacts") or []
    if artifacts:
        stages.append(
            {
                "name": "artifact verified",
                "state": "done",
                "at": None,
                "detail": f"{len(artifacts)} file(s)",
            }
        )
    provider = task.get("provider")
    if isinstance(provider, dict) and provider:
        stages.append(
            {
                "name": "provider reply",
                "state": str(provider.get("state") or "unknown"),
                "at": None,
                "detail": f"{provider.get('provider') or '—'}/{provider.get('model') or '—'}",
            }
        )
    stages.append(
        {
            "name": str(task.get("status") or "unknown"),
            "state": "failed" if task.get("status") == "failed" else "done",
            "at": task.get("completed_at"),
            "detail": str(task.get("error_detail") or ""),
        }
    )
    return stages


#: One-time redirect signal: ``/?c=<id>&panel=result&task=<task-id>`` asks the
#: thread page to open the right panel (results tab) once for the turn that
#: just ran, bound to that task. The page JS strips the signal from the URL
#: after reading it, so a reload or a later visit to the same room never
#: re-opens from an old artifact.
PANEL_RESULT_PARAM = "panel"
PANEL_RESULT_VALUE = "result"
#: The task the panel should show. Validated against the room's own turns on
#: the server before it can open anything.
PANEL_TASK_PARAM = "task"
TASK_ID_PATTERN = re.compile(r"^task-[a-f0-9]{12}$")


def _panel_open_from_request(request: Request) -> bool:
    return request.query_params.get(PANEL_RESULT_PARAM) == PANEL_RESULT_VALUE


def _panel_requested_task(request: Request) -> str | None:
    """Raw ``?task=`` value, or None when the parameter is absent.

    Kept raw (not normalised away) so the caller can tell "no task asked for"
    (legacy ``?panel=result`` signal) from "a task was asked for but is not
    this room's" (must not open anything).
    """

    if PANEL_TASK_PARAM not in request.query_params:
        return None
    return (request.query_params.get(PANEL_TASK_PARAM) or "").strip()


def _room_task_ids(conversation: dict[str, Any] | None) -> list[str]:
    """Task ids linked to this room's turns, newest first (deduplicated).

    The conversation is the only source of room membership: a task id that is
    not on one of its turns is never shown in this room, even when the task
    record exists in the global tracker.
    """

    if not isinstance(conversation, dict):
        return []
    seen: set[str] = set()
    ordered: list[str] = []
    for turn in conversation.get("turns") or []:
        if not isinstance(turn, dict):
            continue
        task_id = str(turn.get("task_id") or "")
        if task_id and task_id not in seen and TASK_ID_PATTERN.fullmatch(task_id):
            seen.add(task_id)
            ordered.append(task_id)
    return list(reversed(ordered))


def _module_metadata(modules: list[dict[str, Any]] | None) -> dict[str, dict[str, str]]:
    """id → {name, description} straight from the registry view."""

    meta: dict[str, dict[str, str]] = {}
    for module in modules or []:
        if not isinstance(module, dict):
            continue
        module_id = str(module.get("id") or "")
        if not module_id:
            continue
        meta[module_id] = {
            "name": str(module.get("name") or module_id),
            "description": str(module.get("description") or ""),
        }
    return meta


#: The panel header is one 52px row: the department identity and a short
#: description. Registry display names carry a subtitle after an em dash
#: ("CTO — Architect + Engineering + QA") and descriptions can be a full
#: sentence, so both are trimmed before they reach the header.
PANEL_HEAD_DESC_MAX = 90


def _module_head_name(name: Any) -> str:
    """Department identity from a registry display name ("CTO — …" → "CTO")."""

    text = str(name or "").strip()
    if " — " in text:
        return text.split(" — ", 1)[0].strip() or text
    return text


def _short_description(value: Any, limit: int = PANEL_HEAD_DESC_MAX) -> str:
    """One-line description trimmed at a word boundary for the panel header."""

    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0] or text[: limit - 1]
    return cut.rstrip(" ,;:") + "…"


STATUS_TONES = {
    "completed": "ok",
    "failed": "bad",
    "running": "warn",
    "pending": "warn",
    "routed": "warn",
}


def _artifact_entries(task: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Artifacts of a task record, each with its real viewer URL when possible.

    The viewer route indexes into the task's ``artifacts`` list, so a URL is
    only emitted for entries that came from that list. Legacy ``artifact_refs``
    (no file detail on disk) are listed by name without a link.
    """

    if not isinstance(task, dict):
        return []
    task_id = str(task.get("task_id") or "")
    entries: list[dict[str, Any]] = []
    for index, artifact in enumerate(task.get("artifacts") or []):
        if not isinstance(artifact, dict):
            continue
        path = str(artifact.get("path") or "")
        if not path:
            continue
        entries.append(
            {
                "index": index,
                "path": path,
                "name": Path(path).name or path,
                "sha256": str(artifact.get("sha256") or ""),
                "bytes": artifact.get("bytes"),
                "url": f"/tasks/artifact/{task_id}/{index}",
            }
        )
    if entries:
        return entries
    for ref in task.get("artifact_refs") or []:
        path = str(ref or "")
        if not path:
            continue
        entries.append(
            {
                "index": None,
                "path": path,
                "name": Path(path).name or path,
                "sha256": "",
                "bytes": None,
                "url": "",
            }
        )
    return entries


def _snapshot_artifact_entries(snapshot: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Artifacts from a stored turn card when the task record is gone."""

    if not isinstance(snapshot, dict):
        return []
    entries: list[dict[str, Any]] = []
    for artifact in snapshot.get("artifacts") or []:
        if not isinstance(artifact, dict):
            continue
        path = str(artifact.get("path") or "")
        if not path:
            continue
        entries.append(
            {
                "index": None,
                "path": path,
                "name": str(artifact.get("name") or Path(path).name or path),
                "sha256": str(artifact.get("sha256") or ""),
                "bytes": artifact.get("bytes"),
                "url": "",
            }
        )
    return entries


def _panel_task_view(
    task_id: str,
    record: dict[str, Any] | None,
    snapshot: dict[str, Any] | None,
    module_meta: dict[str, dict[str, str]],
    *,
    selected: bool,
) -> dict[str, Any]:
    """One task as the panel needs it: real fields only, nothing invented."""

    record = record if isinstance(record, dict) else {}
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    module = str(record.get("module") or snapshot.get("module") or "")
    meta = module_meta.get(module) or {}
    module_name = meta.get("name") or (module.upper() if module else "Task")
    status = str(record.get("status") or snapshot.get("status") or "unknown")
    when = str(
        record.get("completed_at")
        or record.get("created_at")
        or snapshot.get("completed_at")
        or ""
    )
    artifacts = (
        _artifact_entries(record) if record else _snapshot_artifact_entries(snapshot)
    )
    if record:
        stages = _task_stages(record)
    else:
        stages = [
            {
                "name": str(snapshot.get("task_type") or "task"),
                "state": "done" if snapshot else "unknown",
                "at": snapshot.get("completed_at"),
                "detail": "record not found in tracker",
            },
            {
                "name": status,
                "state": "failed" if status == "failed" else "done",
                "at": snapshot.get("completed_at"),
                "detail": "",
            },
        ]
    return {
        "task_id": task_id,
        "short_id": task_id[-6:],
        "module": module,
        "module_name": module_name,
        "module_head": _module_head_name(module_name),
        "module_description": meta.get("description") or "",
        "module_desc_short": _short_description(meta.get("description") or ""),
        "tool": str(snapshot.get("tool") or ""),
        "status": status,
        "tone": STATUS_TONES.get(status, "warn"),
        "when": when,
        "stages": stages,
        "artifacts": artifacts,
        "error_detail": str(record.get("error_detail") or ""),
        "selected": selected,
    }


def _panel_context(
    runtime: AppRuntime,
    conversation: dict[str, Any] | None,
    request: Request,
) -> dict[str, Any]:
    """The right panel bound to this room's tasks (fail-open on every source)."""

    room_ids = _room_task_ids(conversation)
    records: dict[str, dict[str, Any]] = {}
    snapshots: dict[str, dict[str, Any]] = {}
    modules: list[dict[str, Any]] = []
    try:
        for task in runtime.tasks():
            task_id = str(task.get("task_id") or "")
            if task_id:
                records[task_id] = task
    except Exception:  # noqa: BLE001 - panel must never break a page
        pass
    if isinstance(conversation, dict):
        for turn in conversation.get("turns") or []:
            if not isinstance(turn, dict):
                continue
            task_id = str(turn.get("task_id") or "")
            if task_id and isinstance(turn.get("task"), dict):
                snapshots[task_id] = turn["task"]
    try:
        modules = runtime.modules()
    except Exception:  # noqa: BLE001
        modules = []

    requested = _panel_requested_task(request)
    requested_valid = requested is not None and requested in room_ids
    selected = requested if requested_valid else (room_ids[0] if room_ids else "")
    meta = _module_metadata(modules)
    views = [
        _panel_task_view(
            task_id,
            records.get(task_id),
            snapshots.get(task_id),
            meta,
            selected=task_id == selected,
        )
        for task_id in room_ids
    ]
    selected_view = next((view for view in views if view["selected"]), None)
    return {
        "tasks": views,
        "selected": selected,
        "requested": requested,
        "requested_valid": requested_valid,
        # Header of the panel: the real MCP department of the selected task.
        # Empty when the room has no tasks; the template renders that honestly.
        "head": {
            "name": selected_view["module_head"] if selected_view else "",
            "description": selected_view["module_desc_short"] if selected_view else "",
        },
    }


def _panel_signal_open(request: Request, panel: dict[str, Any]) -> bool:
    """Open only on the one-time signal, and only for a task this room owns."""

    if not _panel_open_from_request(request):
        return False
    requested = panel.get("requested")
    return requested is None or bool(panel.get("requested_valid"))


def _turn_has_visible_artifact(turn: dict[str, Any]) -> bool:
    """True only when this turn completed with a real artifact to show.

    Small-talk, CEO quick replies, args-requests and failed turns all
    return False here (no completed task and/or no artifacts), so their
    HTML redirects carry no panel signal and the panel stays closed.
    """

    task = turn.get("task") if isinstance(turn.get("task"), dict) else None
    if not task or str(task.get("status") or "") != "completed":
        return False
    for artifact in turn.get("artifacts") or []:
        if isinstance(artifact, dict) and str(artifact.get("path") or "").strip():
            return True
    return False


def _task_card_meta(turn: dict[str, Any]) -> dict[str, Any] | None:
    """Small, display-only snapshot for the thread task card (B7)."""

    task = turn.get("task") if isinstance(turn.get("task"), dict) else None
    if not task:
        return None
    artifacts: list[dict[str, Any]] = []
    for artifact in turn.get("artifacts") or []:
        if not isinstance(artifact, dict):
            continue
        path = str(artifact.get("path") or "")
        if not path:
            continue
        artifacts.append(
            {
                "path": path,
                "name": Path(path).name or path,
                "sha256": str(artifact.get("sha256") or ""),
                "bytes": artifact.get("bytes"),
            }
        )
    return {
        "module": str(task.get("module") or task.get("dept") or ""),
        "tool": str(turn.get("tool") or ""),
        "status": str(task.get("status") or "unknown"),
        "completed_at": str(task.get("completed_at") or ""),
        "task_type": str(task.get("task_type") or ""),
        "artifacts": artifacts,
    }


def _shell_context(runtime: AppRuntime | None, locale: str = "th") -> dict[str, Any]:
    """Sidebar + topbar data for every page (fail-open).

    The shell must render even when a data source is broken: counts fall to 0,
    history to empty, status to ``—``.
    """

    default = {
        "status_tone": "warn",
        "status_label": "—",
        "mcp_label": MCP_CARD_LABEL,
        "mcp": _mcp_card(),
        "connected_names": [],
        "counts": {"total": 0, "connected": 0, "error": 0},
        "conversation_groups": [],
        "page_label": "AXIS",
    }
    if runtime is None:
        return default
    try:
        counts = runtime.counts()
        provider_state = str(runtime.provider.status().get("state") or "unknown")
        registry = runtime.registry_health()
        tone, label, _ = _status_copy(registry, counts, provider_state, locale)
        modules = runtime.modules()
        mcp = _mcp_card(modules)
        connected_names = mcp["names"]
        mcp_label = mcp["label"]
    except Exception:  # noqa: BLE001 - shell must never break a page
        counts = {"total": 0, "connected": 0, "error": 0}
        tone, label, mcp_label = "warn", "—", MCP_CARD_LABEL
        mcp = _mcp_card()
        connected_names = []
    try:
        store = getattr(runtime, "conversations", None)
        entries = store.list_index() if store is not None else []
        conversation_groups = _conversation_groups(entries, locale)
    except Exception:  # noqa: BLE001 - history must never break a page
        conversation_groups = []
    return {
        "status_tone": tone,
        "status_label": label,
        "mcp_label": mcp_label,
        "mcp": mcp,
        "connected_names": connected_names,
        "counts": counts,
        "conversation_groups": conversation_groups,
        "page_label": "AXIS",
    }


def _home_context(runtime: AppRuntime, locale: str = "th") -> dict[str, Any]:
    modules = runtime.modules()
    counts = runtime.counts()
    provider = runtime.provider.status()
    registry = runtime.registry_health()
    try:
        estimate = estimate_from_store(runtime.provider, "")
    except Exception:  # noqa: BLE001 - the estimate line must never break a page
        estimate = None
    tasks = runtime.tasks()
    tasks = sorted(
        tasks,
        key=lambda task: str(task.get("completed_at") or task.get("created_at") or ""),
        reverse=True,
    )

    task_groups = _task_groups(tasks, locale)

    artifacts: list[dict[str, str]] = []
    seen: set[str] = set()
    for task in tasks[:30]:
        refs = list(task.get("artifact_refs") or [])
        if task.get("result_ref"):
            refs.append(task["result_ref"])
        for ref in refs:
            path = str(ref)
            if path and path not in seen:
                seen.add(path)
                artifacts.append({"path": path, "name": Path(path).name or path})
    artifacts = artifacts[:6]

    mcp = _mcp_card(modules)
    connected_names = mcp["names"]
    provider_state = str(provider.get("state") or "unknown")

    status_tone, status_label, _ = _status_copy(
        registry, counts, provider_state, locale
    )
    mcp_label = mcp["label"]

    latest_task = _task_view(tasks[0]) if tasks else None
    pending_count = sum(
        1
        for task in tasks
        if str(task.get("status") or "") in {"pending", "running", "routed"}
    )
    review_count = sum(
        1 for task in tasks if str(task.get("status") or "") == "pending"
    )
    try:
        queue = queue_depths()
        queue_source = str(queue.get("queue_source") or "unavailable")
        queue_depth: int | None = (
            None if queue_source == "unavailable" else int(queue.get("total") or 0)
        )
    except Exception:  # noqa: BLE001 - the card shows "—" instead
        queue_source, queue_depth = "unavailable", None
    return {
        "modules": modules,
        "counts": counts,
        "provider": provider,
        "registry": registry,
        "estimate": estimate,
        "home": {
            "status_tone": status_tone,
            "status_label": status_label,
            "mcp_label": mcp_label,
            "mcp": mcp,
            "connected_names": connected_names,
            "task_groups": task_groups,
            "latest_task": latest_task,
            "artifacts": artifacts,
            "task_count": len(tasks),
            "pending_count": pending_count,
            "review_count": review_count,
            "queue_depth": queue_depth,
            "queue_source": queue_source,
            "summary_cards": _summary_cards(runtime, mcp, locale),
            "provider_state": provider_state,
            "registry_ok": bool(registry.get("valid")),
        },
    }


def _render(
    request: Request,
    template: str,
    *,
    active_page: str,
    extra: dict[str, Any] | None = None,
    status_code: int = 200,
):
    context = _base_context(request, active_page)
    context["notice"] = _notice(request)
    context.update(extra or {})
    # Every page that renders a room (index, chat error, args request) gets
    # the same honest context badge; non-chat pages have no conversation.
    if "context_meter" not in context:
        context["context_meter"] = _context_meter(
            context.get("conversation"), locale_from_request(request)
        )
    return templates.TemplateResponse(
        request=request,
        name=template,
        context=context,
        status_code=status_code,
    )


def _module_id_or_error(module_id: str) -> str:
    """Reject ids outside the registry's vocabulary before touching any file."""

    if not MODULE_ID_PATTERN.fullmatch(module_id or ""):
        raise UnknownModuleError(module_id)
    return module_id


def _redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url=url, status_code=status.HTTP_303_SEE_OTHER)


def _register_routes(
    app: FastAPI, runtime: AppRuntime, static_root: Path = STATIC_DIR
) -> None:
    reads = APIRouter()
    writes = APIRouter(dependencies=[Depends(require_csrf)])

    # ------------------------------------------------------------- CEO chat

    @reads.get("/favicon.ico", include_in_schema=False)
    def favicon():
        return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")

    @reads.get("/sw.js", include_in_schema=False)
    def service_worker():
        """Service worker at the ROOT so its scope covers the whole app.

        The static mount lives under /static/, and a worker script can only
        control pages at or below its own path — a worker served from
        /static/ could never control /, /modules, … (D1 §5.4, B2-SW).
        ``no-cache`` keeps the browser re-checking this file on update
        checks, so a fixed worker replaces a broken one instead of a stale
        copy running for a day.
        """
        sw_path = static_root / "sw.js"
        if not sw_path.is_file():
            return JSONResponse(
                {"detail": "service worker not installed"}, status_code=404
            )
        return FileResponse(
            sw_path,
            media_type="text/javascript",
            headers={
                "Cache-Control": "no-cache, max-age=0, must-revalidate",
                "Service-Worker-Allowed": "/",
            },
        )

    @reads.get("/", include_in_schema=False)
    def index(request: Request):
        store = getattr(runtime, "conversations", None)
        conversation = None
        conversation_id = (request.query_params.get("c") or "").strip()
        if conversation_id and store is not None:
            conversation = store.get(conversation_id)
        context = _home_context(runtime, locale_from_request(request))
        if conversation:
            last_user = next(
                (
                    turn
                    for turn in reversed(conversation.get("turns") or [])
                    if turn.get("role") == "user"
                ),
                None,
            )
            if last_user:
                try:
                    context["estimate"] = estimate_from_store(
                        runtime.provider, str(last_user.get("text") or "")
                    )
                except Exception:  # noqa: BLE001
                    pass
        context.update(
            {
                "conversation": conversation,
                "active_conversation_id": conversation["id"] if conversation else "",
                "panel_enabled": True,
                "panel": _panel_context(runtime, conversation, request),
            }
        )
        context["panel_open"] = _panel_signal_open(request, context["panel"])
        return _render(
            request,
            "home.html",
            active_page="home",
            extra=context,
        )

    @reads.api_route("/chat", methods=["GET", "HEAD"], include_in_schema=False)
    def chat_page(request: Request):
        """Backward-compatible entry point: chat is the home page now."""

        target = "/"
        if request.url.query:
            target += "?" + request.url.query
        return RedirectResponse(url=target, status_code=302)

    def _brief_drafts() -> dict[str, dict[str, Any]]:
        drafts = getattr(runtime, "brief_confirmations", None)
        if drafts is None:
            drafts = {}
            runtime.brief_confirmations = drafts
        return drafts

    def _brief_conversation(conversation_id: str):
        store = getattr(runtime, "conversations", None)
        if store is None:
            store = ConversationStore()
            runtime.conversations = store
        conversation = store.get(conversation_id) if conversation_id else None
        return store, conversation

    def _render_brief_stage(
        request: Request,
        *,
        conversation,
        conversation_id: str,
        brief_confirm: dict[str, Any] | None = None,
        chat_error: str | None = None,
        status_code: int = status.HTTP_200_OK,
    ):
        context = _home_context(runtime)
        context.update(
            {
                "conversation": conversation,
                "active_conversation_id": conversation_id,
                "panel_enabled": True,
                "panel_open": False,
                "panel": _panel_context(runtime, conversation, request),
                "brief_confirm": brief_confirm,
                "chat_error": chat_error,
            }
        )
        return _render(
            request,
            "home.html",
            active_page="home",
            status_code=status_code,
            extra=context,
        )

    def _invalid_brief(request: Request, conversation_id: str, message: str):
        _, conversation = _brief_conversation(conversation_id)
        return _render_brief_stage(
            request,
            conversation=conversation,
            conversation_id=conversation_id,
            chat_error=message,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @writes.post("/chat/draft", include_in_schema=False)
    async def prepare_chat_draft(request: Request):
        """Validate + summarize one exact brief; run nothing before confirmation."""
        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                data = await request.json()
            except Exception:  # noqa: BLE001 - invalid form, not a 500
                data = None
            data = data if isinstance(data, dict) else {}
            brief_raw: Any = data.get("brief", "")
            conversation_raw: Any = data.get("conversation_id", "")
            replace_draft_id = str(data.get("replace_draft_id") or "").strip()
        else:
            form = await request.form()
            value = form.get("brief", "")
            brief_raw = value if isinstance(value, str) else ""
            conversation_value = form.get("conversation_id", "")
            conversation_raw = (
                conversation_value if isinstance(conversation_value, str) else ""
            )
            replace_value = form.get("replace_draft_id", "")
            replace_draft_id = (
                replace_value.strip() if isinstance(replace_value, str) else ""
            )

        trimmed = brief_raw.strip() if isinstance(brief_raw, str) else ""
        conversation_id = (
            conversation_raw.strip() if isinstance(conversation_raw, str) else ""
        )
        _, conversation = _brief_conversation(conversation_id)

        if not trimmed or len(trimmed) > 2000:
            return _invalid_brief(
                request,
                conversation_id,
                "brief must be 1-2000 characters",
            )

        drafts = _brief_drafts()
        replace = drafts.get(replace_draft_id) if replace_draft_id else None
        try:
            version = int(replace.get("version") or 0) + 1 if replace else 1
        except (TypeError, ValueError):
            version = 1
        if replace_draft_id:
            drafts.pop(replace_draft_id, None)

        draft_id = uuid4().hex
        confirmation = {
            "draft_id": draft_id,
            "version": version,
            "brief": trimmed,
            "brief_sha256": hashlib.sha256(trimmed.encode("utf-8")).hexdigest(),
            "conversation_id": conversation_id,
            # What is known without running routing/provider/tool checks:
            "objective": trimmed,
            "scope": (
                "จะ route เฉพาะแผนก/tool ที่ match + supported + required args ครบ; "
                "ไม่ match → ตอบตรง / no-route; ยังไม่ได้ตรวจแผนกก่อน confirm"
            ),
            "next_steps": [
                "Confirm exact brief",
                "AXIS Core dispatch → verified output + task status",
                "Required args → ask; disabled matching module → auto-enable if implemented",
                "Human review / Publish Gate แยกเมื่อจำเป็น",
            ],
        }
        drafts[draft_id] = confirmation
        return _render_brief_stage(
            request,
            conversation=conversation,
            conversation_id=conversation_id,
            brief_confirm=confirmation,
        )

    @writes.post("/chat/confirm", include_in_schema=False)
    async def confirm_chat_draft(request: Request):
        """Run only the exact server-stored brief + version after explicit confirm."""
        form = await request.form()
        draft_id_value = form.get("draft_id", "")
        draft_id = draft_id_value.strip() if isinstance(draft_id_value, str) else ""
        conversation_id_value = form.get("conversation_id", "")
        conversation_id = (
            conversation_id_value.strip()
            if isinstance(conversation_id_value, str)
            else ""
        )
        drafts = _brief_drafts()
        draft = drafts.get(draft_id)
        if draft is None:
            return _invalid_brief(
                request, conversation_id, "confirmation expired or already used"
            )

        # Conversation id used in rendering comes from server-side draft, not a
        # possibly edited hidden form field.
        conversation_id = str(draft.get("conversation_id") or "").strip()
        _, conversation = _brief_conversation(conversation_id)

        if form.get("confirm") != "yes":
            return _render_brief_stage(
                request,
                conversation=conversation,
                conversation_id=conversation_id,
                brief_confirm=draft,
                chat_error="ต้องกด Confirm Brief อย่างชัดเจน",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        version_raw = form.get("version", "")
        version = version_raw.strip() if isinstance(version_raw, str) else ""
        digest_raw = form.get("brief_sha256", "")
        digest = digest_raw.strip() if isinstance(digest_raw, str) else ""
        if version != str(draft.get("version")) or digest != draft.get("brief_sha256"):
            return _render_brief_stage(
                request,
                conversation=conversation,
                conversation_id=conversation_id,
                brief_confirm=draft,
                chat_error="confirmation version/hash does not match; edit + confirm again",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        brief = str(draft.get("brief") or "").strip()
        if (
            not brief
            or len(brief) > 2000
            or hashlib.sha256(brief.encode("utf-8")).hexdigest()
            != draft.get("brief_sha256")
        ):
            drafts.pop(draft_id, None)
            return _invalid_brief(request, conversation_id, "stored brief is invalid")

        # Consume atomically before any side effect; duplicate/replayed confirm cannot run twice.
        drafts.pop(draft_id, None)

        accept = request.headers.get("accept", "")
        encoded = urlencode(
            {"brief": brief, "conversation_id": conversation_id}
        ).encode("utf-8")
        sent = False

        async def receive():
            nonlocal sent
            if sent:
                return {"type": "http.request", "body": b"", "more_body": False}
            sent = True
            return {"type": "http.request", "body": encoded, "more_body": False}

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": request.url.scheme,
            "path": "/chat",
            "raw_path": b"/chat",
            "query_string": b"",
            "root_path": "",
            "headers": [
                (b"content-type", b"application/x-www-form-urlencoded; charset=utf-8"),
                (b"accept", accept.encode("latin-1", errors="replace")),
            ],
            "client": ("127.0.0.1", 0),
            "server": request.scope.get("server") or ("127.0.0.1", 80),
        }
        forwarded = Request(scope, receive)
        return await submit_chat(forwarded)

    @writes.post("/chat/cancel", include_in_schema=False)
    async def cancel_chat_draft(request: Request):
        """Discard a pending brief; no conversation/task/provider/artifact created."""
        form = await request.form()
        draft_id_value = form.get("draft_id", "")
        draft_id = draft_id_value.strip() if isinstance(draft_id_value, str) else ""
        drafts = _brief_drafts()
        draft = drafts.pop(draft_id, None)
        conversation_id_value = form.get("conversation_id", "")
        conversation_id = (
            conversation_id_value.strip()
            if isinstance(conversation_id_value, str)
            else ""
        )
        if draft:
            conversation_id = str(
                draft.get("conversation_id") or conversation_id
            ).strip()
        _, conversation = _brief_conversation(conversation_id)
        return _render_brief_stage(
            request,
            conversation=conversation,
            conversation_id=conversation_id,
            brief_confirm=None,
        )

    @writes.post("/chat", include_in_schema=False)
    async def submit_chat(request: Request):
        content_type = request.headers.get("content-type", "")
        accept = request.headers.get("accept", "")
        wants_json = "application/json" in accept and "text/html" not in accept
        brief_raw: Any = ""
        conversation_raw: Any = ""
        submitted_args_raw: Any = {}
        args_tool_raw: Any = ""
        if "application/json" in content_type:
            wants_json = True
            try:
                data = await request.json()
            except Exception:  # noqa: BLE001 - malformed JSON is a 400, not a 500
                data = None
            if isinstance(data, dict):
                brief_raw = data.get("brief", "")
                conversation_raw = data.get("conversation_id", "")
                submitted_args_raw = data.get("args", {})
                args_tool_raw = data.get("tool", "")
            else:
                brief_raw = ""
        else:
            form = await request.form()
            value = form.get("brief", "")
            brief_raw = value if isinstance(value, str) else ""
            conversation_value = form.get("conversation_id", "")
            conversation_raw = (
                conversation_value if isinstance(conversation_value, str) else ""
            )
            submitted_args_raw = {
                key[4:]: item
                for key, item in form.multi_items()
                if isinstance(key, str)
                and key.startswith("arg_")
                and len(key) > 4
                and isinstance(item, str)
                and item != ""
            }
            tool_value = form.get("args_tool", "")
            args_tool_raw = tool_value if isinstance(tool_value, str) else ""
        submitted_args = (
            {str(key): value for key, value in submitted_args_raw.items() if key}
            if isinstance(submitted_args_raw, dict)
            else {}
        )
        submitted_tool = args_tool_raw.strip() if isinstance(args_tool_raw, str) else ""
        trimmed = brief_raw.strip() if isinstance(brief_raw, str) else ""
        conversation_id = (
            conversation_raw.strip() if isinstance(conversation_raw, str) else ""
        )

        store = getattr(runtime, "conversations", None)
        if store is None:
            store = ConversationStore()
            runtime.conversations = store
        conversation = store.get(conversation_id) if conversation_id else None

        if not trimmed or len(trimmed) > 2000:
            err = {
                "code": "BRIEF_INVALID",
                "message": "brief must be 1-2000 characters",
                "hint": "พิมพ์ brief 1–2000 ตัวอักษรแล้วส่งใหม่",
            }
            if wants_json:
                return JSONResponse({"error": err}, status_code=400)
            context = _home_context(runtime, locale_from_request(request))
            context.update(
                {
                    "conversation": conversation,
                    "active_conversation_id": (
                        conversation["id"] if conversation else ""
                    ),
                    "panel_enabled": True,
                    "panel_open": False,
                    "panel": _panel_context(runtime, conversation, request),
                    "chat_error": "brief must be 1-2000 characters",
                }
            )
            return _render(
                request,
                "home.html",
                active_page="home",
                status_code=status.HTTP_400_BAD_REQUEST,
                extra=context,
            )

        if conversation is None:
            conversation = store.create(trimmed)
        conversation_id = conversation["id"]

        try:
            turn = runtime.run_ceo_turn(
                trimmed,
                submitted_args=submitted_args or None,
                submitted_tool=submitted_tool or None,
            )
        except ValueError:
            err = {
                "code": "BRIEF_INVALID",
                "message": "brief must be 1-2000 characters",
                "hint": "พิมพ์ brief 1–2000 ตัวอักษรแล้วส่งใหม่",
            }
            if wants_json:
                return JSONResponse({"error": err}, status_code=400)
            return _redirect(f"/?c={conversation_id}")
        except OSError:
            store.append_turn(conversation_id, "user", trimmed, None)
            store.append_turn(
                conversation_id,
                "assistant",
                "งานล้มเหลว: cannot write task record",
                None,
            )
            if wants_json:
                return JSONResponse(
                    {"detail": "cannot write task record"},
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )
            return _redirect(f"/?c={conversation_id}")

        task = turn.get("task") or {}
        task_id = task.get("task_id") if isinstance(task, dict) else None
        store.append_turn(conversation_id, "user", trimmed, task_id)
        assistant_text = _assistant_text(turn)
        notice = turn.get("notice")
        if isinstance(notice, str) and notice.strip():
            assistant_text = f"{notice.strip()}\n\n{assistant_text}"
        store.append_turn(
            conversation_id,
            "assistant",
            assistant_text,
            task_id,
            task=_task_card_meta(turn),
        )

        args_request = turn.get("args_request")
        if isinstance(args_request, dict):
            if wants_json:
                return JSONResponse(
                    {
                        "status": "args_required",
                        "args_request": args_request,
                        "conversation_id": conversation_id,
                        "conversation_url": f"/?c={conversation_id}",
                    },
                    status_code=200,
                )
            context = _home_context(runtime, locale_from_request(request))
            context.update(
                {
                    "conversation": store.get(conversation_id),
                    "active_conversation_id": conversation_id,
                    "panel_enabled": True,
                    "panel_open": False,
                    "panel": _panel_context(
                        runtime, store.get(conversation_id), request
                    ),
                    "args_request": {**args_request, "brief": trimmed},
                }
            )
            return _render(request, "home.html", active_page="home", extra=context)

        if wants_json:
            # P2-08: single-task echo must never carry the full brief.
            # Runtime already redacts, but re-apply here so a future
            # runtime change cannot re-open the leak. Raw stays on disk.
            route_reason = str(turn.get("route_reason") or "")
            if task_id is None and (
                route_reason in {"small_talk", "ceo_no_route"}
                or route_reason.startswith("ceo_quick")
            ):
                return JSONResponse(
                    {
                        "status": route_reason,
                        "reply": _assistant_text(turn),
                        "participant": participant_of(conversation),
                        "conversation_id": conversation_id,
                        "conversation_url": f"/?c={conversation_id}",
                    },
                    status_code=200,
                )
            task_payload = dict(task) if isinstance(task, dict) else {}
            if "brief" in task_payload:
                task_payload["brief"] = redact_brief_for_api(task_payload.get("brief"))
            # Additive: the verified artifact detail and the provider turn are
            # part of the answer, not an implementation detail.
            task_payload["artifacts"] = turn.get("artifacts") or []
            task_payload["provider"] = turn.get("provider")
            task_payload["estimate"] = (turn.get("provider") or {}).get("estimate")
            if turn.get("notice"):
                task_payload["notice"] = turn["notice"]
            if turn.get("auto_enabled"):
                task_payload["auto_enabled"] = turn["auto_enabled"]
            task_payload["conversation_id"] = conversation_id
            task_payload["conversation_url"] = f"/?c={conversation_id}"
            return JSONResponse(task_payload, status_code=200)
        # HTML path only: open the panel once when this very turn produced
        # a completed task with a real artifact. The signal carries the task
        # id so the panel binds to that exact task; the server validates it
        # against the room before it can open anything. Every other turn
        # (small talk, CEO quick, failed without artifact) redirects plain
        # and the thread loads with the panel closed.
        if _turn_has_visible_artifact(turn):
            task_id = str(task.get("task_id") or "") if isinstance(task, dict) else ""
            signal = f"/?c={conversation_id}&{PANEL_RESULT_PARAM}={PANEL_RESULT_VALUE}"
            if TASK_ID_PATTERN.fullmatch(task_id):
                signal += f"&{PANEL_TASK_PARAM}={task_id}"
            return _redirect(signal)
        return _redirect(f"/?c={conversation_id}")

    # -------------------------------------------------------------- modules

    @reads.get("/modules", include_in_schema=False)
    def modules_page(request: Request):
        try:
            catalog = runtime.tools_catalog()
            tool_total: int | None = sum(
                len(module.get("tools") or []) for module in catalog
            )
        except Exception:  # noqa: BLE001 - the hub still renders modules
            catalog = []
            tool_total = None
        # The locked defaults render as one block above everything else, in
        # CORE_MODULE_IDS order (not alphabetical); the rest keeps the
        # registry's original order. ``modules`` stays the full list for the
        # legacy/mobile grid.
        modules = runtime.modules()
        by_id = {module["id"]: module for module in modules}
        core_modules = [
            by_id[module_id] for module_id in CORE_MODULE_IDS if module_id in by_id
        ]
        other_modules = [module for module in modules if not module.get("core")]
        return _render(
            request,
            "modules.html",
            active_page="modules",
            extra={
                "modules": modules,
                "core_modules": core_modules,
                "other_modules": other_modules,
                "counts": runtime.counts(),
                "registry": runtime.registry_health(),
                "catalog": catalog,
                "tool_total": tool_total,
            },
        )

    # ------------------------------------------------------- MCP catalog (MVP)

    @reads.get("/catalog", include_in_schema=False)
    def catalog_page(request: Request, q: str = "", job: str = "all"):
        entries = entries_from_runtime(runtime, locale_from_request(request))
        filtered = filter_entries(entries, query=q, job=job)
        return _render(
            request,
            "catalog.html",
            active_page="catalog",
            extra={
                "entries": filtered,
                "hero": recommended_entries(entries),
                "job_options": job_options(entries, locale_from_request(request)),
                "query": str(q or ""),
                "job": str(job or "all"),
                "total_count": len(entries),
            },
        )

    @reads.get("/catalog/{module_id}", include_in_schema=False)
    def catalog_detail_page(request: Request, module_id: str):
        entry = get_entry(
            entries_from_runtime(runtime, locale_from_request(request)), module_id
        )
        if entry is None:
            return JSONResponse(
                {"detail": "MCP not found"}, status_code=status.HTTP_404_NOT_FOUND
            )
        return _render(
            request,
            "catalog_detail.html",
            active_page="catalog",
            extra={"entry": entry},
        )

    @writes.post("/modules/{module_id}/toggle", include_in_schema=False)
    async def toggle_module(request: Request, module_id: str):
        try:
            _module_id_or_error(module_id)
        except UnknownModuleError:
            return _redirect("/modules?notice=module-unknown")

        # The AXIS default modules are locked. Refuse before reading or
        # writing the registry, for a form post and a raw HTTP client alike,
        # so a disabled core entry can neither be turned off again nor used
        # as a path around the lock.
        if is_core_module(module_id):
            return _redirect(f"/modules?notice=module-locked&module={module_id}")

        current = runtime.registry.module_config(module_id)
        if current is None:
            return _redirect("/modules?notice=module-unknown")

        enable = current.get("status") != "enabled"
        try:
            runtime.set_enabled(module_id, enable)
        except (UnknownModuleError, ProviderError, OSError, ValueError):
            return _redirect("/modules?notice=module-failed")

        code = "module-enabled" if enable else "module-disabled"
        return _redirect(f"/modules?notice={code}&module={module_id}")

    @writes.post("/modules/{module_id}/check", include_in_schema=False)
    async def check_module(request: Request, module_id: str):
        try:
            _module_id_or_error(module_id)
            runtime.check_health(module_id)
        except (UnknownModuleError, ValueError, OSError):
            return _redirect("/modules?notice=module-failed")
        return _redirect(f"/modules?notice=module-checked&module={module_id}")

    @writes.post("/modules/check-all", include_in_schema=False)
    async def check_all_modules(request: Request):
        runtime.check_all()
        return _redirect("/modules?notice=module-checked")

    @reads.post("/api/chat/estimate", include_in_schema=False)
    async def api_chat_estimate(request: Request) -> JSONResponse:
        """Pre-run cost estimate for a brief (E7). Read-only, no provider call."""

        content_type = request.headers.get("content-type", "")
        brief: Any = ""
        if "application/json" in content_type:
            try:
                document = await request.json()
            except Exception:  # noqa: BLE001 - malformed body is a 400
                return JSONResponse(
                    {
                        "error": {
                            "code": "BRIEF_INVALID",
                            "message": "invalid JSON body",
                        }
                    },
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            if isinstance(document, dict):
                brief = document.get("brief", "")
        else:
            form = await request.form()
            brief = form.get("brief", "")
        if not isinstance(brief, str):
            return JSONResponse(
                {"error": {"code": "BRIEF_INVALID", "message": "brief must be text"}},
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if len(brief.strip()) > 2000:
            return JSONResponse(
                {
                    "error": {
                        "code": "BRIEF_INVALID",
                        "message": "brief must be 1-2000 characters",
                    }
                },
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return JSONResponse(estimate_from_store(runtime.provider, brief.strip()))

    @reads.get("/api/modules", include_in_schema=False)
    def api_modules() -> JSONResponse:
        return JSONResponse(
            {
                "modules": runtime.modules(),
                "counts": runtime.counts(),
                "registry": runtime.registry_health(),
            }
        )

    @reads.get("/api/tools", include_in_schema=False)
    def api_tools() -> JSONResponse:
        """Read-only Tools catalog (``GET /api/tools``).

        Calls ``tools/list`` on existing connections only. Fail-open per
        module, and the payload is allowlisted so command/key/brief cannot
        leak. Contract: ``{"modules": [{"id","name","status_text",
        "tools":[{"name","description"}],"error"}]}``.
        """

        try:
            catalog = runtime.tools_catalog()
        except Exception as exc:  # noqa: BLE001 - never 500 the poller
            return JSONResponse(
                {"modules": [], "error": f"{type(exc).__name__}: {exc}"[:200]}
            )
        safe: list[dict[str, Any]] = []
        for entry in catalog:
            tools = entry.get("tools") if isinstance(entry.get("tools"), list) else []
            clean: list[dict[str, str]] = []
            for tool in tools:
                if not isinstance(tool, dict):
                    continue
                name = tool.get("name")
                if not isinstance(name, str) or not name:
                    continue
                description = tool.get("description")
                clean.append(
                    {
                        "name": name,
                        "description": description
                        if isinstance(description, str)
                        else "",
                    }
                )
            safe.append(
                {
                    "id": entry.get("id"),
                    "name": entry.get("name"),
                    "status_text": entry.get("status_text"),
                    "tools": clean,
                    "error": entry.get("error"),
                }
            )
        return JSONResponse({"modules": safe})

    @reads.get("/api/home/summary", include_in_schema=False)
    def api_home_summary(request: Request) -> JSONResponse:
        context = _home_context(runtime, locale_from_request(request))
        home = context["home"]
        return JSONResponse(
            {
                "status_tone": home["status_tone"],
                "status_label": home["status_label"],
                "mcp_label": home["mcp_label"],
                "mcp": home["mcp"],
                "connected_names": home["connected_names"],
                "counts": context["counts"],
                "provider_state": home["provider_state"],
                "registry_ok": home["registry_ok"],
                "task_count": home["task_count"],
                "pending_count": home["pending_count"],
                "review_count": home.get("review_count"),
                "queue_depth": home.get("queue_depth"),
                "queue_source": home.get("queue_source"),
                "latest_task": home["latest_task"],
                "generated_at": datetime.now(timezone.utc).isoformat(
                    timespec="seconds"
                ),
            }
        )

    @reads.get("/api/home/terminal", include_in_schema=False)
    def api_home_terminal(request: Request) -> JSONResponse:
        context = _home_context(runtime, locale_from_request(request))
        home = context["home"]
        counts = context["counts"]
        provider = context["provider"]
        lines = [
            {"kind": "cmd", "text": "$ axis status --short"},
            {"kind": "info", "text": f"app        {APP_VERSION}"},
            {
                "kind": "ok" if home["registry_ok"] else "bad",
                "text": f"registry   {'valid' if home['registry_ok'] else 'invalid'}",
            },
            {
                "kind": "ok" if counts["connected"] else "warn",
                "text": (
                    f"modules    {counts['total']} total · "
                    f"{counts['connected']} connected · {counts['error']} error"
                ),
            },
            {
                "kind": "ok" if home["provider_state"] == "configured" else "warn",
                "text": f"provider   {home['provider_state']}",
            },
            {
                "kind": "ok" if not counts["error"] else "bad",
                "text": (
                    f"tasks      {home['task_count']} total · "
                    f"{home['pending_count']} pending"
                ),
            },
            {
                "kind": "info",
                "text": f"updated    {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            },
        ]
        return JSONResponse(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(
                    timespec="seconds"
                ),
                "lines": lines,
            }
        )

    # ------------------------------------------------------------ live (PR2 Beta)

    @reads.get("/live", include_in_schema=False)
    def live_page(request: Request):
        payload = live_status(runtime)
        return _render(
            request,
            "live.html",
            active_page="live",
            extra={
                "status": payload,
                "modules": runtime.modules(),
            },
        )

    # PR2.1 D6: Beta เปิดแค่ 2 routes — /live + /api/live/status เท่านั้น
    # /api/sessions + /api/bus/queue ตัดออกจาก router (ลด surface ×3)
    # ฟังก์ชัน list_sessions / queue_depths ยังอยู่ให้ test ใช้ภายใน

    @reads.get("/api/live/status", include_in_schema=False)
    def api_live_status() -> JSONResponse:
        payload = live_status(runtime)
        response = JSONResponse(payload)
        response.headers["Cache-Control"] = "private, max-age=3"
        return response

    # ---------------------------------------------------------------- tasks

    @reads.get("/tasks", include_in_schema=False)
    def tasks_page(request: Request):
        tasks = runtime.tasks()
        for task in tasks:
            task["stages"] = _task_stages(task)
        return _render(
            request,
            "tasks.html",
            active_page="tasks",
            extra={"tasks": tasks, "task_count": len(tasks)},
        )

    # ------------------------------------------------------------- settings

    @reads.get("/tasks/artifact/{task_id}/{index}", include_in_schema=False)
    def artifact_view(request: Request, task_id: str, index: int, download: int = 0):
        """Serve one artifact of a task, read-only and confined to the data root."""

        task = next(
            (item for item in runtime.tasks() if item.get("task_id") == task_id),
            None,
        )
        artifacts = (task or {}).get("artifacts") or []
        if task is None or index < 0 or index >= len(artifacts):
            return JSONResponse(
                {"detail": "artifact not found"}, status_code=status.HTTP_404_NOT_FOUND
            )
        raw = str(artifacts[index].get("path") or "")
        root = paths.central_bus_dir().resolve()
        path = Path(raw).resolve()
        if not path.is_relative_to(root):
            return JSONResponse(
                {"detail": "artifact is outside the data root"},
                status_code=status.HTTP_403_FORBIDDEN,
            )
        if not path.is_file():
            return JSONResponse(
                {"detail": "artifact file is missing"},
                status_code=status.HTTP_404_NOT_FOUND,
            )
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        size = path.stat().st_size
        if download or path.suffix.lower() not in TEXT_ARTIFACT_SUFFIXES:
            return FileResponse(
                path,
                filename=path.name,
                media_type="application/octet-stream"
                if path.suffix.lower() not in TEXT_ARTIFACT_SUFFIXES
                else "text/plain; charset=utf-8",
            )
        preview = path.read_text(encoding="utf-8", errors="replace")[
            :ARTIFACT_PREVIEW_BYTES
        ]
        return _render(
            request=request,
            template="artifact.html",
            active_page="tasks",
            extra={
                "task": task,
                "artifact": {
                    "path": str(path.relative_to(root)),
                    "name": path.name,
                    "sha256": digest,
                    "recorded_sha256": str(artifacts[index].get("sha256") or ""),
                    "bytes": size,
                    "index": index,
                    "truncated": size > ARTIFACT_PREVIEW_BYTES,
                },
                "preview": preview,
            },
        )

    # ---------------------------------------------------------- automations

    @reads.get("/automations", include_in_schema=False)
    def automations_page(request: Request):
        return _render(
            request,
            "automations.html",
            active_page="automations",
            extra={
                "automations": _automation_items(runtime, locale_from_request(request)),
                "now": to_iso(now_utc()),
                "form": {
                    "errors": [],
                    "name": "",
                    "brief": "",
                    "trigger_type": "every",
                    "schedule": "1h",
                    "expires": "",
                },
            },
        )

    @reads.get("/api/automations", include_in_schema=False)
    def automations_api(request: Request):
        return JSONResponse(
            {
                "now": to_iso(now_utc()),
                "items": _automation_items(runtime, locale_from_request(request)),
            }
        )

    @writes.post("/api/automations", include_in_schema=False)
    async def create_automation(request: Request):
        payload, wants_json = await _automation_payload(request)
        try:
            values = build_record_input(
                name=payload.get("name"),
                brief=payload.get("brief"),
                trigger_type=payload.get("trigger_type"),
                schedule=payload.get("schedule"),
                expires=payload.get("expires", ""),
            )
            record = runtime.automations.create(**values)
        except AutomationError as exc:
            if wants_json:
                return JSONResponse(
                    {"error": {"code": "AUTOMATION_INVALID", "message": str(exc)}},
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            return _render(
                request,
                "automations.html",
                active_page="automations",
                status_code=status.HTTP_400_BAD_REQUEST,
                extra={
                    "automations": _automation_items(
                        runtime, locale_from_request(request)
                    ),
                    "now": to_iso(now_utc()),
                    "form": {
                        "errors": [str(exc)],
                        "name": str(payload.get("name") or ""),
                        "brief": str(payload.get("brief") or ""),
                        "trigger_type": str(payload.get("trigger_type") or "every"),
                        "schedule": str(payload.get("schedule") or ""),
                        "expires": str(payload.get("expires") or ""),
                    },
                },
            )
        if wants_json:
            return JSONResponse(record, status_code=status.HTTP_201_CREATED)
        return _redirect("/automations")

    @writes.post("/api/automations/{automation_id}/toggle", include_in_schema=False)
    async def toggle_automation(automation_id: str):
        record = runtime.automations.get(automation_id)
        if record is not None:
            if record.get("status") == AUTOMATION_ACTIVE:
                runtime.automations.update(
                    automation_id, status="paused", retry_at=None
                )
            elif record.get("status") == "paused":
                # Resume never replays the backlog: every/cron move to the
                # next slot, a missed one-shot ``at`` fires once (like the
                # OpenCode original).
                moment = now_utc()
                trigger = record.get("trigger") or {}
                if trigger.get("type") == "at":
                    next_due = parse_iso(record.get("next_due_at")) or moment
                else:
                    next_due = compute_next_due(trigger, moment) or moment
                runtime.automations.update(
                    automation_id,
                    status="active",
                    next_due_at=to_iso(next_due),
                    retry_at=None,
                )
        return _redirect("/automations")

    @writes.post("/api/automations/{automation_id}/run", include_in_schema=False)
    async def run_automation(automation_id: str):
        # The runner executes it on the next tick: the web request must not
        # hold the MCP host for a whole CEO turn.
        runtime.automation_runner.run_now(automation_id)
        return _redirect("/automations")

    @writes.post("/api/automations/{automation_id}/delete", include_in_schema=False)
    async def delete_automation(automation_id: str):
        try:
            runtime.automations.delete(automation_id)
        except AutomationError:
            pass
        return _redirect("/automations")

    @reads.api_route("/tools", methods=["GET", "HEAD"], include_in_schema=False)
    def tools_redirect():
        """Tools moved into the MCP hub; keep old links working."""

        return RedirectResponse(url="/modules#tools", status_code=302)

    @reads.get("/settings", include_in_schema=False)
    def settings_page(request: Request, notice: str | None = None):
        return _render(
            request,
            "settings.html",
            active_page="settings",
            extra={
                "provider": runtime.provider.status(),
                "locale_options": [
                    {"value": loc, "label": LOCALE_LABELS[loc]} for loc in LOCALES
                ],
                "data_root": str(paths.data_root()),
                "config_dir": str(paths.config_dir()),
            },
        )

    @writes.post("/settings/language", include_in_schema=False)
    async def save_language(request: Request):
        form = await request.form()
        locale = normalize_locale(str(form.get("language", "")))
        response = _redirect("/settings?notice=language-saved")
        response.set_cookie(
            LANG_COOKIE,
            locale,
            max_age=60 * 60 * 24 * 365,
            path="/",
            samesite="lax",
        )
        return response

    @reads.get("/settings/provider", include_in_schema=False)
    def provider_page(request: Request):
        return _render(
            request,
            "provider.html",
            active_page="settings",
            extra={
                "provider": runtime.provider.status(),
                "form": {
                    "errors": [],
                    "provider": "",
                    "model": "",
                    "base_url": "",
                    "preview": None,
                },
            },
        )

    @writes.post("/settings/provider", include_in_schema=False)
    async def save_provider(request: Request):
        form = await request.form()
        provider = str(form.get("provider", ""))
        model = str(form.get("model", ""))
        base_url = str(form.get("base_url", ""))
        api_key = str(form.get("api_key", ""))
        api_key_ref = str(form.get("api_key_ref", "") or "")
        preview = _endpoint_preview(provider, base_url)

        try:
            runtime.provider.save(
                provider=provider,
                model=model,
                base_url=base_url,
                api_key=api_key,
                api_key_ref=api_key_ref or None,
            )
        except ProviderError as exc:
            return _render(
                request,
                "provider.html",
                active_page="settings",
                status_code=status.HTTP_400_BAD_REQUEST,
                extra={
                    "provider": runtime.provider.status(),
                    "form": {
                        "errors": [str(exc)],
                        "provider": provider,
                        "model": model,
                        "base_url": base_url,
                        "preview": preview,
                    },
                },
            )
        except OSError as exc:
            return _render(
                request,
                "provider.html",
                active_page="settings",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                extra={
                    "provider": runtime.provider.status(),
                    "form": {
                        "errors": [f"cannot write provider config: {exc}"],
                        "provider": provider,
                        "model": model,
                        "base_url": base_url,
                        "preview": preview,
                    },
                },
            )

        return _redirect("/settings/provider?notice=provider-saved")

    @writes.post("/settings/provider/test", include_in_schema=False)
    async def test_provider(request: Request):
        """One tiny real completion through the same path a task uses.

        A probe that never calls the model cannot prove "ready to use", so
        this sends a short ping and reports latency, model and the error
        verbatim. It is a button, never automatic. The output budget leaves
        room for models with mandatory reasoning; it is still a one-word test.
        """

        from .llm import ProviderClient

        started = time.perf_counter()
        try:
            result = ProviderClient(runtime.provider, timeout=10.0).complete(
                "ping",
                system_prompt=(
                    "You are a connection test. Reply with the single word: pong"
                ),
                max_tokens=128,
            )
        except Exception as exc:  # noqa: BLE001 - the test button must never 500
            result = {
                "state": "failed",
                "provider": None,
                "model": None,
                "text": None,
                "error": {
                    "code": "PROVIDER_ERROR",
                    "message": f"{type(exc).__name__}: {exc}"[:300],
                    "hint": "ตรวจ provider ใน /settings แล้วลองใหม่",
                },
                "usage": None,
            }
        latency_ms = round((time.perf_counter() - started) * 1000, 1)
        error = result.get("error")
        test_result = {
            "ok": result.get("state") == "configured" and not error,
            "state": result.get("state"),
            "provider": result.get("provider"),
            "model": result.get("model"),
            "latency_ms": latency_ms,
            "text": str(result.get("text") or "")[:200],
            "error": error,
            "usage": result.get("usage"),
        }
        return _render(
            request,
            "provider.html",
            active_page="settings",
            extra={
                "provider": runtime.provider.status(),
                "form": {
                    "errors": [],
                    "provider": "",
                    "model": "",
                    "base_url": "",
                    "preview": None,
                },
                "test_result": test_result,
            },
        )

    @writes.post("/settings/provider/clear-credential", include_in_schema=False)
    async def clear_credential(request: Request):
        # BUG-1 fix (QA 2026-11-12): load() raises ProviderError on a corrupt
        # config. Every other mutation in this file guards that; this route did
        # not, so a corrupt provider.json produced a bare 500 (PRD §9
        # violation). A broken config is a structured failure: render the
        # settings page with the error (400), never a 500.
        try:
            settings = runtime.provider.load()
        except ProviderError as exc:
            return _render(
                request,
                "provider.html",
                active_page="settings",
                status_code=status.HTTP_400_BAD_REQUEST,
                extra={
                    "provider": runtime.provider.status(),
                    "form": {
                        "errors": [str(exc)],
                        "provider": "",
                        "model": "",
                        "base_url": "",
                    },
                },
            )
        except OSError as exc:
            return _render(
                request,
                "provider.html",
                active_page="settings",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                extra={
                    "provider": runtime.provider.status(),
                    "form": {
                        "errors": [f"cannot clear credential: {exc}"],
                        "provider": "",
                        "model": "",
                        "base_url": "",
                    },
                },
            )
        ref = settings.api_key_ref if settings else None
        # BUG-2 fix: clear_credential() returns False when nothing was
        # removed (missing/corrupt credentials file, unknown slot). The old
        # code discarded the bool and always claimed "removed" — a success
        # reported for a no-op (PRD §9). Choose the notice from the bool.
        try:
            removed = runtime.provider.clear_credential(ref)
        except OSError as exc:
            return _render(
                request,
                "provider.html",
                active_page="settings",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                extra={
                    "provider": runtime.provider.status(),
                    "form": {
                        "errors": [f"cannot clear credential: {exc}"],
                        "provider": "",
                        "model": "",
                        "base_url": "",
                    },
                },
            )
        if removed:
            return _redirect("/settings/provider?notice=provider-cleared")
        return _redirect("/settings/provider?notice=provider-nothing")

    # ---------------------------------------------------------------- health

    @reads.get("/onboarding", include_in_schema=False)
    def onboarding_page(request: Request):
        ctx = _base_context(request, "settings")
        return templates.TemplateResponse(
            request=request, name="onboarding.html", context=ctx
        )

    @reads.get("/devices", include_in_schema=False)
    def devices_page(request: Request):
        ctx = _base_context(request, "settings")
        return templates.TemplateResponse(
            request=request, name="devices.html", context=ctx
        )

    @reads.get("/auth-tokens", include_in_schema=False)
    def auth_tokens_page(request: Request):
        ctx = _base_context(request, "settings")
        return templates.TemplateResponse(
            request=request, name="auth_tokens.html", context=ctx
        )

    @reads.get("/files", include_in_schema=False)
    def files_page(request: Request):
        ctx = _base_context(request, "settings")
        return templates.TemplateResponse(
            request=request, name="files.html", context=ctx
        )

    @reads.get("/uploads", include_in_schema=False)
    def uploads_page(request: Request):
        ctx = _base_context(request, "settings")
        return templates.TemplateResponse(
            request=request, name="files.html", context=ctx
        )

    @reads.get("/offline", include_in_schema=False)
    def offline_page(request: Request):
        return FileResponse(STATIC_DIR / "offline.html", media_type="text/html")

    @reads.get("/api/connection/status", include_in_schema=False)
    def connection_status(request: Request):
        return JSONResponse(
            {"status": "connected", "connected": True, "reconnecting": False}
        )

    @reads.get("/api/devices/info", include_in_schema=False)
    def device_info(request: Request):
        return JSONResponse({"device_name": "unknown", "last_seen": None})

    @reads.get("/healthz", include_in_schema=False)
    def healthz() -> JSONResponse:
        provider = runtime.provider.status()
        registry = runtime.registry_health()
        payload = {
            "status": "ok" if registry["valid"] else "degraded",
            "app_version": APP_VERSION,
            "provider_state": provider["state"],
            "registry_valid": registry["valid"],
            "modules": runtime.counts(),
            "network": network_info(),
        }
        return JSONResponse(payload, status_code=status.HTTP_200_OK)

    @reads.get("/api/network/info", include_in_schema=False)
    def network_info_endpoint() -> JSONResponse:
        return JSONResponse(network_info())

    app.include_router(reads)
    app.include_router(writes)
    app.include_router(live_events_router)
