"""Read-only loaders for department profiles.

One source of truth for the generic department MCP: ``profiles/INDEX.md`` for
identity and scope (the roster the human maintains), and the agent ``SOUL.md``
files on disk for the team. Nothing here invents a department, a head, or an
agent — a missing profile is reported as missing.

The parsers are deliberately tolerant: INDEX.md is hand-written Markdown, so a
row that does not match the expected shape is skipped rather than raising.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from ..runtime_freshness import freshness
from .. import paths
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
PROFILES_DIR = ROOT / "profiles"
INDEX_PATH = PROFILES_DIR / "INDEX.md"
# Runtime files follow the data root, so an installed package reads the same
# registry/state the app wrote instead of a stale copy inside site-packages.
REGISTRY_PATH = paths.config_dir() / "module-registry.json"
BUS_ROOT = paths.central_bus_dir()

# ``| `06-product` | **Product** | [โปรดัค](06-product/SOUL.md) | Feature Roadmap | Active |``
_HEAD_ROW = re.compile(
    r"^\|\s*`(?P<id>\d{2}-[a-z0-9-]+)`\s*\|\s*\*{0,2}(?P<name>[^|*]+)\*{0,2}\s*\|"
    r"\s*\[(?P<head>[^\]]+)\]\((?P<href>[^)]+)\)\s*\|"
    r"\s*(?P<scope>[^|]*)\|\s*(?P<status>[^|]*)\|",
    re.MULTILINE,
)
_TITLE = re.compile(r"^#\s+(.+)$", re.MULTILINE)
_INLINE_NAME = re.compile(r"\*\*ชื่อ:\*\*\s*([^\n*]+)")

# Modules that already expose a real, dedicated department MCP. The generic
# server reports this so a caller knows to use the dedicated tools instead of
# expecting department-specific behaviour here.
DEDICATED_MODULES: dict[str, str] = {
    "15-content-creator": "content-creator",
    "06-product": "product",
    "13-legal": "legal",
    # Design has its own department MCP (ADR-049, 2026-12-28): 08-design is
    # the head and 09-ui-designer is its function profile.
    "08-design": "design",
    "09-ui-designer": "design",
    # Owner 2026-11-30 (ADR-041): every tech function lives inside CTO.
    # The standalone engineering/qa MCPs are retired; these profiles resolve to
    # the cto module so their status is checked against the real owner.
    "05-architect": "cto",
    "07-engineering": "cto",
    "10-qa": "cto",
    "16-neteng": "cto",
    "17-cybersec": "cto",
    "cto": "cto",
    "01-ceo": "solocorp",
    "02-coo": "coo",
    "02-cfo": "cfo",
}

# Profile -> classification in config/departments.json (single source of truth).
_DEPT_MAP_PATH = ROOT / "config" / "departments.json"


def classification_for(profile: str) -> dict[str, str]:
    """Return {kind, owner} for a profile dir: operational/planned/function/support.

    Never raises: a missing or unreadable map returns {"kind": "unknown"} so the
    runtime can report the gap instead of crashing.
    """

    import json as _json

    try:
        document = _json.loads(_DEPT_MAP_PATH.read_text(encoding="utf-8"))
    except (OSError, _json.JSONDecodeError, UnicodeError):
        return {"kind": "unknown", "owner": ""}

    for dept in document.get("operational", []):
        if profile == dept.get("head_profile"):
            return {"kind": "operational", "owner": dept["id"]}
        if profile in dept.get("function_profiles", []):
            return {"kind": "function", "owner": dept["id"]}
    for dept in document.get("planned", []):
        if profile == dept.get("head_profile"):
            return {"kind": "planned", "owner": dept["id"]}
    for layer in document.get("support_layers", []):
        if profile in layer.get("profiles", []):
            return {"kind": "support", "owner": layer["layer"]}
    return {"kind": "unclassified", "owner": ""}


def _clean(text: str) -> str:
    return " ".join(text.split()).strip()


def _strip_emoji(text: str) -> str:
    return "".join(ch for ch in text if ord(ch) < 0x1F000).strip()


def index_rows() -> list[dict[str, str]]:
    """Parse the department table in ``profiles/INDEX.md``."""

    if not INDEX_PATH.exists():
        return []
    text = INDEX_PATH.read_text(encoding="utf-8")
    rows: list[dict[str, str]] = []
    for match in _HEAD_ROW.finditer(text):
        head = _clean(match.group("head"))
        # "เทอโบ ไชยศรีรัมย์ (Turbo)" -> keep the full label, drop the latin alias
        rows.append(
            {
                "id": match.group("id"),
                "name": _strip_emoji(_clean(match.group("name"))),
                "head": head,
                "profile": match.group("href").strip(),
                "scope": _clean(match.group("scope")),
                "status": _strip_emoji(_clean(match.group("status"))),
            }
        )
    return rows


def head_soul(directory: Path) -> Path | None:
    """The department head's SOUL file.

    Most departments ship ``SOUL.md``; ``profiles/cto`` ships ``CTO.SOUL.md``.
    Both are the head's identity — the loader accepts either instead of
    silently dropping the directory from the roster (it did, until 2026-11-30).
    """

    plain = directory / "SOUL.md"
    if plain.is_file():
        return plain
    candidates = sorted(directory.glob("*.SOUL.md"))
    return candidates[0] if candidates else None


def list_departments() -> list[dict[str, Any]]:
    """Every directory under ``profiles/`` that has a head SOUL, enriched.

    An installed package ships no ``profiles/`` tree (org identity files are
    repo material, not wheel payload). Returning an empty roster is the honest
    answer there: the caller gets "no departments" instead of a crash, and the
    module keeps its other tools usable.
    """

    if not PROFILES_DIR.is_dir():
        return []

    by_id = {row["id"]: row for row in index_rows()}
    departments: list[dict[str, Any]] = []
    for directory in sorted(PROFILES_DIR.iterdir()):
        if not directory.is_dir():
            continue
        soul = head_soul(directory)
        if soul is None:
            continue
        row = by_id.get(directory.name, {})
        departments.append(
            {
                "id": directory.name,
                "name": row.get("name") or directory.name,
                "head": row.get("head") or _head_from_soul(soul),
                "scope": row.get("scope", ""),
                "status": row.get("status", "unknown"),
                "profile": row.get("profile") or _relative(soul),
                "has_index_row": bool(row),
            }
        )
    return departments


def by_id(dept: str) -> dict[str, Any] | None:
    for entry in list_departments():
        if entry["id"] == dept:
            return entry
    return None


def _head_from_soul(soul: Path) -> str:
    text = soul.read_text(encoding="utf-8", errors="replace")[:2000]
    inline = _INLINE_NAME.search(text)
    if inline:
        return _clean(inline.group(1))
    title = _TITLE.search(text)
    if title:
        return _clean(title.group(1)).split("—")[0].strip()
    return ""


def agents_for(dept: str) -> list[dict[str, str]]:
    """Agent SOUL files under the department (the head's SOUL.md excluded)."""

    directory = PROFILES_DIR / dept
    if not directory.is_dir():
        return []
    head = head_soul(directory)
    agents: list[dict[str, str]] = []
    for soul in sorted(directory.rglob("*.SOUL.md")):
        if head is not None and soul == head:
            continue
        agents.append(
            {
                "name": _head_from_soul(soul),
                "file": _relative(soul),
                "slug": soul.name.removesuffix(".SOUL.md"),
            }
        )
    return agents


def module_for(dept: str) -> str | None:
    """Registered module id that owns this department, if any."""

    if dept in DEDICATED_MODULES:
        return DEDICATED_MODULES[dept]
    return None


def registry_state(dept: str) -> dict[str, Any] | None:
    """Runtime observation for this department's module (never raises)."""

    import json

    module_id = module_for(dept)
    if module_id is None:
        return None
    state_path = BUS_ROOT / "module-registry.state.json"
    try:
        document = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError):
        return None
    entry = document.get(module_id) if isinstance(document, dict) else None
    return entry if isinstance(entry, dict) else None


