# cto-workflow-mcp — standalone CTO workflow MCP server

**English** · [ไทย](README.th.md) · [中文](README.zh.md)

> Structure > model · **No evidence, no deploy** · fail-closed

A small MCP server (stdio) that gives any coding/tech agent a CTO workflow:
handoff contract → confirmation → evidence → gate. No LLM calls, no network,
no telemetry. One dependency (`mcp`) + Python stdlib.

**Status:** P1 scaffold (D1 design: `docs/plans/CTO-MCP-STANDALONE-v0.1.md` in the source repo).

## Quick start

```bash
# 1) config (required — no silent defaults)
cp cto.config.example.json cto.config.json   # edit suites / gates for your repo
export CTO_MCP_CONFIG=$PWD/cto.config.json

# 2) run (stdio)
python -m cto_mcp.server
```

MCP client entry (example):

```json
{
  "mcpServers": {
    "cto-mcp": {
      "command": "python",
      "args": ["-m", "cto_mcp.server"],
      "env": {"CTO_MCP_CONFIG": "/path/to/cto.config.json"}
    }
  }
}
```

## Tools

| Tool | Purpose |
|:--|:--|
| `handoff_validate(handoff)` | Validate the handoff contract (required fields, acceptance criteria, deadline, priority). Writes no state unless valid. |
| `handoff_confirm(handoff_id, status, by, note?)` | `acknowledged` \| `need_clarify` \| `rejected` — only for a validated handoff. |
| `handoff_get(task_id)` | Ledger timeline for a handoff/task. |
| `evidence_record(task_id, status, suite_id?, note?, artifact_paths?)` | Record evidence; artifacts are hashed; evidence file is content-addressed. |
| `artifact_register(path, project_id?)` | Hash + index a real file inside the root. |
| `test_run(suite_id, project_id?, task_id?)` | Run an allowlisted pytest suite (real exit code + evidence). |
| `gate_check(task_id)` | Evaluate config rules from ledger + evidence hashes → `PASS` \| `BLOCKED`. |
| `cto_playbook(kind)` | Return a playbook text (`cto_soul`, `routing_matrix`, `checklist_review`, `checklist_release`, `team/<slug>`). |
| `cto_health()` | Measured health: config, storage writable, ledger chain, suites. |

## Workflow

```
handoff_validate ──ok──▶ handoff_confirm(acknowledged) ──▶ evidence_record / test_run / artifact_register
        │ no (violations)                                   │
        └─▶ violations only (no state)                      ▼
                                                     gate_check ── PASS ─▶ done
                                                          └─ BLOCKED ─▶ fix → new evidence → gate_check again
```

- `BLOCKED` is terminal until new evidence exists — there is **no override tool**.
- Every tool call appends one `tool_call` row to `<storage>/ledger.jsonl`
  (hash-chained: `prev` = sha of the previous row; `sha` = sha of the row).

## Security

- **Path confinement** — every path must resolve inside `root` (`..`, absolute, symlink escape rejected).
- **Suite allowlist** — `test_run` accepts only a suite id from config; no free-form path.
- **No shell** — argv-only subprocess, timeout, output cap.
- **Fail-closed** — broken/missing config, unknown suite, invalid status, missing file → clear error, never "pass".
- **No network / no LLM / no telemetry** in the server.

## Layout

```
cto_mcp/
  config.py      # cto.config.json loader (fail-closed)
  paths.py       # path confinement
  ledger.py      # append-only hash-chained JSONL
  context.py     # Ctx = config + storage + ledger
  recorder.py    # one tool_call ledger row per call
  tools/         # handoff.py · evidence.py · testrunner.py · gate.py · playbook.py
  prompts/       # generic 5-layer SOUL, routing matrix, checklists, 8 team roles
  server.py      # MCPServer (9 tools)
```
