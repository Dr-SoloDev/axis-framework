# CAIO Rollout — v0.1 (Phase 1: Register & Identity)

**Status:** Phase 1 approved by Owner (L5) 2026-12-06 · Phase 2/3 planning only
**Department:** CAIO (Chief AI Officer) — Head: คิว (Q)
**ADR:** [`decisions/ADR-042-caio-department-2026-12-06.md`](../../decisions/ADR-042-caio-department-2026-12-06.md)
**Identity:** [`profiles/20-caio/SOUL.md`](../../profiles/20-caio/SOUL.md)

> **Phase 1 does not create an MCP.** CAIO stays `planned` with `mcp: null`
> until Phase 2 and D1–D4 certification.

---

## Phase 1 — Register & Identity (this phase)

### Scope

- Add `caio` to `config/departments.json` → `planned` (`mcp: null`)
- Add `profiles/20-caio/SOUL.md` (5-layer, no `HEAD.md`)
- Update `profiles/INDEX.md`, `profiles/CERTIFICATION-REGISTRY.md` (D0), `docs/STATUS.md`
- Publish ADR-042 and this rollout plan

### Acceptance

| # | Check | Evidence |
|:-:|:--|:--|
| 1 | `python scripts/validate-soul-profiles.py` passes | validator output |
| 2 | `pytest tests/test_departments_map.py tests/test_docs_drift.py -q` passes | test log |
| 3 | planned = 2 (Support, CAIO) · operational = 9 | `config/departments.json` |
| 4 | no `axis_mcp/caio/` directory | tree check |
| 5 | profile has no `HEAD.md` | tree check |
| 6 | CI 3 OS green · `-assert=0` · no secret | CI |

### Files touched

`config/departments.json` · `profiles/20-caio/SOUL.md` · `profiles/INDEX.md` ·
`profiles/CERTIFICATION-REGISTRY.md` · `docs/STATUS.md` ·
`decisions/ADR-042-caio-department-2026-12-06.md` · this plan

---

## Phase 2 — MCP & Tools

### Scope

- Create `axis_mcp/caio/` (standalone MCP, ADR-041 one-MCP-one-department)
- Tools (delivered names): `caio_department_info`, `caio_route_optimal_model`,
  `caio_model_quota`, `caio_audit_token_usage`, `caio_provider_health`
  (ADR-042 names `check_model_quota` / `test_provider_health` /
  `route_optimal_model` / `audit_token_usage`, all prefixed `caio_`)
- Add specialist profiles under the CAIO head (Model Router & Fallback ·
  Quota & Context Optimizer · Prompt & Eval Auditor)
- Add provider/price/health integration without inventing numbers
- **Do NOT register** the module in `config/module-registry.json` in Phase 2:
  `caio` stays `planned` with `mcp: null`. Registration + promotion to
  `operational` happen only after D1–D4 evidence exists (Phase 2.5/3)

### Acceptance

- D1 (why/scope) + D2 mini-agent calling tools with real output + D3 ≥20 cases +
  D4 independent runbook replay
- Real provider/stub evidence; no secret in payloads
- Quota/cost output labels source and marks unknown values
- `test_departments_map.py` keeps planned/mcp-null guards green while `caio`
  remains planned (registry change moves in the same PR as the promotion)

### Files to touch

`axis_mcp/caio/` · `config/module-registry.json` · `config/departments.json` ·
`profiles/20-caio/team/` · `tests/` · `docs/runbooks/CAIO-MCP.md` ·
certification evidence under `bus/evidence/`

---

## Phase 2B — Apply (owner-approved 2026-12-06)

### Scope

- `caio_apply_route` / `caio_revert_route` / `caio_route_status` in
  `axis_mcp/caio/override.py`
- Override file `<bus>/system/model-override.json` (atomic, mode 0600) + log
  `<bus>/evidence/caio/route-switches.jsonl`
- Consumer `workers/llm_provider.py`: env → override → fallbacks; expired
  override ignored/removed/logged
- Guards: routing-only model names, lock 429/402 (or forced reason), thrash
  limit 3/60 min, TTL 1–180 min, no replacement while active
- App provider config and `opencode.jsonc` untouched; module stays unregistered

### Acceptance

- Tests cover apply/refuse/force/thrash/active/revert/expire/precedence/no
  network; CI 3 OS green; assertions not reduced
- D2 evidence: apply → status → revert through the stdio server
- No diff in `config/provider.json` / `opencode.jsonc`; `caio` still `planned`

## Phase 3 — Bus & Daily Ops

### Scope

- Connect CAIO to Central Bus and COO daily-ops
- Handoff contract: routing/quota alerts → COO, budget impact → CFO,
  provider/runtime issues → CTO
- Add quota/cost/quality digest to the COO dashboard
- Define rollback and degraded-mode policy for provider outages / quota locks

### Acceptance

- D3/D4 complete for the operational path
- COO daily-ops runbook includes CAIO digest + escalation
- Handoff contract tested through busd (not a private channel)
- Rollback plan verified with a stub provider
- Operations evidence pinned under `bus/evidence/`

---

## Boundaries (all phases)

- CAIO does **not** write production code (CTO), approve budgets (CFO), or own
  the work queue (COO)
- No model disable/replace without notifying CFO + CEO when budget was approved
- No guessed quota, price, or token numbers — unknown stays unknown
- Phase 1 must not create any CAIO MCP or register a module
