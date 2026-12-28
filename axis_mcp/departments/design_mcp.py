"""Design department MCP — design-only specs, reviews and handoffs.

The Design department owns UX/UI direction: intake briefs, user flows and
information architecture, design-system tokens, screen-level specs, WCAG 2.2 AA
accessibility reviews, design critique and the handoff manifest to CTO /
Engineering. It never writes or edits code, never deploys, never publishes,
never approves and never calls an LLM or any network service: every artifact
is a text file under ``central_bus/design/`` and every output carries
``review_required: true`` so a human decides.

Hard stops (D1 §4): no code writing or code edits, no deployment, no
publishing, no approval, no LLM or network calls, no credentials, no runtime
or evaluator execution.

Tools: department info, design brief, UX flow/IA spec, design-system spec,
UI screen spec, accessibility review, design critique, handoff pack.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from .. import paths
from ..bus_store import as_json
from ..runtime_freshness import freshness

ROOT = Path(__file__).resolve().parent.parent.parent

mcp = MCPServer(
    "design",
    instructions=(
        "SoloCorp Design (ครีเอท) — design-only UX/UI: briefs, user flows, "
        "design-system tokens, screen specs, WCAG 2.2 AA review, critique and "
        "handoff manifests. Writes artifacts under central_bus/design/ and "
        "requires human review. It never writes code, deploys, publishes, "
        "approves, calls an LLM or touches credentials."
    ),
)

SEVERITIES = ("critical", "high", "medium", "low")
HANDOFF_TARGETS = {"cto"}
MAX_ITEMS = 50
MAX_FINDINGS = 200
MAX_LINE = 1000
MAX_ARTIFACT_BYTES = 2 * 1024 * 1024
_TOKEN_RE = re.compile(r"^[a-z][a-z0-9-]{0,63}$")
#: Slug/artifact-id characters: letters and digits (any script), "_" and "-",
#: plus combining marks. Thai vowels/tones are Mn/Mc marks, which ``\w`` does
#: not match — a Thai title must keep its vowels instead of losing them to "-".
_SLUG_MAX = 64
_ARTIFACT_ID_MAX = 120

#: WCAG 2.2 AA criteria a reviewer must cover. Advisory reference only — this
#: server runs no automated check and never declares a page compliant.
WCAG_22_AA_CHECKLIST: tuple[dict[str, str], ...] = (
    {"criterion": "1.1.1", "title": "Non-text Content", "level": "A"},
    {"criterion": "1.3.1", "title": "Info and Relationships", "level": "A"},
    {"criterion": "1.3.4", "title": "Orientation", "level": "AA"},
    {"criterion": "1.4.3", "title": "Contrast (Minimum)", "level": "AA"},
    {"criterion": "1.4.4", "title": "Resize Text", "level": "AA"},
    {"criterion": "1.4.10", "title": "Reflow", "level": "AA"},
    {"criterion": "1.4.11", "title": "Non-text Contrast", "level": "AA"},
    {"criterion": "1.4.12", "title": "Text Spacing", "level": "AA"},
    {"criterion": "2.1.1", "title": "Keyboard", "level": "A"},
    {"criterion": "2.4.3", "title": "Focus Order", "level": "A"},
    {"criterion": "2.4.7", "title": "Focus Visible", "level": "AA"},
    {"criterion": "2.4.11", "title": "Focus Not Obscured (Minimum)", "level": "AA"},
    {"criterion": "2.5.8", "title": "Target Size (Minimum)", "level": "AA"},
    {"criterion": "3.2.6", "title": "Consistent Help", "level": "A"},
    {"criterion": "3.3.2", "title": "Labels or Instructions", "level": "A"},
    {"criterion": "3.3.7", "title": "Redundant Entry", "level": "A"},
    {
        "criterion": "3.3.8",
        "title": "Accessible Authentication (Minimum)",
        "level": "AA",
    },
    {"criterion": "4.1.2", "title": "Name, Role, Value", "level": "A"},
)

#: Filename prefix -> artifact type used by the handoff manifest.
_ARTIFACT_PREFIXES: tuple[tuple[str, str], ...] = (
    ("design-brief-", "design_brief"),
    ("ux-flow-", "ux_flow"),
    ("design-system-", "design_system"),
    ("ui-screen-", "ui_screen"),
    ("a11y-", "accessibility_review"),
    ("critique-", "critique"),
    ("handoff-", "handoff"),
)


class DesignError(ValueError):
    def __init__(self, code: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = extra


def _now() -> datetime:
    override = os.environ.get("SOLOCORP_DESIGN_NOW")
    if override:
        try:
            return datetime.fromisoformat(override.replace("Z", "+00:00"))
        except ValueError:
            pass
    return datetime.now(timezone.utc)


def _design_root() -> Path:
    override = os.environ.get("SOLOCORP_DESIGN_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    return paths.central_bus_dir() / "design"


def _display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(resolved)


def _single_line(value: Any, field: str) -> str:
    """Reject text that could forge structure in a markdown artifact.

    A newline inside a title or field can inject a heading or a fake
    "Status: approved" line, so it is refused instead of being collapsed.
    """

    text = str(value or "").strip()
    if text and (
        len(text.splitlines()) != 1
        or any(unicodedata.category(ch) in {"Cc", "Zl", "Zp"} for ch in text)
    ):
        raise DesignError("invalid_text", f"{field} must be a single line")
    if len(text) > MAX_LINE:
        raise DesignError("text_too_long", f"{field} exceeds {MAX_LINE} characters")
    return text


def _required(value: Any, field: str) -> str:
    text = _single_line(value, field)
    if not text:
        raise DesignError("missing_field", f"{field} is required", field=field)
    return text


def _items(
    value: Any, field: str, *, max_items: int = MAX_ITEMS, split_commas: bool = False
) -> list[str]:
    """Split a list field into single-line items (one per line, or ``;``).

    ``split_commas`` is for short identifier lists (states, screens, copy
    slots); free-text fields such as steps keep commas inside the item.
    """

    raw = str(value or "")
    parts: list[str] = []
    for line in raw.splitlines():
        pieces = line.split(";")
        if split_commas:
            pieces = [piece for chunk in pieces for piece in chunk.split(",")]
        for piece in pieces:
            text = _single_line(piece, field)
            if text:
                parts.append(text)
    if len(parts) > max_items:
        raise DesignError("too_many_items", f"{field} exceeds {max_items} items")
    return parts


def _key_values(
    value: Any, field: str, *, max_items: int = MAX_ITEMS
) -> list[tuple[str, str]]:
    """Parse ``name=value`` (or ``name: value``) token lines, rejecting duplicates."""

    pairs: list[tuple[str, str]] = []
    seen: set[str] = set()
    for item in _items(value, field, max_items=max_items):
        if "=" in item:
            name, _, raw_value = item.partition("=")
        elif ":" in item:
            name, _, raw_value = item.partition(":")
        else:
            raise DesignError(
                "invalid_token", f"{field}: expected name=value, got {item!r}"
            )
        name = name.strip().lower()
        raw_value = raw_value.strip()
        if not _TOKEN_RE.fullmatch(name):
            raise DesignError(
                "invalid_token",
                f"{field}: token name {name!r} must match [a-z][a-z0-9-]",
            )
        if not raw_value:
            raise DesignError("invalid_token", f"{field}: token {name!r} has no value")
        if name in seen:
            raise DesignError("duplicate_token", f"{field}: duplicate token {name!r}")
        seen.add(name)
        pairs.append((name, raw_value))
    return pairs


def _findings(value: Any, field: str) -> list[dict[str, str]]:
    """Parse one finding per line: ``criterion|severity|evidence[|note]``."""

    raw = str(value or "")
    findings: list[dict[str, str]] = []
    for number, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
            continue
        if len(findings) >= MAX_FINDINGS:
            raise DesignError(
                "too_many_findings", f"{field} exceeds {MAX_FINDINGS} findings"
            )
        if len(line) > MAX_LINE:
            raise DesignError(
                "text_too_long", f"{field} line {number} exceeds {MAX_LINE} characters"
            )
        if any(unicodedata.category(ch) in {"Cc", "Zl", "Zp"} for ch in line):
            raise DesignError(
                "invalid_text", f"{field} line {number} contains a control character"
            )
        parts = [part.strip() for part in line.split("|", 3)]
        if len(parts) < 3:
            raise DesignError(
                "invalid_finding",
                f"{field} line {number}: expected 'criterion|severity|evidence[|note]'",
            )
        criterion, severity, evidence = parts[0], parts[1].lower(), parts[2]
        note = parts[3] if len(parts) == 4 else ""
        if not criterion:
            raise DesignError(
                "invalid_finding", f"{field} line {number}: criterion is empty"
            )
        if severity not in SEVERITIES:
            raise DesignError(
                "invalid_severity",
                f"{field} line {number}: severity must be one of: "
                f"{', '.join(SEVERITIES)}",
            )
        if not evidence:
            raise DesignError(
                "missing_evidence", f"{field} line {number}: evidence is required"
            )
        findings.append(
            {
                "criterion": criterion,
                "severity": severity,
                "evidence": evidence,
                "note": note,
            }
        )
    return findings


def _severity_counts(findings: list[dict[str, str]]) -> dict[str, int]:
    counts = {severity: 0 for severity in SEVERITIES}
    for finding in findings:
        counts[finding["severity"]] += 1
    return counts


def _verdict(counts: dict[str, int], total: int) -> str:
    """Deterministic verdict from recorded severities; never an approval."""

    if total == 0:
        return "no_findings_recorded"
    if counts["critical"] or counts["high"]:
        return "block"
    return "revise"


def _is_word_char(ch: str) -> bool:
    return (
        ch.isalnum()
        or ch == "_"
        or unicodedata.category(ch) in {"Mn", "Mc"}
    )


def _slug(value: str, field: str = "title") -> str:
    text = unicodedata.normalize("NFC", (value or "").strip().lower())
    pieces = [ch if _is_word_char(ch) else "-" for ch in text]
    slug = re.sub(r"-{2,}", "-", "".join(pieces)).strip("-_")[: _SLUG_MAX].strip("-_")
    if not slug or not all(_is_word_char(ch) or ch == "-" for ch in slug):
        raise DesignError(
            "invalid_slug", f"{field} must slug to 1-64 letters, digits, '_' or '-'"
        )
    return slug


def _artifact_type(filename: str) -> str:
    for prefix, kind in _ARTIFACT_PREFIXES:
        if filename.startswith(prefix):
            return kind
    return "unknown"


def _write_artifact(subdir: str, filename: str, body: str) -> tuple[Path, str]:
    root = _design_root().resolve()
    directory = (root / subdir).resolve()
    if not directory.is_relative_to(root):
        raise DesignError("invalid_path", f"{subdir} escapes the design root")
    directory.mkdir(parents=True, exist_ok=True)
    path = (directory / filename).resolve()
    if path.parent != directory or not path.is_relative_to(root):
        raise DesignError("invalid_path", f"{filename} escapes the design directory")
    try:
        path.write_text(body, encoding="utf-8")
    except OSError as exc:
        raise DesignError("write_failed", f"{filename}: {type(exc).__name__}") from exc
    return path, hashlib.sha256(body.encode("utf-8")).hexdigest()


def _resolve_artifact(artifact_id: str) -> dict[str, Any]:
    """Find one artifact under the design root by its embedded Artifact ID line."""

    ident = str(artifact_id or "").strip()
    if not (
        3 <= len(ident) <= _ARTIFACT_ID_MAX
        and all(_is_word_char(ch) or ch == "-" for ch in ident)
    ):
        raise DesignError(
            "invalid_artifact_id",
            "artifact id must be 3-120 characters of letters, digits, '_' or '-'",
        )
    root = _design_root().resolve()
    marker = f"**Artifact ID:** {ident}"
    if root.is_dir():
        for path in sorted(root.rglob("*.md")):
            resolved = path.resolve()
            if not resolved.is_relative_to(root) or not resolved.is_file():
                continue
            try:
                if resolved.stat().st_size > MAX_ARTIFACT_BYTES:
                    continue
                text = resolved.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if any(line.strip() == marker for line in text.splitlines()):
                raw = resolved.read_bytes()
                return {
                    "artifact_id": ident,
                    "type": _artifact_type(resolved.name),
                    "path": _display_path(resolved),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "bytes": len(raw),
                }
    raise DesignError(
        "missing_artifact", f"artifact not found: {ident}", missing=[ident]
    )


def _error(code: str, message: str, **extra: Any) -> str:
    return as_json(
        {
            "status": "error",
            "error": code,
            "message": message,
            "review_required": True,
            **extra,
        }
    )


def _reference(artifact_id: str, expected_type: str, field: str) -> dict[str, Any]:
    """Resolve an optional reference and refuse a reference of the wrong type."""

    reference = _resolve_artifact(artifact_id)
    if reference["type"] != expected_type:
        raise DesignError(
            "invalid_reference",
            f"{field} must reference a {expected_type} artifact, "
            f"got {reference['type']}",
        )
    return reference


def _registration() -> dict[str, Any]:
    """Whether Design is registered in the org map and the module registry.

    Read from config at call time (``paths.config_dir()``), never a hardcoded
    snapshot: ``config/departments.json`` (operational entry whose ``mcp`` is
    ``design``) and ``config/module-registry.json`` (module entry ``design``).
    Unreadable config degrades to ``registered: False``.
    """

    config = paths.config_dir()
    department_entry = False
    try:
        org = json.loads((config / "departments.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError):
        org = {}
    if isinstance(org, dict):
        for dept in org.get("operational", []) or []:
            if (
                isinstance(dept, dict)
                and dept.get("id") == "design"
                and dept.get("mcp") == "design"
            ):
                department_entry = True
                break
    module_entry: Any = None
    try:
        registry = json.loads(
            (config / "module-registry.json").read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError, UnicodeError):
        registry = {}
    if isinstance(registry, dict):
        module_entry = registry.get("design")
    module_registered = isinstance(module_entry, dict)
    return {
        "registered": department_entry and module_registered,
        "department_entry": department_entry,
        "module_entry": module_registered,
        "module_status": (
            module_entry.get("status") if isinstance(module_entry, dict) else None
        ),
        "source": "config/departments.json + config/module-registry.json",
        "adr": "decisions/ADR-049-design-department-2026-12-28.md",
    }


@mcp.tool()
def design_department_info() -> str:
    """Head, function profile, specialists, scope, health and hard stops."""

    root = _design_root()
    artifacts = 0
    if root.is_dir():
        artifacts = sum(1 for p in root.rglob("*.md") if p.is_file())
    return as_json(
        {
            "status": "ok",
            "department": "design",
            "runtime": freshness(),
            "head": {
                "id": "design-kreet",
                "name": "ครีเอท (Kreet)",
                "role": "Head of Design — Chief Creative Director",
                "profile": "profiles/08-design/SOUL.md",
            },
            "function_profile": {
                "id": "09-ui-designer",
                "name": "UI Designer (ยูไอดี)",
                "role": "UI/UX design function under Design",
                "profile": "profiles/09-ui-designer/SOUL.md",
            },
            "specialists": [
                {
                    "id": "nak-wijai-ux",
                    "role": "UX research: usability testing, interviews, journey map",
                },
                {
                    "id": "sathapanig-ux",
                    "role": "UX architecture: design tokens, component architecture",
                },
                {
                    "id": "nak-aukbaep-ui",
                    "role": "visual design system, component library, WCAG AA, dev spec",
                },
                {
                    "id": "ui-designer",
                    "role": "pixel-perfect visual design system, responsive framework",
                },
                {
                    "id": "ux-architect",
                    "role": "CSS design system, component hierarchy, light/dark theme",
                },
                {
                    "id": "ux-researcher",
                    "role": "qualitative/quantitative UX research, usability testing",
                },
            ],
            "scope": (
                "design-only: design briefs, UX flows/IA, design-system tokens, "
                "UI screen specs, WCAG 2.2 AA review, design critique, handoff pack"
            ),
            "data_root": "central_bus/design/",
            "health": {
                "data_root": _display_path(root),
                "exists": root.is_dir(),
                "artifacts": artifacts,
            },
            "registration": _registration(),
            "hard_stops": [
                "no code writing or code edits",
                "no deployment",
                "no publishing",
                "no approval",
                "no LLM or network calls",
                "no credentials",
                "no runtime or evaluator execution",
            ],
            "requires_human_review": True,
            "review_required": True,
            "control_rule": (
                "ออกแบบเท่านั้น · ไม่เขียนโค้ด · ไม่ deploy · ไม่ publish · "
                "ไม่อนุมัติ · ไม่เรียก LLM · ไม่แตะ credentials"
            ),
        }
    )


@mcp.tool()
def design_create_brief(
    title: str,
    problem: str,
    users: str,
    constraints: str,
    success_metric: str,
) -> str:
    """Write a design brief artifact — problem, users, constraints, success metric."""

    try:
        values = {
            "title": title,
            "problem": problem,
            "users": users,
            "constraints": constraints,
            "success_metric": success_metric,
        }
        cleaned = {key: _single_line(value, key) for key, value in values.items()}
        missing = [key for key, value in cleaned.items() if not value]
        if missing:
            raise DesignError(
                "missing_field",
                f"required fields missing: {', '.join(missing)}",
                missing=missing,
            )
        slug = _slug(cleaned["title"], "title")
        brief_id = f"design-brief-{slug}-{uuid.uuid4().hex[:8]}"
        created = _now().isoformat()
        body = f"""# Design Brief — {cleaned["title"]}

