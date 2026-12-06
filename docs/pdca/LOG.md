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

## Round 3 — 2026-12-06 (CAIO · checker rounds per delivery)

- **Department / owner:** CAIO · owner: CEO (with the CAIO MCP as the subject).
- **Metric:** checker rounds needed before an independent checker signs a delivery.
- **P:** baseline **3** (D1–D3 took rounds 1–3 + a D4 replay) → target **≤2** · review: this round.
- **D:** X1 hash scope (checker F4) — X1 now hashes provider.json, model-routing.json,
  provider.credentials.json and opencode.jsonc; P3 restores the seeded credential. PR #160.
- **C:** independent Reality Checker, round 1 → **PASS**, no blocking findings (F7–F9
  non-blocking notes). D3 46/46 · verify-against PASS · 35 CAIO unit tests.
  **Checker rounds used: 1 → target met.**
- **A:** keep the practice (run the D3 harness and --verify-against before asking for review);
  measure again on the next CAIO delivery. Two consecutive rounds at ≤2 → standardize it
  in the CAIO runbook.

## Round 4 (next candidate)

- **rework proxy** (baseline 0.212) or **solocorp_app** (42% rework share from git) once a
  per-department view exists.
