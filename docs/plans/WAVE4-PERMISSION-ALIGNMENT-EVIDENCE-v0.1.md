# Wave 4 — Permission Alignment Evidence (v0.1)

**Date:** 2026-12-08  
**Scope:** id/file alignment for qa/sales/support + precedence risk note  
**Status:** PARTIAL (id alignment evidenced; runtime precedence NOT proven)

## 1) ID alignment (fixed)

Problem (validator note, pre-fix): `agents.qa-team` / `sales-team` / `support-team` in `opencode.jsonc` did not match runtime files `.opencode/agents/qa.md`, `sales.md`, `support.md` → per-agent permission blocks could fail to bind to the real runtime agent.

Fix (this wave):
- `opencode.jsonc` agent keys: `qa-team`→`qa`, `sales-team`→`sales`, `support-team`→`support`
- `opencode.jsonc` command `qa-record` agent: `qa-team`→`qa`
- `scripts/validate-opencode-config.py`: PROFILE_TO_AGENT aligned; `RUNTIME_FILE_OVERRIDES` cleared
- `.opencode/agents/cto.md`: `@qa-team` text → `@qa` (consistency)

Evidence:
- `python3 scripts/validate-opencode-config.py` → **PASS** (result: OK, exit 0), no qa/sales/support mismatch note.

## 2) Permission precedence (NOT PROVEN)

Question: does agent-level `read * allow` override global/per-agent deny (e.g. `legal_vault/** deny`)?

Observed facts:
- `opencode.jsonc` contains **no top-level global `permission` block**; permissions are declared per-agent.
- Narrow agents (incl. qa/sales/support, most L2 heads) use scoped allows + explicit `legal_vault/finance` denies and **no** `read * allow` — safe under either precedence rule.
- Broad-read agents are limited to `LEADERSHIP_ALLOWLIST` (axis-ceo, ceo-turbo, coo-kit, architect-songsak, cto, and 4 agents whose md frontmatter is wide but jsonc is narrow: cfo-meetoo, content-creator-sek, legal-tulya, orchestrator-wut).
- Config comment (2026-11-23): "narrow only ... stay correct under either precedence rule ... Wave 4 still owns proving precedence".

Not proven:
- Runtime precedence between `.opencode/agents/<name>.md` frontmatter permissions and `opencode.jsonc` agent permissions.
- Therefore the 4 "md wide / jsonc narrow" agents remain an ambiguity (tracked by LEADERSHIP_ALLOWLIST notes) until a real runtime test proves which source wins.

## 3) Recommended next proof (Wave 4.1)

Run a non-destructive runtime check on OpenCode v2.4.6:
1. For an agent with jsonc-narrow + md-wide permissions (e.g. cfo-meetoo), attempt a read of `legal_vault/` in a controlled run and record deny/allow result.
2. Record which source won as evidence; then either narrow md frontmatter to match jsonc or codify precedence in validator.