**Artifact ID:** {brief_id}
**Type:** design_brief
**Status:** draft — review required (not approved)
**Created:** {created}

## Problem

{cleaned["problem"]}

## Users

{cleaned["users"]}

## Constraints

{cleaned["constraints"]}

## Success metric

{cleaned["success_metric"]}

## Guardrails

- Design department is design-only: no code, no deploy, no publish, no approval.
- A human reviewer must confirm this brief before design work continues.
- Next step: `design_ux_flow_spec`, `design_design_system_spec`, `design_ui_screen_spec`.
"""
        path, digest = _write_artifact("briefs", f"{brief_id}.md", body)
        return as_json(
            {
                "status": "ok",
                "brief_id": brief_id,
                "artifact_id": brief_id,
                "path": _display_path(path),
                "sha256": digest,
                "bytes": len(body.encode("utf-8")),
                "approved": False,
                "review_required": True,
                "next": "design_ux_flow_spec / design_ui_screen_spec",
                "runtime": freshness(),
            }
        )
    except DesignError as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def design_ux_flow_spec(
    title: str, steps: str, screens: str = "", brief_id: str = ""
) -> str:
    """Write a user-flow / IA / screen-inventory spec (one step per line)."""

    try:
        title = _required(title, "title")
        step_list = _items(steps, "steps")
        if not step_list:
            raise DesignError("missing_steps", "steps is required (one step per line)")
        screen_list = _items(screens, "screens", split_commas=True)
        reference = (
            _reference(brief_id, "design_brief", "brief_id")
            if str(brief_id or "").strip()
            else None
        )
        slug = _slug(title, "title")
        flow_id = f"ux-flow-{slug}-{uuid.uuid4().hex[:8]}"
        created = _now().isoformat()

        step_lines = "\n".join(
            f"{index}. {step}" for index, step in enumerate(step_list, start=1)
        )
        screen_lines = (
            "\n".join(f"- {screen}" for screen in screen_list)
            if screen_list
            else "- (none listed)"
        )
        brief_block = (
            f"- **Brief:** {reference['artifact_id']} "
            f"(`{reference['path']}`, sha256 `{reference['sha256']}`)"
            if reference
            else "- **Brief:** (not referenced)"
        )
        body = f"""# UX Flow Spec — {title}

