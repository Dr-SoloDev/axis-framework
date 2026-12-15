<!-- SDLC loop PR template (Phase 4.0). Fill every field; unfilled placeholders fail the PR Intent / Spec Check CI job. -->

## Intent
- Intent id: `INT-YYYYMMDD-NN`
- Spec version: `vX.Y` (sha256: `<sha256>`)
- Plan version: `vX.Y` (sha256: `<sha256>`)

## Evidence dir
- Central Bus: `bus/evidence/sdlc-loop/<intent>/` (plan, logs, CI run id)

## Summary
- What changed and why (2–5 lines)

## Acceptance criteria mapping
- AC-… → evidence path / commit / test

## Scope / non-goals
- Files touched · not touched (locked tests, out-of-scope paths)

## Rollback
- `git revert <commit>` (or disable/rollback path) · no migration note
