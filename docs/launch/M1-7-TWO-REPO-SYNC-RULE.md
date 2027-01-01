# M1.7 — Two-Repo Sync Rule (LOCKED)

**Date:** 2026-12-23 · **Status:** LOCKED (default, per launch roadmap)

## Roles
- **`Dr-SoloDev/axis-framework` (PUBLIC)** = public front door / launch surface.
  - Owns: README, QUICKSTART, public docs, releases/tags, public issues/discussions.
  - What outsiders see and judge.
- **`Lab-solocorp-os2.4` (PRIVATE/INTERNAL)** = development source of truth / runtime workspace.
  - Owns: active development, runtime evidence, internal ops, brain/bus runtime state.

## Rules
1. **One fact, one source.** Counts/status come from `docs/STATUS.md` + `scripts/report-doc-counts.py`. README never invents numbers.
2. **Public never carries stale/internal-only claims.** No machine paths, no freeze notes, no internal runtime artifacts as "product proof" on the front door.
3. **Release from the front door.** Public releases/tags are cut and documented on `axis-framework` with changelog.
4. **Sync direction:** internal SSOT → public front door (curated). Do not copy internal runtime junk into the public repo.
5. **Drift check:** before any launch milestone, diff key public docs (README/QUICKSTART/STATUS) against SSOT and resolve conflicts in favor of verified evidence.

## Owner
Owner approves public messaging/release. CEO/CTO keep sync honest.