**Artifact ID:** {flow_id}
**Type:** ux_flow
**Status:** draft — review required (not approved)
**Created:** {created}

{brief_block}

## Steps

{step_lines}

## Screen inventory / information architecture

{screen_lines}

## Guardrails

- Flow spec only: no code, no deploy, no publish, no approval.
- A human reviewer must confirm the flow before UI work starts.
"""
        path, digest = _write_artifact("flows", f"{flow_id}.md", body)
        return as_json(
            {
                "status": "ok",
                "flow_id": flow_id,
                "artifact_id": flow_id,
                "path": _display_path(path),
                "sha256": digest,
                "bytes": len(body.encode("utf-8")),
                "step_count": len(step_list),
                "screen_count": len(screen_list),
                "brief": reference,
                "approved": False,
                "review_required": True,
                "runtime": freshness(),
            }
        )
    except DesignError as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def design_design_system_spec(
    name: str,
    color_tokens: str,
    typography_tokens: str,
    spacing_tokens: str = "",
    radius_tokens: str = "",
    components: str = "",
) -> str:
    """Write a design-system spec — tokens (color/type/spacing/radius) + components.

    Tokens are one ``name=value`` per line (or ``;`` separated), for example
    ``color-bg=#0b0f14``. Component names are one per line.
    """

    try:
        name = _required(name, "name")
        colors = _key_values(color_tokens, "color_tokens")
        if not colors:
            raise DesignError(
                "missing_tokens", "color_tokens is required (name=value per line)"
            )
        typography = _key_values(typography_tokens, "typography_tokens")
        if not typography:
            raise DesignError(
                "missing_tokens", "typography_tokens is required (name=value per line)"
            )
        spacing = _key_values(spacing_tokens, "spacing_tokens")
        radius = _key_values(radius_tokens, "radius_tokens")
        component_list = _items(components, "components", split_commas=True)
        slug = _slug(name, "name")
        system_id = f"design-system-{slug}-{uuid.uuid4().hex[:8]}"
        created = _now().isoformat()

        def table(rows: list[tuple[str, str]]) -> str:
            if not rows:
                return "| Token | Value |\n|:--|:--|\n| (none set) | — |"
            lines = ["| Token | Value |", "|:--|:--|"]
            lines.extend(f"| `{key}` | `{value}` |" for key, value in rows)
            return "\n".join(lines)

        component_lines = (
            "\n".join(f"- {item}" for item in component_list)
            if component_list
            else "- (none listed)"
        )
        body = f"""# Design System Spec — {name}

