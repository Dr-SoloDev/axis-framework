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

## Round 4 — 2026-12-06 (solocorp_app · rework share)

- **Department / owner:** the `solocorp_app` area (app shell) · owner: CEO/CTO · subject: rework.
- **Metric:** `rework share` = fix+test commits ÷ commits touching the area
  (now printed by `scripts/team-scorecard.py`, `rework by area`).
- **P:** baseline **42%** (`solocorp_app`, 19/45 commits, all history) → target **≤25%**
  over the next 20 commits touching the area · review: when those 20 commits exist.
- **D:** made the metric repeatable: per-area rework in the scorecard (this round), so the
  next measurement is one command, not an ad-hoc script.
- **C:** `--days 0` reproduces the baseline: `solocorp_app=42%(19/45) · tests=37%(70/191) ·
  axis_mcp departments=33%(17/52)`.
- **A:** measure again after 20 commits. If ≤25% → standardize the practice that produced it;
  if not → the top cause (from the commit subjects) becomes the next round's one metric.
  Note: a good share of the historical rework is legitimate review-loop work (P-series
  findings), so the target is about *repeat* causes, not about avoiding review.
- **C (2026-12-07):** `0/20` commits touching `solocorp_app` since the checkpoint → no
  traffic, so the outcome cannot be measured yet. **Not green, not red: no data.**
- **A (2026-12-07):** PARKED until the area has traffic. If it stays idle for a second
  round, retire this target and pick an area that actually changes; do not count idleness
  as improvement.
