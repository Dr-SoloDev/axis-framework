# CAIO MCP — Phase 2 (standalone)

Advisory AI operations: model routing policy, quota/context, token audit and
provider health. It **never switches models**, never invents a quota/price, and
never signs or publishes.

## Run standalone

```bash
python -m axis_mcp.caio.server
```

The server speaks MCP over stdio. It has no dependency on the SoloCorp App,
other department MCPs, or the Central Bus. It is **not registered** in
`config/module-registry.json` while CAIO remains a planned department
(ADR-041/ADR-042).

## Tools

| Tool | Read-only output |
|:--|:--|
| `caio_department_info` | identity, phase, version, readable/unreadable sources |
| `caio_route_optimal_model(task_kind="", brief="")` | `primary`, `fallbacks[]`, `reason`, `applied: false`; unknown → `unknown` |
| `caio_model_quota(model="")` | `by_source` (per file) + combined `usage` only when dedupe is provable; quota lock; limits only when configured |
| `caio_audit_token_usage(days=7)` | `by_source` totals/by_model/by_agent + `combined` (deduped) or `null`; unknown price → cost `null` |
| `caio_provider_health(provider="", probe=false)` | config/credential state; `probe=true` makes one GET `<base_url>/models` (5s timeout) |

## Data sources

- `config/model-routing.json` (policy; bundled copy in `axis_mcp/assets/config/`)
- `config/model-prices.json` (prices; never guessed)
- `<bus>/system/llm_quota.json` and `<bus>/system/token-ledger.jsonl`
- `<data>/central_bus/content/llm-usage.jsonl` (app usage fallback)
- `config/provider.json` / `config/provider.credentials.json`

`caio_provider_health()` does **not** touch the network unless `probe=true`.

## Usage accounting (no double counting)

- Every source is reported separately under `by_source` (`token-ledger`, `app-usage`).
- Sources are summed only when each entry carries a trusted identity:
  `session_id + timestamp + model + tokens`. The result reports
  `deduped: true` and `duplicates_removed`.
- If any entry lacks `session_id`/timestamp, the combined view is `null`,
  `overlap_risk: true`, and a reason is returned — the tool never guesses.
- Single-source windows are returned as-is (`deduped: true`, no risk).