**Artifact ID:** {system_id}
**Type:** design_system
**Status:** draft — review required (not approved)
**Created:** {created}

## Color tokens

{table(colors)}

## Typography tokens

{table(typography)}

## Spacing tokens

{table(spacing)}

## Radius tokens

{table(radius)}

## Components

{component_lines}

## Guardrails

- Token and component spec only: no code, no deploy, no publish, no approval.
- Engineering implements; Design does not write or edit code.
"""
        path, digest = _write_artifact("system", f"{system_id}.md", body)
        return as_json(
            {
                "status": "ok",
                "system_id": system_id,
                "artifact_id": system_id,
                "path": _display_path(path),
                "sha256": digest,
                "bytes": len(body.encode("utf-8")),
                "token_counts": {
                    "color": len(colors),
                    "typography": len(typography),
                    "spacing": len(spacing),
                    "radius": len(radius),
                },
                "component_count": len(component_list),
                "approved": False,
                "review_required": True,
                "runtime": freshness(),
            }
        )
    except DesignError as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def design_ui_screen_spec(
    screen_name: str,
    layout: str,
    states: str,
    responsive: str,
    copy_slots: str = "",
    system_id: str = "",
) -> str:
    """Write a screen-level spec — layout, states (must include default), responsive, copy slots."""

    try:
        screen_name = _required(screen_name, "screen_name")
        layout = _required(layout, "layout")
        state_list = _items(states, "states", split_commas=True)
        if not state_list:
            raise DesignError(
                "missing_states",
                "states is required (e.g. default, loading, empty, error)",
            )
        if not any(state.lower() == "default" for state in state_list):
            raise DesignError(
                "missing_default_state",
                "states must include 'default'",
            )
        responsive_list = _items(responsive, "responsive", split_commas=True)
        if not responsive_list:
            raise DesignError(
                "missing_responsive",
                "responsive is required (e.g. mobile=360, tablet=768, desktop=1280)",
            )
        copy_list = _items(copy_slots, "copy_slots", split_commas=True)
        reference = (
            _reference(system_id, "design_system", "system_id")
            if str(system_id or "").strip()
            else None
        )
        slug = _slug(screen_name, "screen_name")
        screen_id = f"ui-screen-{slug}-{uuid.uuid4().hex[:8]}"
        created = _now().isoformat()

        state_lines = "\n".join(f"- {state}" for state in state_list)
        responsive_lines = "\n".join(f"- {item}" for item in responsive_list)
        copy_lines = (
            "\n".join(f"- {slot}" for slot in copy_list)
            if copy_list
            else "- (none listed)"
        )
        system_block = (
            f"- **Design system:** {reference['artifact_id']} "
            f"(`{reference['path']}`, sha256 `{reference['sha256']}`)"
            if reference
            else "- **Design system:** (not referenced)"
        )
        body = f"""# UI Screen Spec — {screen_name}

