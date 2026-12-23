"""Config loader for cto-mcp — fail-closed.

``cto.config.json`` (schema ``cto-mcp.config/1``) is required. A missing,
unreadable, or malformed config is a ``ConfigError`` — never a silent default.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA = "cto-mcp.config/1"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


class ConfigError(ValueError):
    """The configuration is missing, unreadable, or violates the schema."""


@dataclass
class Config:
    path: Path
    root: Path
    storage_rel: str
    safety: dict[str, Any] = field(default_factory=dict)
    suites: dict[str, dict[str, Any]] = field(default_factory=dict)
    gates: dict[str, Any] = field(default_factory=dict)
    veto: dict[str, Any] = field(default_factory=dict)
    runner: list[str] = field(default_factory=list)


def load_config(path: str | Path) -> Config:
    """Read and validate a cto-mcp config file. Raises ConfigError on any problem."""

    p = Path(path).expanduser()
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"config not found: {p}") from None
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ConfigError(f"config unreadable: {p}: {exc}") from None
    if not isinstance(raw, dict):
        raise ConfigError("config must be a JSON object")
    if raw.get("schema") != SCHEMA:
        raise ConfigError(f"config schema must be {SCHEMA!r}")

    root_raw = raw.get("root", ".")
    if not isinstance(root_raw, str) or not root_raw.strip():
        raise ConfigError("root must be a non-empty string")
    root_path = Path(root_raw).expanduser()
    root = (
        root_path if root_path.is_absolute() else (p.resolve().parent / root_path)
    ).resolve()
    if not root.is_dir():
        raise ConfigError(f"root is not a directory: {root}")

    storage_rel = raw.get("storage", ".cto-mcp")
    if not isinstance(storage_rel, str) or not storage_rel.strip():
        raise ConfigError("storage must be a non-empty string")
    if Path(storage_rel).is_absolute() or ".." in Path(storage_rel).parts:
        raise ConfigError("storage must be a relative path inside root")

    safety = raw.get("safety", {})
    if not isinstance(safety, dict):
        raise ConfigError("safety must be an object")

    test_run = raw.get("test_run", {})
    if not isinstance(test_run, dict):
        raise ConfigError("test_run must be an object")
    suites_raw = test_run.get("suites", {})
    if not isinstance(suites_raw, dict):
        raise ConfigError("test_run.suites must be an object")

    suites: dict[str, dict[str, Any]] = {}
    for sid, spec in suites_raw.items():
        if not isinstance(sid, str) or not ID_RE.fullmatch(sid):
            raise ConfigError(
                f"invalid suite id: {sid!r} (1-64 chars of [A-Za-z0-9_.-])"
            )
        if not isinstance(spec, dict):
            raise ConfigError(f"suite {sid!r} must be an object")
        paths = spec.get("paths")
        if (
            not isinstance(paths, list)
            or not paths
            or not all(isinstance(x, str) and x.strip() for x in paths)
        ):
            raise ConfigError(f"suite {sid!r} needs a non-empty list of string paths")
        for rel in paths:
            pp = Path(rel)
            if pp.is_absolute() or ".." in pp.parts:
                raise ConfigError(f"suite {sid!r} path escapes root: {rel!r}")
        timeout = spec.get("timeout_seconds")
        if timeout is not None and (
            not isinstance(timeout, (int, float))
            or isinstance(timeout, bool)
            or timeout <= 0
        ):
            raise ConfigError(
                f"suite {sid!r} timeout_seconds must be a positive number"
            )
        suites[sid] = spec

    runner_raw = test_run.get("runner", [])
    if not isinstance(runner_raw, list) or not all(
        isinstance(x, str) for x in runner_raw
    ):
        raise ConfigError("test_run.runner must be a list of strings")

    gates = raw.get("gates", {})
    if not isinstance(gates, dict):
        raise ConfigError("gates must be an object")
    veto = raw.get("veto", {})
    if not isinstance(veto, dict):
        raise ConfigError("veto must be an object")

    return Config(
        path=p.resolve(),
        root=root,
        storage_rel=storage_rel,
        safety=safety,
        suites=suites,
        gates=gates,
        veto=veto,
        runner=list(runner_raw),
    )