def bus_summary(dept: str) -> dict[str, Any]:
    """Files this department owns on the Central Bus (Data Layer)."""

    directory = BUS_ROOT / dept
    if not directory.is_dir():
        return {
            "dir": _relative(directory),
            "exists": False,
            "files": 0,
            "newest": None,
        }
    files = [p for p in directory.iterdir() if p.is_file()]
    newest = max(files, key=lambda p: p.stat().st_mtime, default=None)
    age_hours = None
    if newest is not None:
        age_hours = round(
            (
                datetime.now(timezone.utc)
                - datetime.fromtimestamp(newest.stat().st_mtime, tz=timezone.utc)
            ).total_seconds()
            / 3600,
            1,
        )
    return {
        "dir": _relative(directory),
        "exists": True,
        "files": len(files),
        "newest": newest.name if newest else None,
        "newest_age_hours": age_hours,
    }


def org_view() -> dict[str, Any]:
    """The org model as the runtime should present it (ADR-041).

    ``list_departments()`` answers "which profile directories exist"; this
    answers "which departments operate, which are planned, and what sits under
    each head". The bridge MCP uses this so it stops calling 21 profiles
    "departments".
    """

    import json

    try:
        document = json.loads(Path(_DEPT_MAP_PATH).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError) as exc:
        return {
            "status": "error",
            "error": "org_map_unavailable",
            "message": f"{type(exc).__name__}: {exc}",
        }

    def head_of(profile: str) -> str:
        entry = by_id(profile)
        return entry["head"] if entry else profile

    operational = []
    for dept in document.get("operational", []):
        operational.append(
            {
                "id": dept["id"],
                "name": dept.get("name", dept["id"]),
                "head": dept.get("head", ""),
                "mcp": dept.get("mcp"),
                "certification": dept.get("certification", ""),
                "functions": [
                    {"profile": profile, "head": head_of(profile)}
                    for profile in dept.get("function_profiles", [])
                ],
            }
        )
    planned = [
        {
            "id": dept["id"],
            "name": dept.get("name", dept["id"]),
            "head": dept.get("head", ""),
            "mcp": None,
        }
        for dept in document.get("planned", [])
    ]
    return {
        "status": "ok",
        "model": "1 MCP = 1 department (ADR-041)",
        "source": _relative(Path(_DEPT_MAP_PATH)),
        "operational": operational,
        "planned": planned,
        "support_layers": document.get("support_layers", []),
        "bridges": document.get("bridges", []),
        "count": {"operational": len(operational), "planned": len(planned)},
        "runtime": freshness(),
    }


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)