**Artifact ID:** {screen_id}
**Type:** ui_screen
**Status:** draft — review required (not approved)
**Created:** {created}

{system_block}

## Layout

{layout}

## States

{state_lines}

## Responsive

{responsive_lines}

## Copy slots

{copy_lines}

## Guardrails

- Screen spec only: no code, no deploy, no publish, no approval.
- Engineering implements; Design does not write or edit code.
"""
        path, digest = _write_artifact("screens", f"{screen_id}.md", body)
        return as_json(
            {
                "status": "ok",
                "screen_id": screen_id,
                "artifact_id": screen_id,
                "path": _display_path(path),
                "sha256": digest,
                "bytes": len(body.encode("utf-8")),
                "state_count": len(state_list),
                "responsive_count": len(responsive_list),
                "copy_slot_count": len(copy_list),
                "system": reference,
                "approved": False,
                "review_required": True,
                "runtime": freshness(),
            }
        )
    except DesignError as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def design_accessibility_review(
    target: str, findings: str = "", notes: str = ""
) -> str:
    """Record a WCAG 2.2 AA review — findings as ``criterion|severity|evidence[|note]``.

    No automated check runs here. A review with no findings is reported as
    ``no_findings_recorded`` (never as a pass), and nothing is approved.
    """

    try:
        target = _required(target, "target")
        notes = _single_line(notes, "notes")
        findings_list = _findings(findings, "findings")
        counts = _severity_counts(findings_list)
        verdict = _verdict(counts, len(findings_list))
        slug = _slug(target, "target")
        review_id = f"a11y-{slug}-{uuid.uuid4().hex[:8]}"
        created = _now().isoformat()

        checklist_lines = "\n".join(
            f"| {item['criterion']} | {item['title']} | {item['level']} |"
            for item in WCAG_22_AA_CHECKLIST
        )
        if findings_list:
            finding_lines = "\n".join(
                f"| {item['criterion']} | {item['severity']} | "
                f"{item['evidence']} | {item['note'] or '—'} |"
                for item in findings_list
            )
        else:
            finding_lines = "| (none recorded) | — | — | — |"
        body = f"""# Accessibility Review — {target}

