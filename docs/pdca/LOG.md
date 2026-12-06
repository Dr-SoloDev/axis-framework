# PDCA-E Log

> One entry per round. 1 metric · 1 owner · 1 review. Append only.
> Metric source: `scripts/team-scorecard.py` (task store + git/stale facts).

## Round 1 — 2026-12-06 (informal, during the first measurement)

- **Metric:** scorecard trustworthiness (empty window).
- **C:** `--days 7` with no records printed "every measured department is green" while measuring nothing.
- **A:** fixed (fail-open → explicit no-data line) + test. PR #157.
- **Lesson:** the measuring tool is part of the system and gets measured too.

## Round 2 — 2026-12-06 (stale status facts)

- **Department / owner:** CEO (brain + docs) · owner: CEO.
- **Metric:** `stale facts` from `scripts/team-scorecard.py`.
- **P:** baseline **1** → target **0** · review: this session.
- **D:** appended a fresh brain session entry whose `pending_next` reflects reality
  (the scorecard reads `sessions[-1]`); no history rewritten.
- **C:** re-run the scorecard.
- **A:** expected pass → the metric stays at 0 by keeping `pending_next` current at each
  session close; 2 rounds without movement would escalate the *design* (why does memory
  drift at all?), not the person.

## Round 3 (next, not started)

- Candidate metric: **rework proxy** (baseline observed 0.212, no target yet). Needs one
  department and one round before it can be red/green.
