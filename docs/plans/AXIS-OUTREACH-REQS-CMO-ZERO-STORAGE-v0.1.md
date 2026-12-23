# AXIS Outreach — CMO Requirements Memo v0.1 (ZERO-STORAGE directive)

> Phase 0 reconvene · from CMO (มาร์ค) · 2026-12-21 · status: draft, no commit
> Supersedes storage-dependent asks in `AXIS-OUTREACH-REQS-CMO-v0.1.md` (kept for history)
> Constraint: Owner directive — AXIS Outreach stores NO personal data and avoids storage entirely
> (stateless, advisory text checks/suggestions only; no campaign/contact/draft persistence; no send/inbox)

**1. CMO jobs still served statelessly (pure input → findings, nothing written)**
- Brand-voice check: body text vs `marketing/brand.json` `voice.avoid` / `voice.attributes` cues — read-only.
- Claims check: Thai banned claims (same rule family as `axis_thai.claims`: e.g. "รักษาโรค", "หายขาด", guarantee wording) + unverified-number/stat pattern warnings.
- Honesty suffix check: pre-release suffix (E1-not-passed wording) present — string/pattern presence only.
- Mechanics: merge-tag variants (`{{…}}`, `{…}`, `%…%`, `[[…]]`), external links ≤1, channel caps (X ≤280 weighted; email ≤220 words; LINE), leftover placeholders, invisible chars/NFKC.
- Reply triage suggestion on pasted text: category + suggested action, advisory, input never echoed.
- Offer/claims pre-check: paste offer text, get which sentences need proof or rewrite before any send.
- Draft critique/rewrite: module makes no model call (PRD FR-64) — returns findings; the agent in its own session rewrites in brand voice; nothing stored.

**2. Jobs lost — and human-owned replacements**
- Lost: campaign store, draft versions, outbox/approval queue, reply inbox/thread log, stored message↔experiment link, stored DNC/suppression memory.
- Replaced by: campaign lives in the user's chat/doc; brief still via `cmo_content_brief` → `marketing/briefs/` (CMO contract, no PII); approval stays human in their own client; metrics stay in `marketing/metrics.json`; experiment logged by human/CMO via `cmo_experiment_log` only when real numbers exist.
- `opt_out` triage result → advice only: "add this address/domain to your own suppression list" — module writes nothing.

**3. Input / output contract**
- In: `channel` enum (`x_post` | `x_reply` | `email` | `line`), `subject?`, `body` (single text), `language?`; no recipient name/email/company needed — no recipient PII accepted at all.
- Out: deterministic findings list — `rule_id`, `severity` (`block` | `warn`), offset/length of match, Thai-friendly suggestion text; verdict = any `block`.
- Reading tracked non-PII `brand.json` is allowed; module never writes. Fail-closed: missing/invalid brand config → `brand_unconfigured` finding, voice verdict = not-passed (never silent pass); generic checks still run.
- No logs of input, no telemetry, no hashes of input.

**4. Guardrails**
- Advisory only; no auto-post/send/schedule; no module LLM call.
- No invented claims/stats: rules flag, never generate proof.
- Honesty suffix mandatory for public-facing channel; channel-aware caps applied; warnings never flip verdict to pass silently.
- Errors name rule ids and field names only — never echo pasted text or any PII.

**5. Acceptance criteria + top 3 risks**
- AC: two identical calls → identical findings; filesystem snapshot before/after = zero new/modified files; zero network calls; no model call; missing brand → fail-closed finding; output contains rule ids + offsets only (no input substring); every block has a Thai suggestion; channel matrix caps tested.
- R1 — Understood: no reply inbox or stored history means CMO cannot measure reply rates or suppress repeat `opt_out`; experiment loop becomes manual (human copies numbers to `marketing/metrics.json`).
- R2 — Stateless checks verify form (suffix string, banned words), not truth: a draft can pass the gate while citing a stale proof; human proof review stays mandatory.
- R3 — Triage enum drift: CMO `cmo_reply_triage` categories (opt_out, auto_reply, complaint, interested, objection, not_now, question, other) differ from Sales shared enum (unsubscribe, objection, pricing_question, interested, info_request, other, empty) — resolve single enum home (PRD OQ-6) before shipping, else two vocabularies.
- Pet peeves: silent pass on missing brand config; echoing pasted PII in errors/suggestions.
