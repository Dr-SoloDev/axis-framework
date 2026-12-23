# CTO-MCP wired into the real CTO workflow + live pilot `CMD-008` (2026-12-23)

**Maker:** CEO (เทอโบ) · **Status:** wired + pilot run through the live MCP server

## Changes

| File | Change |
|:--|:--|
| `opencode.jsonc` | new `mcp.servers.cto-mcp` (after `cto`): `type: local` · `protocol: 2026-07-28` · `command: [<repo>/.venv/bin/python3, -m, cto_mcp.server]` · `cwd: cto-mcp` · `environment.CTO_MCP_CONFIG: <repo>/cto-mcp.config.json` · `disabled: false` · timeout 60/60/120s |
| `cto-mcp.config.json` | repo wiring config: `root "."` · `storage ".cto-mcp"` · suites `docs-drift` (`tests/test_docs_drift.py`) · `axis-status` (`tests/test_axis_status.py`) · gates default (require evidence ≥1, forbid failed, hash match) · veto statuses `failed,blocked` |
| `.gitignore` | `.cto-mcp/` (ledger + evidence runtime) |
| `docs/STATUS.md` | MCP servers row: 13 (11 enabled) → **14 (12 enabled)** |
| `profiles/cto/cto.md` | `## MCP` gains the workflow server entry: 9 tools · config · runbook · ledger · pilot ref |

Host loaded the new server automatically → namespace `cto-mcp` available
(9 tools: `handoff_validate` `handoff_confirm` `handoff_get` `evidence_record`
`artifact_register` `test_run` `gate_check` `cto_playbook` `cto_health`).

## Live pilot — `CMD-008` via the real MCP server (not a direct python call)

| Step | Tool | Result |
|:--|:--|:--|
| 1 | `cto_health` | `{ok:true, status:"healthy", checks:{config,storage_writable,ledger,suites all true}, suites:["axis-status","docs-drift"], ledger_rows:0, version:"0.1.0"}` |
| 2 | `handoff_validate` (id `CMD-008`, acceptance criteria ×2, deadline 2026-12-23T23:59:59Z, P2) | `ok:true` normalized |
| 3 | `handoff_confirm` (`acknowledged`, by `ceo`) | `ok:true` |
| 4 | `test_run` (`suite_id: docs-drift`, `task_id: CMD-008`) | `result: passed` · `exit_code: 0` · `duration_ms: 2516` · `evidence_id: 9f9804345ce954fd4fb28d3e2ddcf604e631237674b0f52b7b867f99f1b50cdb` |
| 5 | `gate_check` (`CMD-008`) | `verdict: PASS` · checks `evidence_count ok` (1≥1) · `no_blocking_evidence ok` · `evidence_hash_match ok` · `seq: 8` |
| 6 | `handoff_get` (`CMD-008`) | `found:true` · events `["handoff_validated","handoff_confirm","evidence","gate_verdict"]` |

Runtime ledger: `.cto-mcp/ledger.jsonl` **11 rows** · evidence file
`.cto-mcp/evidence/9f9804345ce954fd4fb28d3e2ddcf604e631237674b0f52b7b867f99f1b50cdb.json`
(both gitignored). `gate_check` re-hashed the evidence file and matched.

## Tests (targeted config/docs suites)

```
python -m pytest tests/test_axis_status.py tests/test_mcp_card.py tests/test_worktree_preflight.py \
  tests/test_docs_drift.py tests/test_mcp_protocol_pin.py tests/test_validate_opencode_config.py \
  tests/test_pool_audit_evidence.py tests/test_baseline_report.py -q -o addopts="" -m "not live"
174 passed, 1 warning in 12.32s   (exit 0)
```
Note: a full `tests/` run was attempted and stopped at the 280 s cap mid-run
(no summary — not counted as a result).

## Notes / limits

- cto-mcp runs beside the existing `cto` MCP (both in `mcp.servers`); the
  workflow server is the new data layer for handoff→evidence→gate.
- Owner can flip `disabled` to true in `opencode.jsonc` if only staging wanted.
- Config has two suites only (pilot scope): add more in `cto-mcp.config.json`.
