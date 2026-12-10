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

### Phase A — rename + production intake + prompt restructure  [done]
**Merged PR #205 · merge `e07cb38` · CI 7/7 · local 2481 passed / 0 failed / 3 skipped · real browser + checkpoint.**
**Commits:** `a479917` implementation · `e07cb38` merge into `main`.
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

### Phase B — canonical external `SOUL.md` source  [done]
**Merged PR #207 · merge `58309e5` · CI 7/7 · checkpoint.**
- Canonical source: `solocorp_app/prompts/AXIS-CORE-SOUL.md`
- `AXIS_CORE_SYSTEM_PROMPT` reads that packaged Markdown; `build_system_prompt()` applies
  `{routes}` `{enabled}` `{connected}` `{provider}` `{model}` `.format(...)`; no divergent second copy.
- Package-data `solocorp_app = [..., "prompts/*.md"]`.
- Tests: source==rendered-source `.format`, all placeholders, no embedded duplicate,
  actual `pip wheel` + zip source check.
- **Phase A checkpoint complete.** Separate PR; do not merge A+B.

### Phase C — Confirm Brief execution gate  [done]
**Merged PR #208 · merge `0fcde65` · CI 7/7 · local full product test + real browser + checkpoint.**
- `POST /chat/draft` validate + render exact `Confirm Brief`; no conversation/task/provider/tool/artifact before confirm.
- `POST /chat/confirm` requires explicit `confirm=yes` + server-stored `draft_id`, `version`, `brief_sha256`.
- Confirmation panel `Confirm / Edit / Cancel`; Edit creates new version + sha; Cancel discards.
- Server stores exact brief + conversation id; confirm ignores replacement brief; confirmation consumed atomically; replay cannot run twice.
- Confirm forwards stored brief to original `submit_chat`; required args + routing remain original checks after confirm.
- Home composer `/chat/draft`; **legacy `POST /chat` backwards-compatible explicitly confirmed intake**.
- Confirmation `Objective / Scope / Next Steps`; no invented route checks before confirmation; Confirm ≠ publish.
- Tests implemented for nothing runs before confirm; exact version/hash; edit; cancel; no duplicate; legacy;
  existing + new conversation; no provider/tool/task/artifact side effects.
- Additional regression coverage retained for required args; supported/unsupported routes; disabled matching module
  in original routing + Phase A; Confirmation layer forwards only after explicit version confirm.
- **Checkpoint Phase B + A complete; Owner locked A+B+C.** Separate PR.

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
