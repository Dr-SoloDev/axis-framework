"""CAIO Phase 2B — apply/revert a model override for workers.

The override is a *single file* under ``<bus>/system/model-override.json``
(atomic write, mode ``0600``). Only ``workers`` / loop-runner read it: the app
provider config (``config/provider.json``) and ``opencode.jsonc`` are never
touched.

Safety rules enforced here (not documented and hoped for):

* target model must exist in ``config/model-routing.json``
* a quota lock (429/402) must be present unless ``force=true`` with a reason
* no more than 3 applies per 60 minutes (anti-thrash)
* an un-expired override cannot be replaced — revert first
* every apply/revert/expire/refuse appends one JSONL line to
  ``<bus>/evidence/caio/route-switches.jsonl``
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .. import paths
from ..bus_store import as_json
from ..runtime_freshness import freshness
from .tools import CaioError, _error, _load_routes, _quota_lock

SCHEMA_VERSION = 1
ACTOR = "caio"
THRASH_WINDOW_S = 60 * 60
THRASH_LIMIT = 3
MIN_TTL_MINUTES = 1
MAX_TTL_MINUTES = 180
LOCK_TOKENS = ("429", "402")

TOOL_NAMES = (
    "caio_apply_route",
    "caio_revert_route",
    "caio_route_status",
)


# ── Paths (read at call time so tests can relocate the data root) ──────


def override_path() -> Path:
    return paths.bus_dir() / "system" / "model-override.json"


def log_path() -> Path:
    return paths.bus_dir() / "evidence" / "caio" / "route-switches.jsonl"


# ── Time helpers ───────────────────────────────────────────────────────


def _now(now: datetime | None = None) -> datetime:
    return now if now is not None else datetime.now(timezone.utc)


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds")


def _parse_moment(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _ttl_minutes(document: dict[str, Any]) -> float | None:
    expires = _parse_moment(document.get("expires_at"))
    switched = _parse_moment(document.get("switched_at"))
    if expires is None or switched is None:
        return None
    return (expires - switched).total_seconds() / 60


# ── File IO ────────────────────────────────────────────────────────────


def read_override() -> dict[str, Any] | None:
    """Read the raw override file; ``None`` when missing or unreadable."""

    path = override_path()
    if not path.is_file():
        return None
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    return document if isinstance(document, dict) else None


def _write_override(document: dict[str, Any]) -> Path:
    """Atomic write, mode 0600 — a half-written override must never exist."""

    path = override_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f"{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    tmp = Path(tmp_name)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
        os.chmod(path, 0o600)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    return path


def _remove_override() -> None:
    try:
        override_path().unlink()
    except FileNotFoundError:
        pass


def _append_log(entry: dict[str, Any]) -> None:
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def _read_log(limit: int | None = None) -> list[dict[str, Any]]:
    path = log_path()
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            document = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(document, dict):
            rows.append(document)
    return rows[-limit:] if limit else rows


def _log_entry(
    action: str,
    *,
    from_model: str | None = None,
    to_model: str | None = None,
    reason: str = "",
    task_kind: str = "",
    guard: str | None = None,
    forced: bool = False,
) -> dict[str, Any]:
    return {
        "ts": _iso(datetime.now(timezone.utc)),
        "action": action,
        "from_model": from_model,
        "to_model": to_model,
        "reason": reason,
        "task_kind": task_kind,
        "actor": ACTOR,
        "guard": guard,
        "forced": forced,
    }


def _refuse(
    code: str,
    message: str,
    *,
    from_model: str | None = None,
    task_kind: str = "",
    **extra: Any,
) -> str:
    try:
        _append_log(
            _log_entry(
                "refuse",
                from_model=from_model,
                reason=message,
                task_kind=task_kind,
                guard=code,
            )
        )
    except OSError:
        pass
    return _error(code, message, guard=code, **extra)


# ── Routing helpers ────────────────────────────────────────────────────


def _allowed_models(routes: dict[str, Any]) -> dict[str, str]:
    allowed: dict[str, str] = {}
    for kind, route in routes.items():
        primary = route.get("primary")
        if isinstance(primary, str) and primary.strip():
            allowed[primary] = kind
        for model in route.get("fallbacks") or []:
            if isinstance(model, str) and model.strip():
                allowed[model] = kind
    return allowed


def model_in_routing(model: str) -> bool:
    """True when ``model`` is named by the routing policy (no guessing)."""

    try:
        routes, _path = _load_routes()
    except CaioError:
        return False
    return str(model or "").strip() in _allowed_models(routes)


def _pick_target(
    route: dict[str, Any], requested: str, locked_model: str
) -> str | None:
    if requested:
        return requested
    for model in route.get("fallbacks") or []:
        if isinstance(model, str) and model.strip() and model != locked_model:
            return model
    primary = route.get("primary")
    if isinstance(primary, str) and primary.strip():
        return primary
    return None


# ── Consumer API (used by workers/llm_provider.py) ─────────────────────


def active_override(
    *, now: datetime | None = None, log_expiry: bool = True
) -> dict[str, Any] | None:
    """Return a usable override, or ``None``.

    An expired (or malformed) override is ignored, removed, and logged once as
    ``expire`` so the next call starts clean.
    """

    document = read_override()
    if document is None:
        return None
    moment = _now(now)
    model = document.get("model")
    expires = _parse_moment(document.get("expires_at"))
    if not isinstance(model, str) or not model.strip() or expires is None:
        if log_expiry:
            try:
                _append_log(
                    _log_entry(
                        "expire",
                        from_model=model if isinstance(model, str) else None,
                        reason="override malformed (model/expires_at missing)",
                        task_kind=str(document.get("task_kind") or ""),
                        guard="INVALID_OVERRIDE",
                    )
                )
            except OSError:
                pass
        _remove_override()
        return None
    if expires <= moment:
        if log_expiry:
            try:
                _append_log(
                    _log_entry(
                        "expire",
                        from_model=model,
                        reason="override TTL passed",
                        task_kind=str(document.get("task_kind") or ""),
                        guard="TTL_EXPIRED",
                    )
                )
            except OSError:
                pass
        _remove_override()
        return None
    return document


def resolve_override_model(*, env_model: str | None = None) -> str | None:
    """Model from a valid override; environment model wins when present."""

    if env_model:
        return None
    document = active_override()
    if document is None:
        return None
    return str(document.get("model") or "").strip() or None


# ── Tools ──────────────────────────────────────────────────────────────


def caio_apply_route(
    task_kind: str = "",
    reason: str = "",
    ttl_minutes: int = 30,
    force: bool = False,
    model: str = "",
) -> str:
    """Switch workers to a routing-policy fallback (guarded, logged, reversible)."""

    try:
        routes, routing_path = _load_routes()
    except CaioError as exc:
        return _refuse("ROUTING_UNAVAILABLE", exc.message, task_kind=task_kind)

    kind = str(task_kind or "").strip().lower()
    if not kind:
        return _refuse(
            "TASK_KIND_REQUIRED",
            "ต้องระบุ task_kind (ไม่เดาจาก lock)",
            supported=sorted(routes),
        )
    if kind not in routes:
        return _refuse(
            "UNKNOWN_TASK_KIND",
            f"task_kind '{kind}' ไม่มีใน routing policy",
            task_kind=kind,
            supported=sorted(routes),
        )

    try:
        ttl = int(ttl_minutes)
    except (TypeError, ValueError):
        return _refuse(
            "INVALID_TTL",
            f"ttl_minutes ต้องเป็นจำนวนเต็ม (ได้ {ttl_minutes!r})",
            task_kind=kind,
        )
    if ttl < MIN_TTL_MINUTES or ttl > MAX_TTL_MINUTES:
        return _refuse(
            "INVALID_TTL",
            f"ttl_minutes ต้องอยู่ระหว่าง {MIN_TTL_MINUTES}–{MAX_TTL_MINUTES}",
            task_kind=kind,
        )

    if force and not str(reason or "").strip():
        return _refuse(
            "FORCE_REASON_REQUIRED",
            "force=true ต้องระบุ reason",
            task_kind=kind,
        )

    existing = read_override()
    if existing is not None:
        existing_expires = _parse_moment(existing.get("expires_at"))
        if existing_expires is not None and existing_expires > datetime.now(
            timezone.utc
        ):
            return _refuse(
                "OVERRIDE_ACTIVE",
                "มี override ที่ยังไม่หมดอายุ — revert ก่อนเปลี่ยนใหม่",
                from_model=str(existing.get("model") or "") or None,
                task_kind=kind,
                active_model=existing.get("model"),
                expires_at=existing.get("expires_at"),
            )
        _remove_override()

    lock = _quota_lock()
    lock_reason = str(lock.get("reason") or "")
    if not force and not (
        lock.get("locked") and any(token in lock_reason for token in LOCK_TOKENS)
    ):
        return _refuse(
            "LOCK_REQUIRED",
            "ต้องมี quota lock 429/402 ก่อน apply (หรือ force=true + reason)",
            task_kind=kind,
            lock=lock,
        )

    cutoff = datetime.now(timezone.utc) - timedelta(seconds=THRASH_WINDOW_S)
    recent = [
        row
        for row in _read_log()
        if row.get("action") == "apply"
        and (_parse_moment(row.get("ts")) or cutoff) >= cutoff
    ]
    if len(recent) >= THRASH_LIMIT:
        return _refuse(
            "THRASH_GUARD",
            f"เปลี่ยนโมเดลเกิน {THRASH_LIMIT} ครั้งใน 60 นาที — หยุดก่อน",
            task_kind=kind,
            recent_applies=len(recent),
        )

    route = routes[kind]
    allowed = _allowed_models(routes)
    target = _pick_target(route, str(model or "").strip(), str(lock.get("model") or ""))
    if target is None:
        return _refuse("NO_FALLBACK", "route นี้ไม่มีโมเดลให้สลับ", task_kind=kind)
    if target not in allowed:
        return _refuse(
            "MODEL_NOT_IN_CONFIG",
            f"model '{target}' ไม่อยู่ใน config/model-routing.json — ไม่รับชื่ออิสระ",
            task_kind=kind,
        )

    from_model = None
    if isinstance(existing, dict):
        from_model = str(existing.get("model") or "") or None
    from_model = from_model or (os.environ.get("SOLOCORP_LLM_MODEL") or None)

    moment = datetime.now(timezone.utc)
    document = {
        "schema_version": SCHEMA_VERSION,
        "model": target,
        "provider": target.split("/", 1)[0] if "/" in target else None,
        "task_kind": kind,
        "reason": str(reason or f"{kind} route")[:500],
        "evidence": {
            "lock": lock,
            "source": "llm_quota.json",
            "routing_policy": str(routing_path),
        },
        "previous": {
            "model": from_model,
            "override": existing if isinstance(existing, dict) else None,
        },
        "switched_at": _iso(moment),
        "expires_at": _iso(moment + timedelta(minutes=ttl)),
        "actor": ACTOR,
    }
    written = _write_override(document)
    try:
        _append_log(
            _log_entry(
                "apply",
                from_model=from_model,
                to_model=target,
                reason=document["reason"],
                task_kind=kind,
                forced=bool(force),
            )
        )
    except OSError as exc:
        # The file is the source of truth; a silent log hole is worse than
        # no apply at all, so roll back and report.
        _remove_override()
        return _error("LOG_UNAVAILABLE", f"เขียน log ไม่ได้: {exc}")

    return as_json(
        {
            "status": "ok",
            "applied": True,
            "model": target,
            "task_kind": kind,
            "reason": document["reason"],
            "forced": bool(force),
            "previous_model": from_model,
            "switched_at": document["switched_at"],
            "expires_at": document["expires_at"],
            "path": str(written),
            "actor": ACTOR,
        }
    )


def caio_revert_route(reason: str = "") -> str:
    """Restore the previous override (if any) or remove the file."""

    document = read_override()
    if document is None:
        return _refuse("NO_OVERRIDE", "ไม่มี override ที่ต้อง revert")

    from_model = str(document.get("model") or "") or None
    previous = document.get("previous")
    previous = previous if isinstance(previous, dict) else {}
    previous_override = previous.get("override")
    previous_override = (
        previous_override if isinstance(previous_override, dict) else None
    )

    if (
        previous_override is not None
        and str(previous_override.get("model") or "").strip()
    ):
        _write_override(previous_override)
        to_model = str(previous_override.get("model") or "") or None
        restored = True
    else:
        _remove_override()
        to_model = str(previous.get("model") or "") or None
        restored = False

    try:
        _append_log(
            _log_entry(
                "revert",
                from_model=from_model,
                to_model=to_model,
                reason=str(reason or "manual revert")[:500],
                task_kind=str(document.get("task_kind") or ""),
            )
        )
    except OSError as exc:
        return _error("LOG_UNAVAILABLE", f"เขียน log ไม่ได้: {exc}")

    return as_json(
        {
            "status": "ok",
            "reverted": True,
            "from_model": from_model,
            "to_model": to_model,
            "restored_previous": restored,
            "reason": str(reason or "manual revert"),
            "actor": ACTOR,
        }
    )


def caio_route_status() -> str:
    """Current override, remaining TTL, and the last five switch events."""

    document = read_override()
    recent = _read_log(limit=5)
    path = override_path()
    if document is None:
        return as_json(
            {
                "status": "ok",
                "active": False,
                "override": None,
                "expired": False,
                "remaining_s": 0,
                "path": str(path),
                "recent": recent,
                "runtime": freshness(),
            }
        )

    moment = datetime.now(timezone.utc)
    expires = _parse_moment(document.get("expires_at"))
    expired = expires is None or expires <= moment
    remaining = max(0, int((expires - moment).total_seconds())) if expires else 0
    try:
        mode = oct(path.stat().st_mode & 0o777)
    except OSError:
        mode = ""
    return as_json(
        {
            "status": "ok",
            "active": not expired,
            "expired": expired,
            "remaining_s": remaining,
            "ttl_minutes": _ttl_minutes(document),
            "override": document,
            "path": str(path),
            "mode": mode,
            "recent": recent,
            "runtime": freshness(),
        }
    )


__all__ = [
    "MAX_TTL_MINUTES",
    "MIN_TTL_MINUTES",
    "THRASH_LIMIT",
    "THRASH_WINDOW_S",
    "TOOL_NAMES",
    "active_override",
    "caio_apply_route",
    "caio_revert_route",
    "caio_route_status",
    "log_path",
    "model_in_routing",
    "override_path",
    "read_override",
    "resolve_override_model",
]
