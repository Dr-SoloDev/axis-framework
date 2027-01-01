# CEO Waiver — Baseline Window v2 Drift (Option B)

**Date:** 2027-01-01
**Decision by:** CEO (AXIS CEO)
**Authority:** Plan v0.2 §10.5 #2 (CEO waiver), §10.2 (restart-baseline trigger)

## Background

Baseline window v2 (2026-12-24 → 2026-12-31, 7 UTC days) is invalid due to
`repo_head_sha_mismatch_pin`: 46 commits landed after the pin at `0789fa6`,
so every observed sample's `head_sha` differs from `pin.runtime_commit`.
This is the second occurrence (first: 2026-12-23, re-pinned to v2).

## Decision: Option B — CEO Waiver §10.5

Accept the drift. Do not re-pin v3. Open Phase 5.2 (thresholds v1 freeze)
with the following conditions:

1. **Waiver recorded** as top-level `waivers[]` in the next baseline artifact
   (when produced), with `approved_by: "ceo"`, reason citing this document,
   evidence = this file path.

2. **No re-pin** — accept that the baseline window v2 produced no valid
   artifact. The window is closed as invalid.

3. **Phase 5.2 thresholds v1 freeze** may proceed, but with the understanding
   that the baseline reference is incomplete (no 7-day clean window).

4. **I-11 unavailable metrics** (`sec.auth_failures`, `health.error_rate`)
   remain recorded as "unavailable" — not counted as pass.

5. **K1/K2/K3 known conditions** (B0-9) remain recorded in any future
   baseline artifact.

6. **Monitoring continues** in report-only mode. No `*/5 evaluate` cron
   until thresholds are frozen and accepted.

## Rationale

- 46 commits in 7 days = significant change velocity. Re-pinning v3 would
  likely face the same drift within days.
- The monitoring data (samples, daily aggregates) still exists and is
  informative even without a clean baseline artifact.
- Moving to Phase 5.2 with a waiver is more valuable than another 7-day wait
  that may also fail.
- The waiver is recorded and auditable — not a silent skip.

## Conditions for future baseline

- When the repo stabilizes (no commits for 7+ days), a fresh baseline window
  can be started with a new pin.
- At that point, the waiver can be lifted and a clean baseline artifact
  produced.
- Until then, all monitoring is report-only with waiver noted.

## Evidence
- Pin file: `bus/evidence/2026-12-23/phase5-b0-12-day1-pin-v2.json`
- Drift finding: `bus/evidence/2026-12-23/baseline-window-head-drift-finding.md`
- Plan reference: `bus/evidence/sdlc-loop/phase5/PHASE5-PLAN-v0.2-2026-12-20.md` §10.5
