# Baseline window restart — Option A chosen (Owner 2026-12-23)

**Decision:** Owner confirmed **Option A** — re-pin at the current runtime head and restart the 7-day baseline window.
**Why not B:** `work/phase5-baseline` @ `412f4ab` lacks `scripts/baseline-report.py` (added later, PR #254 `8429526`), is 15 commits behind `origin/main` `45aea99`, would revert `opencode.jsonc` (losing the wired `cto-mcp`) and requires checkout over 15 commits of running services. Config hashes are unchanged vs the old pin either way.
**Finding that forced this:** `bus/evidence/2026-12-23/baseline-window-head-drift-finding.md` — baseline-report exit 1 `repo_head_sha_mismatch_pin` (observed heads 5605c98 / 7993128 / + docs commits vs pin `412f4ab`).

## New baseline state
- Branch: **`work/phase5-baseline-v2`** (created at previous HEAD `f51ecf9`; this record's commit is the new pinned head)
- Window: **`2026-12-24T00:00:00Z` → `2026-12-31T00:00:00Z`** (UTC days 24–30 = 7 days)
- Pin: `bus/evidence/2026-12-23/phase5-b0-12-day1-pin-v2.json` (untracked, like the old pin; sha256 recorded in session report)
- Config/manifest hashes unchanged from old pin: `sdlc-loop e6f916c9…` · `ops-monitor b1148026…` · `manifest 089fddd4…`

## Freeze rule (2026-12-24T00:00Z → 2026-12-31T00:00Z)
- **No commits, checkouts, config edits, or file edits in the runtime-root checkout** `/data/projects/Lab-solocorp-os2.4` during the window (any change moves `repo head_sha` → `repo_head_sha_mismatch_pin`, fail-closed).
- Do future work in separate worktrees/branches; merge nothing to this checkout.
- After `2026-12-31T00:00:00Z`:
  `python scripts/baseline-report.py --start-date 2026-12-24 --end-date 2026-12-30 --pin bus/evidence/2026-12-23/phase5-b0-12-day1-pin-v2.json …` → E1 → 5.2 → E2 → E3 → E4.

## Owner approvals
- 2026-12-23: Owner "ยืนยัน A" (via CEO question).
