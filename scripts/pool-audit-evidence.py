#!/usr/bin/env python3
"""Read-only evidence for POOL-AUDIT-D1 ("pool": true on OpenCode 2.5.1).

Reproduces the facts the audit rests on. Nothing here writes a file, restarts
an MCP process, connects to the host or touches opencode.db:

1. Pool key per location — mirrors the local-server branch of OpenCode 2.5.1's
   pool key (`Hu` in the bundled CLI): type, timeout, protocol, command,
   **resolved absolute cwd**, environment hash, clientInfo/skills/apps.
   With `"cwd": "."` the resolved cwd is the session directory, so the key
   differs per location.
2. Config diff across locations — per-server protocol pin / extra servers.
3. Location data root of each checkout — `axis_mcp.paths.data_root()` is the
   code checkout root (import-time), i.e. location-bound.
4. Live axis_mcp process count per realpath cwd (read-only /proc scan).
5. Warm connect latency from the OpenCode log (last `mcp connected` rows).

Usage:
    PYTHONPATH=. .venv/bin/python3 scripts/pool-audit-evidence.py [--json]
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LOCATIONS = [
    "/data/projects/Lab-solocorp-os2.4",
    "/home/drsolodev/.local/share/opencode/worktree/e64046/stellar-comet",
    "/home/drsolodev/.local/share/opencode/worktree/e64046/witty-otter",
    str(PROJECT_ROOT),
]
OPENCODE_LOG = Path.home() / ".local/share/opencode/log/opencode.log"


def strip_jsonc(text: str) -> str:
    out: list[str] = []
    i, in_string, escaped = 0, False, False
    while i < len(text):
        ch = text[i]
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < len(text) and text[i + 1] == "/":
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def load_mcp_servers(config_path: Path) -> dict[str, dict]:
    data = json.loads(strip_jsonc(config_path.read_text(encoding="utf-8")))
    return data.get("mcp", {}).get("servers", {})


def resolve_cwd(directory: str, cwd: str | None) -> str:
    """McpStdio.resolveCwd: `cwd ? path.resolve(directory, cwd) : directory`."""

    if not cwd:
        return directory
    return str((Path(directory) / cwd).resolve())


def pool_key_payload(
    server: dict,
    directory: str,
    *,
    client_info: dict | None = None,
    skills: bool = False,
    apps: bool = False,
) -> dict:
    """The local-server pool key payload (OpenCode 2.5.1 `Hu` / `$B`)."""

    timeout = server.get("timeout") or {}
    return {
        "clientInfo": client_info or {"name": "opencode", "version": "unknown"},
        "skills": skills,
        "apps": apps,
        "type": server.get("type"),
        "timeout": {
            "startup": timeout.get("startup"),
            "catalog": timeout.get("catalog"),
            "execution": timeout.get("execution"),
        },
        "protocol": server.get("protocol") or "auto",
        "disabled": None,
        "pool": None,
        "plane": "host",
        "command": server.get("command"),
        "cwd": resolve_cwd(directory, server.get("cwd")),
        "environment": None,  # env is absent on all 10 axis servers
        "codemode": None,
    }


def pool_key(server: dict, directory: str) -> str:
    payload = pool_key_payload(server, directory)
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def config_matrix(locations: list[str]) -> dict:
    per_loc = {}
    for loc in locations:
        path = Path(loc) / "opencode.jsonc"
        if not path.is_file():
            per_loc[loc] = None
            continue
        per_loc[loc] = load_mcp_servers(path)
    names = sorted({n for servers in per_loc.values() if servers for n in servers})
    rows = {}
    for name in names:
        rows[name] = {
            loc: (
                None
                if servers is None
                else {
                    "present": name in servers,
                    "protocol": servers[name].get("protocol")
                    if name in servers
                    else None,
                    "disabled": servers[name].get("disabled")
                    if name in servers
                    else None,
                    "pool": servers[name].get("pool") if name in servers else None,
                }
            )
            for loc, servers in per_loc.items()
        }
    return {
        "server_count": {loc: (len(s) if s else 0) for loc, s in per_loc.items()},
        "servers": rows,
    }


def key_table(locations: list[str], server_name: str = "axis-status") -> dict:
    keys: dict[str, dict] = {}
    for loc in locations:
        path = Path(loc) / "opencode.jsonc"
        if not path.is_file():
            continue
        servers = load_mcp_servers(path)
        if server_name not in servers:
            continue
        server = servers[server_name]
        keys[loc] = {
            "resolved_cwd": resolve_cwd(loc, server.get("cwd")),
            "key": pool_key(server, loc),
        }
    unique = sorted({v["key"] for v in keys.values()})
    return {"server": server_name, "per_location": keys, "unique_keys": len(unique)}


def data_root_for(location: str, python: str) -> dict:
    code = (
        "import json, axis_mcp.paths as p, axis_mcp.bus_store as b, axis_mcp.task_tracking as t;"
        "print(json.dumps({'data_root': str(p.data_root()), 'workspace': str(p.workspace_dir()),"
        "'bus_root': str(b.BUS_ROOT), 'tasks_root': str(t.TASKS_ROOT)}))"
    )
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("SOLOCORP_") and k not in ("PYTHONPATH", "PYTHONHOME")
    }
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # read-only probe: never write .pyc
    proc = subprocess.run(
        [python, "-c", code],
        cwd=location,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        return {
            "error": proc.stderr.strip().splitlines()[-1]
            if proc.stderr
            else "import failed"
        }
    return json.loads(proc.stdout.strip())


def process_counts() -> dict:
    counts: dict[str, int] = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            raw = (entry / "cmdline").read_bytes()
        except OSError:
            continue
        args = [p.decode("utf-8", "replace") for p in raw.split(b"\0") if p]
        if "python" not in (args[0].rsplit("/", 1)[-1] if args else ""):
            continue
        if "-m" not in args or args.index("-m") + 1 >= len(args):
            continue
        if not args[args.index("-m") + 1].startswith("axis_mcp."):
            continue
        try:
            cwd = os.path.realpath(os.readlink(str(entry / "cwd")))
        except OSError:
            continue
        counts[cwd] = counts.get(cwd, 0) + 1
    return counts


def latency_from_log(directory: str | None = None, limit: int = 10) -> list[dict]:
    """Last `mcp connected` rows (optionally for one directory) from the host log."""

    if not OPENCODE_LOG.is_file():
        return []
    pattern = re.compile(
        r'timestamp=(\S+).*message="mcp connected" server=(\S+) tools=(\d+)'
        r".*http\.span=(\d+) .*directory=(\S+)"
    )
    rows = []
    with OPENCODE_LOG.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if "mcp connected" not in line:
                continue
            match = pattern.search(line)
            if not match:
                continue
            if directory is not None and match.group(5) != directory:
                continue
            rows.append(
                {
                    "at": match.group(1),
                    "server": match.group(2),
                    "tools": int(match.group(3)),
                    "span_ms": int(match.group(4)),
                    "directory": match.group(5),
                }
            )
    return rows[-limit:]


def collect(locations: list[str], *, python: str | None = None) -> dict:
    python = python or sys.executable
    return {
        "locations": locations,
        "pool_key": key_table(locations, "axis-status"),
        "pool_key_content": key_table(locations, "content-creator"),
        "config": config_matrix(locations),
        "data_roots": {
            loc: data_root_for(loc, python) for loc in locations if Path(loc).is_dir()
        },
        "process_counts": process_counts(),
        "latency_tail": latency_from_log(),
    }


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--json"]
    locations = args or DEFAULT_LOCATIONS
    result = collect(locations)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
