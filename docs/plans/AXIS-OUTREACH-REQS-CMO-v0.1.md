# AXIS Outreach — CMO Requirements Memo v0.1

> Phase 0 requirements gathering · from CMO (มาร์ค) · status: draft, no commit
> Companion docs: PRD/ADR, Sales memo. Grounded in repo files only; no invented numbers.

**CMO requirements memo — AXIS Outreach Phase 0**
*From CMO (มาร์ค) · grounded in repo only · no numbers invented*

**1. CMO jobs in outreach**
- Offer/positioning: `marketing/brand.json` is truth — `positioning`, `value_props`, `links` (currently repo only). Offer copy may only say what's there + proof facts; no new claims.
- Campaign/sequence: concept = goal, audience, channel roles, cadence, KPI — same shape as `cmo_campaign_plan`, but as a draft campaign any channel (X, email, LINE) can use.
- Drafting in brand voice: `voice.attributes` (evidence-first, state limits first, EN-first + TH reply) and `voice.avoid` injected as constraints, not optional style hint.
- Test/experiment logging: every campaign links one hypothesis → `cmo_experiment_log(hypothesis, metric, result, decision, note)`; result must be a real metric from `marketing/metrics.json` (channels currently empty → "no data", never a guess).
- Reply triage: `cmo_reply_triage` categories — `opt_out` (highest priority), `auto_reply`, `complaint`, `interested`, `objection`, `not_now`, `question`, `other` — per channel; human decides, tool never echoes text.
- Channel cadence: X = organic, EN post + TH reply (see `x-kit-founding-testers.md`, 3/wk, Mon/Wed/Fri ~20:00 ICT); email = only via Owner-approved send path with verified address; LINE = Thai SME primary channel, planned as post-send copy/manual, no automation.

**2. MVP-0 needs (no sending)**
- Campaign model: `id`, `goal`, `audience`, `channel`, `language`, `status` (draft/needs-review/approved), `brand_hash` (brand.json sha256 at draft time), `brief_id`, `experiment_hypothesis`.
- Message fields: `subject?`, `body_en?`, `body_th?`, `reply_template`, `cta`, `links[]`, `personalization_tokens[]`, `honesty_suffix` (required), `source_proof[]` (facts it leans on), `version`.
- Personalization tokens: named allowlist (`{{first_name}}`, `{{repo}}`, …) — no free-form code; unresolved token = block.
- Link limits: ≤1 external link per message (Sellbird gap; our current `sales_pre_send_check` allows ≤2 — outreach should be stricter for cold copy).
- Brand-voice gate feedback: per-draft check returning pass/fail + the specific `voice.avoid` phrase matched, banned Thai claims (from `axis_thai.claims` rule), leftover placeholders, invisible chars, length caps (X ≤280 weighted; email body word cap).
- Approval UX: draft → gate result → owner approve/reject per message, exact-version approve (same pattern as Content publish gate); approval is never reuseable across edits.
- Reply taxonomy mapping: triage result stored against the sent message; `opt_out` → write address/domain to `sales/suppressions.json` (DNC) before any further draft.
- Experiment link: campaign record carries hypothesis id; a `result` can only be logged with a source metric row.

**3. Integration — no duplicate truth**
- CMO MCP **writes**: `marketing/briefs/*.md` (via `cmo_content_brief`), `marketing/experiments.jsonl` (append via `cmo_experiment_log`), outreach campaigns/drafts (new store, e.g. `marketing/outreach/`).
- CMO MCP **reads only**: `brand.json`, `metrics.json`, `sales/signals.json`, `sales/suppressions.json`.
- Content MCP drafts (`create_content_draft`, `create_video_script`, `campaign_id`) stay the production layer — outreach draft references its `brief_id`/`campaign_id`; it never stores its own copy of brand or metrics.
- Outreach holds no channel numbers; `cmo_channel_health` stays the single reader of `metrics.json`.

**4. Guardrails**
- No invented stats, claims, quotes, or testers; proof fields must cite `brand.json`/brief proof line only.
- Pre-release honesty suffix (`x-kit` full suffix + setup line) required on every public-facing draft; gate blocks drafts missing it or claiming E1 passed / App ready / multi-vendor.
- No auto-post/send/schedule anywhere in MVP-0; send stays Owner-only (same boundary as Sellbird `agent_policy`).
- Consent/opt-out: `opt_out` wins in triage; suppressions honored at draft time too (don't even draft to DNC); never scrape behind login, no guessed emails, no PII beyond what's needed.
- Never show keys/tokens/local env; error messages name fields, not secrets.

**5. Top 3 risks / requirements vs Sellbird**
1. **Gate parity is the real bar.** Sellbird's 529-line pre-send gate covers DNC, NFKC + invisible chars, merge-tag variants, banned phrases, links ≤1, ≤220 words — ours covers fewer. Outreach MVP-0 must port those *concepts* (clean-room, MIT; no AGPL code) or the gate gives false comfort.
2. **AGPL contamination.** Sellbird is AGPL-3.0-only, benchmark only; our extension already lives outside core — outreach core must be clean MIT code, no import/copy of Sellbird or `integrations/sellbird-thai` (AGPL-3.0) into AXIS Outreach.
3. **Channel ≠ email.** Sellbird assumes cold email; our market is LINE/Facebook-first with Thai dating/seasonality and banned claims ("รักษาโรค", "หายขาด"). A model that only fits email + English would either miss the Thai channel or be unsafe on claims; draft must be channel-aware and claim-checked from day one.
