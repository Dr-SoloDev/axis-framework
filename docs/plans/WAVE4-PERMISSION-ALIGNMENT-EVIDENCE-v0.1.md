# Wave 4 / 4.1 — Permission Alignment & Precedence Evidence

**Date:** 2026-12-08  
**Scope:** id/file alignment (Wave 4) + permission-source precedence proof (Wave 4.1)  
**Status:** Wave 4 PASS (id alignment) · Wave 4.1 PASS (precedence proven by runtime-resolved config)

## 1) ID alignment (Wave 4) — PASS

Problem: `opencode.jsonc` agent keys `qa-team`/`sales-team`/`support-team` did not match runtime files `.opencode/agents/qa.md`, `sales.md`, `support.md`.

Fix:
- `opencode.jsonc` agent keys: `qa-team`→`qa`, `sales-team`→`sales`, `support-team`→`support`
- `opencode.jsonc` command `qa-record` agent: `qa-team`→`qa`
- `scripts/validate-opencode-config.py`: PROFILE_TO_AGENT aligned; `RUNTIME_FILE_OVERRIDES` cleared
- `.opencode/agents/cto.md`: `@qa-team` text → `@qa`

Evidence: `python3 scripts/validate-opencode-config.py` → `result: OK` (exit 0); mismatch note removed.

## 2) Precedence proof (Wave 4.1) — PASS (resolved-config evidence)

Question: which source wins when `.opencode/agents/<name>.md` frontmatter permissions disagree with `opencode.jsonc` agent permissions?

Method (non-destructive): `opencode debug config` (opencode v2.4.6) on this repo; inspect resolved `info.agents.<id>.permissions`.

Observed (resolved config == `opencode.jsonc`, NOT md frontmatter):

| agent | md frontmatter (before) | jsonc / resolved (`opencode debug config`) |
|---|---|---|
| cfo-meetoo | `read * allow` (+shell) | `read finance/** allow; edit finance/** allow; read legal_vault/** deny` |
| content-creator-sek | `read * allow` (+shell) | `read media/** allow; edit media/** allow; deny legal_vault; deny finance` |
| legal-tulya | `read * allow` (+shell) | `read legal_vault/** allow; edit legal_vault/** allow; deny finance` |
| orchestrator-wut | `read * allow` (+subagent/shell/edit) | `read bus/**, central_bus/**, brain/* allow` only |

Conclusion (evidenced): **`opencode.jsonc` agent `permissions` are the effective/resolved permissions**; conflicting md frontmatter permissions were not reflected in resolved config.

## 3) Remediation applied

- Narrowed the 4 agents' md frontmatter to match jsonc (source no longer misleading).
- Removed those 4 from `LEADERSHIP_ALLOWLIST` in `scripts/validate-opencode-config.py` (no broad `read *` in either source now).

Evidence: `python3 scripts/validate-opencode-config.py` → `result: OK` (exit 0). Leadership allowlist now only: axis-ceo, ceo-turbo, coo-kit, architect-songsak, cto.

## 4) Residual (honest)

- This proves source precedence via resolved config, not via a live denied-read attempt inside an agent session. The resolved-config proof is sufficient to remove the ambiguity for these 4.
- `cto` and `architect-songsak` remain broad-read by design (allowlisted).