**Artifact ID:** {review_id}
**Type:** accessibility_review
**Status:** review required (not approved)
**Standard:** WCAG 2.2 AA (advisory checklist — no automated check was run)
**Created:** {created}

## Target

{target}

## WCAG 2.2 AA checklist for the reviewer

| Criterion | Title | Level |
|:--|:--|:--|
{checklist_lines}

## Findings

| Criterion | Severity | Evidence | Note |
|:--|:--|:--|:--|
{finding_lines}

## Verdict

- **Verdict:** {verdict}
- **Severity counts:** critical {counts["critical"]} · high {counts["high"]} · medium {counts["medium"]} · low {counts["low"]}
- **Notes:** {notes or "(none)"}

## Guardrails

- Findings are the caller's evidence; this server runs no automated check.
- A human reviewer decides; this review never approves a release.
"""
        path, digest = _write_artifact("reviews", f"{review_id}.md", body)
        return as_json(
            {
                "status": "ok",
                "review_id": review_id,
                "artifact_id": review_id,
                "path": _display_path(path),
                "sha256": digest,
                "bytes": len(body.encode("utf-8")),
                "target": target,
                "standard": "WCAG 2.2 AA",
                "verdict": verdict,
                "severity_counts": counts,
                "findings_count": len(findings_list),
                "findings": findings_list,
                "checklist_size": len(WCAG_22_AA_CHECKLIST),
                "automated_check": False,
                "approved": False,
                "review_required": True,
                "note": (
                    "advisory — no automated check was run; a human reviewer decides"
                ),
                "runtime": freshness(),
            }
        )
    except DesignError as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def design_critique(
    target: str, findings: str = "", system_id: str = "", notes: str = ""
) -> str:
    """Record a design critique — findings as ``area|severity|evidence[|note]``.

    Optionally reference a design-system artifact to record which tokens the
    critique was checked against. Nothing is approved.
    """

    try:
        target = _required(target, "target")
        notes = _single_line(notes, "notes")
        findings_list = _findings(findings, "findings")
        counts = _severity_counts(findings_list)
        verdict = _verdict(counts, len(findings_list))
        reference = (
            _reference(system_id, "design_system", "system_id")
            if str(system_id or "").strip()
            else None
        )
        slug = _slug(target, "target")
        critique_id = f"critique-{slug}-{uuid.uuid4().hex[:8]}"
        created = _now().isoformat()

        if findings_list:
            finding_lines = "\n".join(
                f"| {item['criterion']} | {item['severity']} | "
                f"{item['evidence']} | {item['note'] or '—'} |"
                for item in findings_list
            )
        else:
            finding_lines = "| (none recorded) | — | — | — |"
        tokens_block = (
            f"- **Design system:** {reference['artifact_id']} "
            f"(`{reference['path']}`, sha256 `{reference['sha256']}`)"
            if reference
            else "- **Design system:** (not referenced)"
        )
        body = f"""# Design Critique — {target}

