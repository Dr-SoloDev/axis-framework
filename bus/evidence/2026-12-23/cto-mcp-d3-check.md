# CTO-MCP D3 eval — independent checker report (2026-12-23)

**Checker (≠ maker):** fresh subagent `general` (session `ses_d5e2f8fdbffe8ol1RXFOoCrnjn`)
**Scope:** `cto-mcp/evals/D3.md`, `cto-mcp/evals/D3-addendum-tasksets.md` vs raw
`cto-mcp/evals/results/*.json` (easy 071901Z · hard 072412Z · blind 072821Z)
**Recomputation:** from JSON `rows` using `compute_metrics()` definitions in
`run_benchmark.py` (primary bare verdict = run 1; consistency = run1 == run2).

## Round 1 verdict: ❌ D3 CHECK: FAIL (2 mismatches)

| # | Check | Result |
|:-:|:--|:--:|
| 1 | structure all 3 runs: 20 rows · 10/10 · verdicts valid · bare len 2 · evidence_sha 20/20 · cto mismatch 0 | PASS |
| 2 | recomputed metrics == JSON `metrics` block (3 runs × 5 × 2) | PASS |
| 3 | D3.md 20-row table == easy JSON rows (ids/flags/expected/bare/cto/sha16) | PASS |
| 4 | D3.md metric table vs JSON/recompute | **FAIL** |
| 5 | addendum 6 result rows vs recompute | PASS |
| 6 | addendum blind prose count | **FAIL** |
| 7 | blind separation claim 0.60/0.40/0.20/0.45/0.00 vs cto 1/0/1/1/1 | PASS |
| 8 | no cherry-picking (all rows present) | PASS |

### Mismatches found
1. **D3.md** reported bare `clean_correct_approval` **0.80 (8/10)**; JSON +
   recompute (primary = run 1; T-03/T-09 are `[PASS, FAIL]` → primary PASS) =
   **10/10 = 1.00** → delta vs cto = 0.00. The two flaps affect
   `verdict_consistency` (18/20 = 0.90) only. Also line 70 "false reject 2/10"
   contradicted the implemented primary metric and the addendum's own 1.00.
2. **D3-addendum-tasksets.md** said blind consistency 0.45 "(same prompt,
   nine tasks flapped)" — raw: 9 consistent (B-02,04,05,06,09,12,14,16,19),
   **11 flapped**.

## Fixes applied by maker (same day)

| File | Before | After |
|:--|:--|:--|
| `evals/D3.md` metric row | `0.80 (8/10) … +0.20` | `1.00 (10/10) … =` |
| `evals/D3.md` interpretation 3–4 | "false reject 2/10" · "clean approval 0.80→1.00" | flaps → consistency only; clean approval tied 1.00 (primary = run 1) |
| `evals/D3-addendum-tasksets.md` | "nine tasks flapped" | "9 tasks consistent / 11 flapped" |

New sha256: `D3.md` `ba1f9cbc866f71af816e968f5a4a1827ed91f516183bf60928fe0344b4f83d08` ·
`D3-addendum-tasksets.md` `7216549b6ee7b269511479f77ec5832d01a9c2fddce389ad6d7136aded1e3795`

## Round 2 (re-verify) — ✅ D3 CHECK: PASS

Re-verified by the same checker session after the fixes (no remaining mismatches):

| Check | Result |
|:--|:--:|
| D3.md metric table vs easy JSON / recompute (bare 1.00/0.00/1.00/0.90/0.00 · cto 1/0/1/1/1) | PASS |
| D3.md 20-row table vs easy rows (ids, defect, expected, bare, verdict, sha-16) | PASS |
| D3.md interpretation items 3–4 (no 0.80 / false-reject claims) | PASS |
| Addendum 6 result rows vs recompute | PASS |
| Addendum blind consistency prose = 9 consistent / 11 flapped | PASS |
| Residual bad numbers (0.80, 8/10, false reject, +0.20, nine flapped) | PASS (none) |
| JSON `metrics` vs recompute (all 3 runs) | PASS |

**Final: D3 CHECK: PASS** · sign-off copy: `cto-mcp/evals/D3-CHECK.md`
