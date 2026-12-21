#!/usr/bin/env python3
"""Bootstrap an outsider clone to run the AXIS OpenCode path (Rung 1).

Run from anywhere after ``git clone``::

    python3 scripts/setup-outside.py

What it does (idempotent, never deletes anything):

1. Creates ``.venv`` if missing and installs ``requirements.txt`` (skipped when
   the venv already imports the runtime stack, or with ``--skip-install``).
2. Localizes the host-specific repo path in ``opencode.jsonc``::

       /data/projects/Lab-solocorp-os2.4/.venv/bin/python3 -> <this clone>/.venv/bin/python3
       /data/projects/Lab-solocorp-os2.4/sales              -> <this clone>/sales

   The paths stay **absolute** on purpose: the Worktree MCP Contract
   (docs/runbooks/WORKTREE-MCP-CONTRACT.md) requires absolute python paths
   because a relative ``.venv/bin/python3`` breaks when OpenCode's session cwd
   is not the repo root. The config is still portable — this script writes the
   absolute path of *your* checkout.
3. Disables the two external-private MCP servers (``legal-new`` -> axis-legal-mcp,
   ``sales-new`` -> axis-sales-mcp) in a gitignored ``.opencode/opencode.json``
   override when the external repo directory is not present on this machine.
   If you actually have those repos at the configured path, nothing changes.
4. Verifies the resulting ``opencode.jsonc`` still parses as JSONC.

Safe on the AXIS host: the repo path already matches and both external repos
exist, so the run changes nothing.

Usage:
    python3 scripts/setup-outside.py [--dry-run] [--skip-install] [--no-disable-external]

Exit codes: 0 = ok · 1 = failed check · 2 = bad usage
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

REPO = Path(__file__).resolve().parent.parent
VENV = REPO / ".venv"
CONFIG = REPO / "opencode.jsonc"
VALIDATOR = REPO / "scripts" / "validate-opencode-config.py"
BUNDLED_ROOT = "/data/projects/Lab-solocorp-os2.4"
EXTERNAL_SERVERS = ("legal-new", "sales-new")
IMPORT_PROBE = (
    "import fastapi, mcp, dotenv, yaml, jsonschema, typer, rich, "
    "aiosqlite, numpy, git, tomli_w, jinja2, uvicorn, pydantic_settings"
)


def _fail(msg: str) -> int:
    print(f"❌ {msg}", file=sys.stderr)
    return 1


def _strip_jsonc() -> Callable[[str], str]:
    """Load ``strip_jsonc`` from the repo's config validator (single source)."""
    spec = importlib.util.spec_from_file_location(
        "axis_validate_opencode_config", VALIDATOR
    )
    if not spec or not spec.loader:
        raise FileNotFoundError(f"cannot load {VALIDATOR}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.strip_jsonc


def _json_escaped(value: str) -> str:
    """Escape a path for embedding inside a JSON string literal."""
    return json.dumps(value, ensure_ascii=False)[1:-1]


def _venv_python() -> Path | None:
    for rel in ("bin/python3", "bin/python", "Scripts/python.exe"):
        candidate = VENV / rel
        if candidate.exists():
            return candidate
    return None


def _probe_imports(py: Path) -> bool:
    proc = subprocess.run([str(py), "-c", IMPORT_PROBE], capture_output=True, text=True)
    return proc.returncode == 0


def _ensure_venv(dry_run: bool, skip_install: bool) -> tuple[Path | None, int]:
    py = _venv_python()
    if py is None:
        if dry_run:
            print(f"dry-run: would create {VENV} (python3 -m venv)")
            return None, 0
        print(f"→ creating {VENV} ...")
        proc = subprocess.run([sys.executable, "-m", "venv", str(VENV)])
        if proc.returncode != 0:
            print("❌ python3 -m venv failed", file=sys.stderr)
            return None, 1
        py = _venv_python()
        if py is None:
            print(
                f"❌ {VENV} created but no python executable found inside",
                file=sys.stderr,
            )
            return None, 1

    if skip_install:
        print(f"→ {py} present (dependencies check skipped: --skip-install)")
        return py, 0

    if _probe_imports(py):
        print(f"→ {py} already imports the runtime stack — skipping pip install")
        return py, 0

    if dry_run:
        print("dry-run: would run pip install -r requirements.txt")
        return py, 0

    print("→ installing requirements.txt ...")
    proc = subprocess.run(
        [
            str(py),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "-r",
            str(REPO / "requirements.txt"),
        ]
    )
    if proc.returncode != 0:
        print("❌ pip install -r requirements.txt failed", file=sys.stderr)
        return py, 1
    if not _probe_imports(py):
        print("❌ runtime imports still failing after pip install", file=sys.stderr)
        return py, 1
    return py, 0


def _localize_config(
    dry_run: bool, strip_jsonc: Callable[[str], str], no_disable_external: bool
) -> int:
    if not CONFIG.is_file():
        return _fail(f"opencode.jsonc not found at {CONFIG}")

    text = CONFIG.read_text(encoding="utf-8")
    py_rel = ".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python3"
    old_py = f"{BUNDLED_ROOT}/.venv/bin/python3"
    new_py = str(REPO / py_rel)
    old_root = BUNDLED_ROOT
    new_root = str(REPO)

    updated = text.replace(_json_escaped(old_py), _json_escaped(new_py))
    after_py = updated
    updated = updated.replace(_json_escaped(old_root), _json_escaped(new_root))

    if updated != text:
        n_py = text.count(_json_escaped(old_py))
        n_ws = after_py.count(_json_escaped(old_root))
        print(
            f"→ localizing opencode.jsonc: {n_py} python path(s), "
            f"{n_ws} workspace/path reference(s) -> {new_root}"
        )
        if dry_run:
            print("dry-run: would rewrite opencode.jsonc")
        else:
            backup = CONFIG.with_name(
                f"opencode.jsonc.bak-{time.strftime('%Y%m%d%H%M%S')}"
            )
            backup.write_text(text, encoding="utf-8")
            tmp = CONFIG.with_name(f".opencode.jsonc.tmp-{os.getpid()}")
            tmp.write_text(updated, encoding="utf-8")
            tmp.replace(CONFIG)
            print(f"  wrote {CONFIG.name} (backup: {backup.name})")
    else:
        print(f"→ opencode.jsonc already points at {new_root} — no rewrite needed")

    # Verify the result parses (dry-run checks the would-be text too).
    try:
        cfg = json.loads(strip_jsonc(updated))
    except Exception as exc:  # noqa: BLE001
        return _fail(f"opencode.jsonc does not parse after localization: {exc}")
    servers = cfg.get("mcp", {}).get("servers", {})
    if not isinstance(servers, dict) or not servers:
        return _fail("opencode.jsonc has no mcp.servers after localization")
    print(f"→ opencode.jsonc parses OK ({len(servers)} MCP server entries)")

    return _disable_missing_external(servers, dry_run, no_disable_external)


def _disable_missing_external(
    servers: dict, dry_run: bool, no_disable_external: bool
) -> int:
    if no_disable_external:
        print("→ external MCP check skipped (--no-disable-external)")
        return 0

    missing: dict[str, dict] = {}
    for name in EXTERNAL_SERVERS:
        entry = servers.get(name)
        if not isinstance(entry, dict) or entry.get("disabled") is True:
            continue
        cwd = entry.get("cwd")
        if not cwd or not Path(cwd).expanduser().is_dir():
            missing[name] = entry

    if not missing:
        print("→ external MCP dirs (legal-new, sales-new) present — nothing to disable")
        return 0

    for name, entry in sorted(missing.items()):
        print(
            f"→ {name}: cwd {entry.get('cwd')!r} not found on this machine "
            "— disabling in local override .opencode/opencode.json"
        )

    override_path = REPO / ".opencode" / "opencode.json"
    override: dict = {}
    if override_path.is_file():
        try:
            override = json.loads(override_path.read_text(encoding="utf-8"))
            if not isinstance(override, dict):
                return _fail(f"{override_path} is not a JSON object — fix or remove it")
        except json.JSONDecodeError as exc:
            return _fail(
                f"{override_path} is not valid JSON ({exc}) — not overwriting it"
            )

    override.setdefault("mcp", {}).setdefault("servers", {})
    for name, entry in missing.items():
        override["mcp"]["servers"][name] = {**entry, "disabled": True}

    rendered = json.dumps(override, ensure_ascii=False, indent=2) + "\n"
    if dry_run:
        print(
            "dry-run: would write .opencode/opencode.json disabling:",
            ", ".join(sorted(missing)),
        )
        return 0
    if (
        override_path.is_file()
        and override_path.read_text(encoding="utf-8") == rendered
    ):
        print(f"  {override_path.relative_to(REPO)} already up to date")
        return 0

    override_path.parent.mkdir(parents=True, exist_ok=True)
    override_path.write_text(rendered, encoding="utf-8")
    print(
        f"  wrote {override_path.relative_to(REPO)} (gitignored) — "
        "delete it later if you install those external repos"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bootstrap an outsider clone for the AXIS OpenCode path"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="show what would change, write nothing"
    )
    parser.add_argument(
        "--skip-install",
        action="store_true",
        help="do not pip install requirements.txt",
    )
    parser.add_argument(
        "--no-disable-external",
        action="store_true",
        help="keep legal-new / sales-new enabled even when their repo dirs are absent",
    )
    args = parser.parse_args(argv)

    print(f"AXIS outsider setup — repo: {REPO}")
    if os.name == "nt":
        print(
            "⚠️  Windows: the opencode.jsonc command paths assume POSIX (bin/python3)."
        )
        print(
            "   Use Git Bash/WSL or edit the python path to .venv\\Scripts\\python.exe."
        )
    if sys.version_info < (3, 10):
        return _fail(f"Python 3.10+ required (found {sys.version.split()[0]})")

    try:
        strip_jsonc = _strip_jsonc()
    except Exception as exc:  # noqa: BLE001
        return _fail(f"cannot load {VALIDATOR}: {exc}")

    _py, rc = _ensure_venv(args.dry_run, args.skip_install)
    if rc != 0:
        return rc

    rc = _localize_config(args.dry_run, strip_jsonc, args.no_disable_external)
    if rc != 0:
        return rc

    if not (REPO / ".env").exists() and (REPO / ".env.example").exists():
        print(
            "note: no .env yet — optional for the OpenCode path (cp .env.example .env only if you add your own keys)"
        )

    print("")
    print("✅ setup done" + (" (dry-run — nothing written)" if args.dry_run else ""))
    print("Next:")
    print(f"  1) cd {REPO}")
    print(
        "  2) opencode mcp list        # 10 in-repo AXIS servers registered (9 connect; outreach disabled by default); legal-new/sales-new show disabled if absent"
    )
    print('  3) opencode "@ceo-turbo สวัสดี"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
