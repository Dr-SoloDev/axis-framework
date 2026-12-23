# M1.5 — Doc Map (Public / Operator / Internal)

Goal: one front door, no stale doc on the public path.

## PUBLIC (outsider) — must be accurate
- `README.md` — front door: what / for whom / try / limits. No hardcoded drifting counts.
- `QUICKSTART.md` — install + first success (verify clean-machine).
- `docs/STATUS.md` — SSOT for verified facts/counts/NOT-done.
- `docs/ARCHITECTURE.md` — how it works.
- `SECURITY.md`, `COMMUNITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `LICENSE`, `CHANGELOG.md`.

## OPERATOR / CONTRIBUTOR
- `AGENTS.md`, `rules/`, `sop/`, `decisions/`, `docs/runbooks/`.

## INTERNAL / HISTORICAL (not front-door)
- `docs/archive/*` (legacy plans/manuals). `PROJECT.md` is legacy (kept, bannered) — not a status source.
- Runtime dirs (`brain/`, `bus/`, `central_bus/`, `logs/`) — documented role; runtime artifacts not "product proof".

## Rules
- Counts live in `docs/STATUS.md` only. README links there.
- Any "done/ready" claim links evidence or is labeled pre-release.
- Legacy docs remain reachable but are never linked from the README top fold.
