# AXIS Core — A+B+C Roadmap

> **Locked by Owner (2026-12-11):** target **A + B + C**, implement **one phase at a time**.
> First phase: **A**. B/C are not cancelled; do not bundle.

## Canonical name
- Display: **AXIS Core**
- Title: **Chief Orchestrator & Executive Intake Lead** (short: Chief Orchestrator)
- Not: `AXIS CEO`
- Keep internal `axis-ceo`, conversation ids, legacy history, OpenCode `Mirror CEO`, routing ids.
- Scope Phase A: SoloCorp App + provider prompt + tests + active app-facing docs.

## Phases

### Phase A — rename + production intake + prompt restructure  [in progress]
**No execution-contract change. Current app routes supported work on user submit.**

- `home.html`: name/title, first interaction, Objective / Deliverable / Constraints
- `ceo_loop.py`: rendered `AXIS CEO→AXIS Core`, first message, no-route/smalltalk/quick replies
- `conversations.py`: rendered participant label `AXIS Core`, key `axis-ceo` unchanged
- `llm.py`: canonical app provider prompt `AXIS_CORE_SYSTEM_PROMPT`, backwards alias
  - Identity / Core Mission / Tone & Persona / First Interaction / Briefing Workflow
  - truthful runtime `{routes}` `{enabled}` `{connected}` `{provider}` `{model}`
  - honesty + route + artifact + provider + human-review + current-limits
- Keep `SOUL.md`-style structure but do not pretend app loads `profiles/01-ceo/SOUL.md`.
- Acceptance: rendered output, prompt contract, first interaction, legacy reads, routing unaffected,
  scoped + full tests, real browser, commit + PR + checkpoint.

### Phase B — canonical external `SOUL.md` source  [not started]
- Add canonical `AXIS Core SOUL.md` / template (choose location + package-data).
- `build_system_prompt()` reads/parses source or generated template; no divergent second copy.
- Add source→generated sync + `.format(...)` + packaging + drift tests.
- **Checkpoint Phase A first.** Do not merge A+B in one PR.

### Phase C — Confirm Brief execution gate  [not started]
- Add `draft → await confirmation → confirmed run`, confirmation/edit/cancel states + UI.
- **No** provider/tool/task/artifact side effects before explicit confirmation.
- Preserve current per-request submit path as explicitly confirmed intake or provide backwards-compatible route.
- Tests prove nothing runs before confirm; required args; no duplicate execution; supported/unsupported routes;
  disabled matching module; confirmation binds to exact brief version.
- **Checkpoint Phase B/A + explicit product approval.** Separate PR.

### Phase D (optional follow-up) — workflow + handoff reliability  [not started]
Content · CMO · Legal · CFO · COO · Central Bus · evidence · publish gate · cross-dept.
One reproducible workflow at a time; no claims from rename phase.

## Context checkpoint rules
- Keep this file + test evidence + `git diff` + commit hash in durable checkpoint.
- Session summary; append-only history.
- Next session read `AGENTS`, `rules/INDEX`, `docs/STATUS`, this file, `git status`, scoped files only.
- One phase per session/commit/PR. Save failures + decisions; don't rely on chat memory.

## Locked non-goals for Phase A
- No B canonical source migration
- No C confirmation gate
- No routing redesign
- No historical rewrites / internal id rename
- No claim full cross-dept autonomous tool-calling or production workflow completion