**Artifact ID:** {critique_id}
**Type:** critique
**Status:** review required (not approved)
**Created:** {created}

## Target

{target}

{tokens_block}

## Findings

| Area | Severity | Evidence | Note |
|:--|:--|:--|:--|
{finding_lines}

## Verdict

- **Verdict:** {verdict}
- **Severity counts:** critical {counts["critical"]} · high {counts["high"]} · medium {counts["medium"]} · low {counts["low"]}
- **Notes:** {notes or "(none)"}

## Guardrails

- Critique only: no code, no deploy, no publish, no approval.
- A human reviewer decides what to change.
"""
        path, digest = _write_artifact("reviews", f"{critique_id}.md", body)
        return as_json(
            {
                "status": "ok",
                "critique_id": critique_id,
                "artifact_id": critique_id,
                "path": _display_path(path),
                "sha256": digest,
                "bytes": len(body.encode("utf-8")),
                "target": target,
                "verdict": verdict,
                "severity_counts": counts,
                "findings_count": len(findings_list),
                "findings": findings_list,
                "tokens_checked": reference,
                "approved": False,
                "review_required": True,
                "runtime": freshness(),
            }
        )
    except DesignError as exc:
        return _error(exc.code, exc.message, **exc.extra)


@mcp.tool()
def design_handoff_pack(
    work_id: str,
    summary: str,
    artifact_ids: str,
    handoff_to: str = "cto",
) -> str:
    """Package existing design artifacts into a handoff manifest for CTO.

    Artifact ids are the ids returned by the design tools (one per line or
    comma/semicolon separated). Every id must resolve under central_bus/design
    or the pack is refused. Nothing is published or approved.
    """

    try:
        work_id = _required(work_id, "work_id")
        summary = _required(summary, "summary")
        target = _single_line(handoff_to, "handoff_to").lower() or "cto"
        if target not in HANDOFF_TARGETS:
            raise DesignError(
                "invalid_handoff_target",
                f"handoff_to must be one of: {', '.join(sorted(HANDOFF_TARGETS))}",
            )
        raw_ids = re.split(r"[\s,;]+", str(artifact_ids or "").strip())
        requested: list[str] = []
        for item in raw_ids:
            ident = item.strip()
            if ident and ident not in requested:
                requested.append(ident)
        if not requested:
            raise DesignError(
                "missing_artifacts", "artifact_ids is required (at least one id)"
            )
        if len(requested) > MAX_ITEMS:
            raise DesignError(
                "too_many_items", f"artifact_ids exceeds {MAX_ITEMS} items"
            )

        manifest: list[dict[str, Any]] = []
        missing: list[str] = []
        for ident in requested:
            try:
                manifest.append(_resolve_artifact(ident))
            except DesignError as exc:
                if exc.code == "missing_artifact":
                    missing.append(ident)
                else:
                    raise
        if missing:
            raise DesignError(
                "missing_artifact",
                f"artifacts not found: {', '.join(missing)}",
                missing=missing,
            )

        slug = _slug(work_id, "work_id")
        handoff_id = f"handoff-{slug}-{uuid.uuid4().hex[:8]}"
        created = _now().isoformat()
        manifest_lines = "\n".join(
            f"| {item['artifact_id']} | {item['type']} | `{item['path']}` | "
            f"`{item['sha256']}` | {item['bytes']} |"
            for item in manifest
        )
        body = f"""# Design Handoff — {work_id}

**Artifact ID:** {handoff_id}
**Type:** handoff
**Status:** ready for {target.upper()} review — not approved, not published
**Handoff to:** {target}
**Created:** {created}

## Summary

{summary}

## Artifact manifest

| Artifact ID | Type | Path | SHA-256 | Bytes |
|:--|:--|:--|:--|:--|
{manifest_lines}

## Guardrails

- Handoff manifest only: no code, no deploy, no publish, no approval.
- Engineering implements; Design does not write or edit code.
- A human reviewer must confirm this handoff before implementation starts.
"""
        path, digest = _write_artifact("handoffs", f"{handoff_id}.md", body)
        return as_json(
            {
                "status": "ok",
                "handoff_id": handoff_id,
                "artifact_id": handoff_id,
                "path": _display_path(path),
                "sha256": digest,
                "bytes": len(body.encode("utf-8")),
                "handoff_to": target,
                "artifacts": manifest,
                "artifact_count": len(manifest),
                "approved": False,
                "published": False,
                "review_required": True,
                "runtime": freshness(),
            }
        )
    except DesignError as exc:
        return _error(exc.code, exc.message, **exc.extra)


if __name__ == "__main__":
    mcp.run()
