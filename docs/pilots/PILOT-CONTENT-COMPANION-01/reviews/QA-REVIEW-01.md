# CCP-01 — QA Review 01

**From:** QA Team · **To:** CEO · **Date:** 2026-11-28
**Reviewed:** Charter, QA-EVIDENCE-TEMPLATE, USER-SCENARIOS, TOOL-ALLOWLIST
**Verdict:** **NEEDS WORK** — matrix was not assertion-grade for D2+D3.

## Gaps

- “Expected” cells like “clear setup error”, “retry, no partial state”, “limit handled” cannot fail — replaced with exact codes/counts/hashes/states.
- D2 had one `Command` field — now a command list with per-command exit codes, JUnit, CI link at commit.
- No fixture spec — added F0–F6, temp `SOLOCORP_BUS_ROOT`, no `central_bus/content` writes.
- No deterministic clock — freeze clock; assert monotonic integer versions, not timestamps.
- Missing invariants — added I1–I13: never published/approved, vault hash unchanged on failure, campaign isolation, `result_ref` == filename, no duplicate head, no secrets, no external network, 0 publish-tool audit rows, no stale version, gate never clears in pilot, Vault is of record.
- Missing negative/allowlist cases — denied tools via IPC, `../` campaign id, oversized payload, 60 s timeout, renderer cannot read python path/env, secret grep, network audit, dual-write audit.
- Encoding — Thai + emoji round-trip; 10k script has a defined boundary.

## Checker independence

- Maker fills only commit/environment/raw logs/video.
- QA fills Actual/Pass/Root cause/Evidence.
- Expected values sealed before G1 demo; no edits after seeing output.
- Checker ≠ student, CTO, Head of Content; CyberSec signs security, Legal signs CLA.
- QA runs from a clean clone of the commit, not the maker’s tree.

## CI / evidence

- Python pytest with JUnit XML; Electron `npm ci && npm run build` on pinned Node.
- Record exit code per command and CI link at exact commit.
- Artifacts: JUnit, coverage JSON, manifest per run (`filename`, `version`, `campaign_id`, `sha256`), row→evidence index.
- Secret checks: no `.env`, key-pattern grep, redacted screenshots; temp bus root; no network.

## QA signs at G2 when

1. D2 reproduced on a clean clone; exit codes recorded.
2. ≥20 rows (target 35) with Actual + evidence; every failure has a root cause.
3. Invariants I1–I13 green, including publish-tool invocation count = 0.
4. 0 open P1; CyberSec signature.
5. CI green at that commit.

**G3 adds:** 3/3 user tests per protocol, Vault manifest verification, decision memo links. Default remains **NOT PASSED**.

## Resolution

`QA-EVIDENCE-TEMPLATE.md` revised 2026-11-28. QA will seal expected values before G1.
