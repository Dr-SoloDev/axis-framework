# PRD: AXIS Outreach v0.1 — own MIT outreach engine (Sales + CMO)

| Field | Value |
|:--|:--|
| **Product** | AXIS Outreach — deterministic outreach engine (import → signals → campaign/outbox → gate → human approval → audit) |
| **Status** | 🟡 **D1 draft** — Owner/CEO approved building it (2026-12-20); scoped here, **not implemented, not committed** |
| **Date** | 2026-12-20 |
| **Outcome owner** | Product (โปรดัค) · Build: CTO + Sales/CMO specialists · Checker ≠ maker |
| **Serves** | AXIS Sales (เซลส์) + CMO (มาร์ค); audit by CTO/COO |
| **Architecture (sibling Phase-0, `Proposed`)** | `decisions/ADR-044-axis-outreach-module-architecture.md` · `outreach/README.md` (data contract, MVP-0) |
| **Sibling Phase-0 memos** | `docs/plans/AXIS-OUTREACH-REQS-SALES-v0.1.md` · `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` |
| **Parents** | ADR-041 (1 MCP = 1 dept) · ADR-043 (open-core) · ADR-040 (single source of truth) · ADR-030 |
| **Inputs** | `docs/plans/SELLBIRD-ANALYSIS-v0.1.md` · `docs/plans/THAI-SIGNAL-CATALOG-v0.1.md` · `sales/README.md` · `marketing/README.md` · `docs/STATUS.md` |
| **Sellbird** | AGPL-3.0-only v0.5.0 beta, 56 MCP tools (fact, `SELLBIRD-ANALYSIS` §2) — **benchmark only, optional, separate process; never imported or depended on** |

> **Marking rule:** `❓ASSUMPTION` = default to confirm; `⚠️OQ-n` = open question (§10); `Δ` = delta requested against ADR-044 / `outreach/README.md` (§11). Everything else is a fact from a named file or a requirement we are choosing.

---

## 1. Problem & why build our own

**Problem.** AXIS Sales and CMO can write and check copy, but there is no way to go from "a Thai SME we can help" to "a gated, human-approved, evidence-backed outreach item" using our own files. The only discovery/outbox tooling we have touched is Sellbird, configured outside the repo (`docs/runbooks/SELLBIRD-MCP.md`) — its data, stages and gate are not ours, and its licence is AGPL.

**Why build own (decision, not preference).**

| Reason | Fact / requirement it rests on |
|:--|:--|
| **Licence** | Repo is MIT (`pyproject.toml`; ADR-043 fact #1). Sellbird is AGPL-3.0-only (`SELLBIRD-ANALYSIS` §2 #1); AGPL cannot merge into an MIT repo. Our engine = MIT core; Thai playbooks/packs may be a Domain Pack (ADR-043 D1) — engine stays core. |
| **Org integration** | Sales owns pipeline numbers (`sales/pipeline.json`), CMO owns brand/briefs (`marketing/`), Content owns media/approvals. Sellbird has its own companies/prospects/outbox/stages — a second source of truth we must not create (ADR-040). |
| **Evidence** | Every step leaves a checkable record: gate verdict, approval bound to a content hash, SHA-256 evidence under `bus/evidence/` — same standard as Content (`record_human_approval`, evidence bundles). |
| **Thai signals** | Moat is Thai public-source signals (`LINE_OA_PRESENT`, `SOCIAL_ONLY`, `NO_ONLINE_BOOKING`… — `THAI-SIGNAL-CATALOG` §3; LINE is the SME channel, not email — §4 #1). Sellbird's web signal codes do not cover this. |
| **Human-in-loop by construction** | No send, no approve by agent, fail-closed when the suppression file is missing; approval binds the exact draft hash. |
| **Sellbird stays** | Optional benchmark/coexistence (separate process, Owner's config). Nothing in AXIS Outreach imports it — FR-61. |

**Not claiming:** that email is the right channel for Thai SMEs, or that cold email will deliver. Those are Phase 2 questions (R1, ⚠️OQ-5).

---

## 2. Goals, non-goals, scope

**Goals**
1. Turn a discovered Thai business into a **draft that passed a deterministic gate** plus a **human-approved, hash-bound record** — local files, MIT.
2. Single sources of truth: signal *definitions* = `sales/signals.json`; DNC = `outreach/suppressions.json` (ADR-044 D2: canonical); pipeline/stage = Sales MCP; brand/brief = `marketing/`; no copies.
3. Every state change auditable; 0 secret leaks; 0 send paths until Phase 2.
4. Fits ADR-041: `outreach` is a **shared platform service module**, not a department (ADR-044 D1).

**Non-goals (v0.1)**
- Full CRM (Sales owns `sales/pipeline.json` + Sales MCP; outreach does not link deals in MVP-0 — ADR-044 D2).
- LinkedIn automation, scraping behind login, guessing emails (`THAI-SIGNAL-CATALOG` §6; Legal §2.2).
- Auto-send, auto-approve, agent-as-approver, warmup network, paid verifier, hosted multi-user, billing.
- Pricing/discount/contract approval (Owner only).

**Scope**

| Phase | In | Out |
|:--|:--|:--|
| **MVP-0 — no sending, no network, no LLM inside the module** | Import (company/contact/signal) → campaign → outbox draft (agent-written) → **deterministic gate** → approval request → **human-written approval** → derived states → events/evidence; reply taxonomy recorded only | send, mailbox credentials, IMAP, auto-approve, crawler, model call inside module |
| **MVP-0-opt-in (Δ, after Owner allowlist)** | Explicit `discover osm` / `fetch public page` — network only on explicit invocation, never automatic | background crawl, login-walled sources, LinkedIn |
| **MVP-1 / P2** | Send/receive via Owner's own mailbox (ADR-044 D7 conditions), reply ingest → triage → deal activity via Sales MCP | auto-reply, multi-sender |
| **P3** | App page (queue + approve), LINE/Thai channels, allowlist expansion, fit calibration, experiment log via CMO | — |

---

## 3. Personas & jobs

| Who | Job to be done | Tools they touch | Must NOT be able to |
|:--|:--|:--|:--|
| **Owner** | Decide if an item leaves the building; see exactly what, to whom, why | human approval CLI (writes `approved`/`rejected`), evidence bundle, read tools | — (Owner decides) |
| **Sales (เซลส์)** | Find accounts with observable signals, qualify, keep pipeline honest, log activity, forecast | Sales MCP (15 tools at `axis-sales-mcp`: `sales_pipeline_summary`, `sales_deal_health`, `sales_forecast`, `sales_log_activity`, `sales_import_deals`, `sales_signals`, `sales_reply_triage`…) + outreach read/write-draft tools | Write pipeline numbers except via Sales MCP; approve |
| **CMO (มาร์ค)** | Brand voice, brief + offer/claims, campaign, draft review, reply taxonomy, experiments | CMO MCP (8 tools: `cmo_brand_guide`, `cmo_content_brief`, `cmo_campaign_plan`, `cmo_reply_triage`, `cmo_experiment_log`…) + outreach read tools | Approve; publish/send |
| **CTO / COO** | Module placement, guard tests, evidence verification, handoff governance | tests, `verify.sh`, evidence, registry | Business approval |

---

## 4. End-to-end journeys & states

**J-1 Import → company/contact.** Agent calls `outreach_import_companies(rows)` / `outreach_import_contacts(rows)` → row-by-row validation, append-only (`companies.jsonl`, `contacts.jsonl`) → duplicate `id` supersedes (append). Contact whose email/domain matches `suppressions.json` is **skipped and never stored** (`suppressed: n` reported).
**J-2 Signal observation.** `outreach_record_signal({company_id, code, value_text|value_num, source_url, observed_at})` → code checked against `sales/signals.json` catalog; `confirmed` is always `false` (module never confirms). **Fact: all 9 catalog codes are `confirmed: false` today.**
**J-3 Qualify + fit (derived, read-only).** `outreach_lead_view(company_id)` (Δ read tool) returns joined company + contacts + observations + deterministic fit + qualification (`qualified` when ≥1 observation with source+time, ≥1 contact path, a channel; else `not_qualifiable` listing what is missing). Nothing is stored for this.
**J-4 Campaign.** `outreach_create_campaign` (status `draft`, channel `email`) referencing a CMO brief (`brief_ref`, read-only) → `campaigns.json`.
**J-5 Outbox draft.** Agent writes copy in its own session → `outreach_draft_message(campaign_id, contact_id, subject, body)` → immutable draft in `outbox.json` + `draft_sha256`; to change copy create a new draft with `supersedes`.
**J-6 Gate.** `outreach_pre_send_gate(draft_id)` → `verdict: pass|blocked`, `checks[]`, `reasons[]`, `send:false`. A **blocked verdict is a valid recorded outcome**, not a bug.
**J-7 Approval request → human decision.** `outreach_request_approval(draft_id)` writes `approvals/<id>.json` with `decision: "pending"` + gate snapshot (the only thing a tool may write). **A human** writes `approved`/`rejected` (with `decided_at`, `approved_by`) — human-only CLI, TTY required (§M6). Approval is valid only if all 5 conditions in `outreach/README.md` hold.
**J-8 Send (P2 only).** `approved` → `sent_externally` with approval re-validated; never in MVP-0.
**J-9 Reply → triage → deal (P2).** Explicit pull from Owner's mailbox → thread record → shared-enum classification + `prompt_injection_flag` → human confirms unsubscribe → suppression append; deal change proposed via `sales_log_activity`.

**States (derived, never stored — `outreach/README.md`)**

| Entity | States | Derived from |
|:--|:--|:--|
| Contact eligibility | stored · skipped (`suppressed`) | suppression match at import |
| Draft | `draft` → `pending_approval` → `approved` \| `rejected` · `superseded` · `gate_blocked` (no pending request possible) | last valid `outbox.json` row + approval record + later draft naming it in `supersedes` |
| Campaign | `draft` → `active` → `archived` (MVP-0 creates `draft` only) | campaign row + status events (Δ) |
| Approval | `pending` → `approved` \| `rejected` \| `revoked` | approval record (tool writes `pending` only) |

---

## 5. Functional requirements (each testable)

### M1 — Data contract & storage (`outreach/`)

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-01 | Contract follows `outreach/README.md`; `outreach` module is the single writer; missing/invalid file → `missing_data` / `invalid_data` with path; never a guess. | fixtures: missing, broken JSON, bad row |
| FR-02 | Files: `companies.jsonl`, `contacts.jsonl`, `signals.json`, `campaigns.json`, `outbox.json`, `approvals/<id>.json`, `suppressions.json`, `events.jsonl`. All data files gitignored (`outreach/*` ignored, `!outreach/README.md`). | ignore test (`git check-ignore`) |
| FR-03 | Append-only everywhere; effective record for an id = last valid row; no edit/delete path exists; compaction is human-offline only. | prefix-hash unchanged after ops; no delete tool |
| FR-04 | IDs match `^[a-z0-9][a-z0-9_-]{0,63}$` (no path traversal, no spaces); reject with `invalid_id`. | traversal fixture |
| FR-05 | Timestamps ISO-8601 with offset; every company/contact/signal row requires `source_url` (http/https) + `observed_at` → `missing_source`; Buddhist-era years (พ.ศ.) converted before comparing. | Thai date fixture |
| FR-06 | Bad rows are reported with problems and excluded, never dropped silently; a write validates first and rejects bad input without appending. | mixed fixture → counts + reason codes |
| FR-07 | `draft_sha256 = sha256(utf8(NFC(subject) + "\n" + NFC(body)))`; recomputed on check, never trusted from input. | tamper fixture → `hash_mismatch` |
| FR-08 | No secrets in tree: no API key/SMTP/IMAP password/token field in any file; loader refuses a file containing a `password`/`secret`/`token` key. | secret scan + fixture |
| FR-09 | PII boundary: contacts/emails and approval trail are runtime data (gitignored); tracked under `outreach/` = `README.md` only. | tracked-file scan |

### M2 — Import & (opt-in) discovery

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-10 | `outreach_import_companies(rows)`: required `ts, id, name, source_url, observed_at`; optional `domain, website, country, note` (≤1000 chars); same `id` supersedes; returns `{accepted, rejected[{row, reason_code}]}`. | per-field reject matrix |
| FR-11 | `outreach_import_contacts(rows)`: `company_id` must exist (else rejected); email lowercased on check; `email_status` ∈ `{verified, risky, guess, invalid, unknown}` default `unknown`; suppressed contacts skipped and **not stored**. | unknown company; suppressed skip |
| FR-12 | Import tools never set `email_status: verified` on their own; `verified` requires `verified_source` + `verified_at` in the row (Owner/verifier supplied) else downgraded to `unknown` and reported. | fixture |
| FR-13 | **No email guessing:** no address-generation code path exists; no login-bound sources; no browser automation; no LinkedIn. | grep + code scan |
| FR-14 | No automatic network in MVP-0 (ADR-044 D4.2): the module never fetches `source_url`. `source_url` is provenance for a human to check. | import scan; socket-blocked run |
| FR-15 | **Δ opt-in discovery** (P1-opt-in, after Owner source allowlist ⚠️OQ-4): `outreach discover osm` / `outreach fetch <url>` run only as an explicit separate CLI command; cap results (default 50); refuse non-http(s), denylisted hosts, `robots` disallow; record `{target, network:true, result_count}`; failure → `network_error`, 0 rows written. | fake transport + robots fixtures |

### M3 — Signals & lead view (observed / confirmed / inferred)

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-16 | `outreach_record_signal` requires `id, company_id, source_url, observed_at`; `code` must exist in `sales/signals.json` catalog (unknown → `unknown_signal_code`); `confirmed` forced `false`. | 9-code catalog fixture; forced-false test |
| FR-17 | No tool writes `sales/signals.json`; confirmation is a human/CMO edit of the catalog only. | write attempt refused |
| FR-18 | Output keeps `observed` (row with source+time) / `confirmed` (catalog `confirmed:true`) / `inferred` (agent note, max 1 line, labelled) separate — never blended. | snapshot test |
| FR-19 | `outreach_lead_view(company_id)` (Δ read tool): joined view + `qualification` (`qualified` \| `not_qualifiable` + missing list) + deterministic **fit** from weights (initial proposal 30/30/25/15, `THAI-SIGNAL-CATALOG` §5 — not a fact) with per-component reason + `fit_weights_version`. Same input → same output; no LLM; `inferred` adds 0. | repeat-run compare; unconfirmed catalog codes labelled |
| FR-20 | Fit/qualification are advisory and **not stored**; no status field to drift. | derivation test |

### M4 — Campaign & outbox

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-21 | `outreach_create_campaign`: required `campaign_id, name, goal, channel, created_at`; `channel` = `email` only (other values rejected until their phase); `brief_ref` optional pointer to a CMO brief, read-only, **brief content never copied** into `outreach/`; creates `draft` only. | channel matrix; brief not copied |
| FR-22 | `brief_ref`, when present, resolves to a readable file; missing → `missing_data` reported, not invented. | fixture |
| FR-23 | **Δ campaign fields** requested: optional `opt_out_text`, `sender_name`, `sender_reply_to` (needed by gate/deferral below); absent → engine defaults (`outreach/README.md` currently has none). | schema test after Δ |
| FR-24 | `outreach_draft_message(campaign_id, contact_id, subject, body)`: requires existing campaign + contact (contact belongs to a known company), draft immutable, `supersedes` chain for edits, one active (non-superseded, non-rejected) draft per (campaign, contact). | duplicate active → `already_exists` |
| FR-25 | Draft body may carry only fields resolved from the referenced contact/company for merge tags; no other lead data is injected. | fixture |
| FR-26 | `outreach_campaign_status(campaign_id="")`: campaigns + drafts + derived approval state + gate verdict summary; read-only. | snapshot test |

### M5 — Deterministic pre-send gate (the core)

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-27 | `outreach_pre_send_gate(draft_id)` is pure & deterministic: same input → identical verdict/checks (only `evaluated_at` differs); no network, no model, stdlib only; output `{verdict, checks[], reasons[], send:false, gate_version}`. | run-twice compare; AST import scan; socket-blocked |
| FR-28 | `gate_version` constant recorded in every check result and approval snapshot; rule change without version bump fails a test. | bump-guard test |
| FR-29 | Missing/invalid source file → `verdict: blocked` with `missing_data`/`invalid_data` (fail-closed, never "nothing to check"). A blocking check that raises → `blocked`, reason `check_error`. | fault-injection |
| FR-30 | Preconditions: draft exists, not superseded; campaign exists, not archived; contact exists. | per-condition fixtures |
| FR-31 | Recipient: contact email present; `email_status == "verified"` (with source/date per FR-12); not suppressed (suppression file must be readable). | status matrix (5 values) |
| FR-32 | Suppression: email lowercased exact; domain exact **or subdomain**; skipped at import *and* re-checked at gate. | domain + subdomain tests |
| FR-33 | Subject: non-empty, single line, ≤80 chars after normalization. | per-rule tests |
| FR-34 | Body: non-empty, ≤1,200 chars; **Δ ≤220 words is a block** (README lists it as a warning — Sales memo lists it as block; PRD asks to promote). | per-rule tests |
| FR-35 | Normalization before matching: NFC for hash; NFKC + collapse whitespace for checks; invisible/zero-width stripped for matching only, original untouched; **Δ invisible chars → warn, not block** (ZWSP is legitimate in Thai). | Thai corpus (ZWSP, NFKC, พ.ศ.) |
| FR-36 | Merge tags: `{{…}}` or `{…}` unfilled → block with field name; **Δ also detect `%…%`, `[[…]]`**; allowed field names = fields of the referenced contact/company. | 4 syntax tests |
| FR-37 | Banned phrases: `marketing/brand.json voice.avoid` + module rules list; normalized substring match; block names matched index. | positive + negative per source |
| FR-38 | Links: >1 http(s) link → block; non-http(s) link position → block; `mailto:` opt-out not counted. | fixtures |
| FR-39 | Opt-out wording present: body contains a phrase from the versioned rules list, or the campaign `opt_out_text` when present (Δ); missing → block. | fixture |
| FR-40 | Claims: if `brief_ref` is readable, numeric/superlative tokens not in the brief → **warn** `claims_unmatched`; brief unavailable → reported `skipped: brief_unavailable` (never silently passed). | fixture |
| FR-41 | Warnings (word-count only if not promoted, exclamation marks) never flip the verdict. | warn fixture |
| FR-42 | Gate is terminal for approval: `outreach_request_approval` refuses unless verdict `pass` for the current draft hash (`gate_failed`); sha mismatch → `hash_mismatch`. | stale-hash test |

### M6 — Approval (human-written, hash-bound)

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-43 | `outreach_request_approval(draft_id)` writes **only** `decision: "pending"` + gate snapshot + `draft_sha256` + `requested_at/by`. No tool writes `approved`/`rejected`/`revoked` (hard test: no such code path). | code scan + write attempt |
| FR-44 | Human decision is a **human-only local CLI**: `solocorp outreach approve|reject <approval_id> --note …`. Refuses when stdin is not a TTY (`human_required`); no `--yes`, no env bypass, no batch; records `approved_by` (non-empty OS user), `decided_at`, `decision`. | piped-stdin refused; unknown flag refused |
| FR-45 | Append-only: human decision is a new record/line (never edits a pending record); `revoked` is possible only by a human. | hash-of-history test |
| FR-46 | Validity = all 5 conditions in `outreach/README.md`: `approved` + `approved_by`, hash equals current draft, ids exist & not superseded, contact not suppressed & campaign not archived, gate re-evaluates `pass`. Any failure → `blocked` + reason code. | 5 negative tests |
| FR-47 | Maker ≠ approver: `approved_by` must be human (CLI path) and must not equal the drafting actor id; else `maker_cannot_check`. | fixture |
| FR-48 | Approval never means sent: state stays `approved`; no credential read; `sent_externally` never appears in MVP-0. | post-approve assertion |
| FR-49 | Reading the queue is allowed to any caller: `outreach_campaign_status` returns `pending_approval` items with hash, gate summary, contact (masked), age. No approve/reject action in the tool list. | tool-list test: no send/approve/reject |

### M7 — Reply ingest & triage (P2; schema only in MVP-0)

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-50 | Thread records `{thread_id, contact_id/company_id, ts, direction, message_sha256, classification, injection_flag, note_by}` — stored in own log (ADR-044 D7), never in `outbox.json`. | fixture |
| FR-51 | Classification uses the **single shared enum** from `sales_reply_triage` (today: `unsubscribe, objection, pricing_question, interested, info_request, other, empty`) + `prompt_injection_flag`; no fork. Single home for the enum = ⚠️OQ-6. | enum drift test |
| FR-52 | `unsubscribe` / bounce → **proposes** suppression entry; human confirms; never automatic. | proposal-only test |
| FR-53 | Triage is advisory: never changes deal stage; emits a `sales_log_activity` payload for the Sales MCP to write. | payload test; no write to `sales/` |
| FR-54 | No auto-reply, ever; a reply is a new draft through the same gate + approval path. | code scan |

### M8 — Audit, events & evidence

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-55 | Every write tool appends one line to `events.jsonl`: `{ts, event, actor, ids, draft_sha256?, bus_forwarded:false}`; event enum per README + `approval_decided` (Δ, human CLI). Never body/email/credentials in events — ids and hashes only. | event assertions; PII scan of events |
| FR-56 | Human CLI decision also appends evidence bundle `bus/evidence/outreach/<YYYY-MM-DD>/<approval_id>/`: `MANIFEST.json` (what/who/when, signal `source_url`+`observed_at`, gate checks, exit codes), gate snapshot, decision record, `SHA256SUMS`, `verify.sh`; contact email stored hashed (`sha256:<12>`), not full (Legal §3). | bundle listing; verify.sh exit 0 |
| FR-57 | `solocorp outreach verify <evidence_dir>` exits 0 only when every hash matches; tamper → non-zero. | tamper tests |
| FR-58 | Evidence is local, not committed (Central Bus only — `STATUS` F-5); bus forward is best-effort and never blocks a local write (`bus_forwarded:false`). | git-ignore + failure-path test |
| FR-59 | Failed commands record exit code + stderr; "cannot verify" is never reported as pass. | fault test |

### M9 — Integration & clean-room boundary

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-60 | Reads `sales/signals.json` (catalog) and `marketing/brand.json` + `brief_ref` read-only; **never writes** `sales/` or `marketing/`; **never reads/writes `sales/pipeline.json`** in MVP-0 (ADR-044 D2; deal creation stays with Sales/human); Content referenced by id only. | write/read attempt refused |
| FR-61 | Zero Sellbird coupling: no `import sellbird`, no copied prompts/lists/fixtures, no path dependency; clean-room sign-off trailer per contributor (Legal memo §1.2); tainted contributors excluded (Legal R1). | grep + test; sign-offs in PR |
| FR-62 | No new department: `departments.json` gains no operational entry; registration as shared service module needs Owner acknowledgement of the `shared_services` layer (ADR-044 OQ-1). Tool list has no send/approve/reject/resume/pause. | `tests/test_departments_map.py` + tool-list test |
| FR-63 | Sellbird may run beside it as an Owner-configured external process; no sync, no shared store, one tool at a time from the Owner's side. | documented + no code link |
| FR-64 | No separate LLM provider: the module makes **no model call**; copy is written by the agent in its own session (its configured provider) and stored by `outreach_draft_message`; when no provider is configured the agent yields `draft_unavailable` — never a fabricated draft. | import scan; no-provider note |

---

## 6. Non-functional requirements

| ID | Requirement |
|:--|:--|
| NFR-01 | Local-first: MVP-0 module makes no network call and no model call; the only network path is the opt-in discovery CLI (FR-15); no telemetry. |
| NFR-02 | Secrets never stored, logged, or in evidence; env limited to `SOLOCORP_OUTREACH_DIR` + `SOLOCORP_OUTREACH_NOW` (deterministic time, ADR-044 D4.1); secret scan 0 findings. |
| NFR-03 | Append-only logs + pending-only approval writes; human decisions append new records. |
| NFR-04 | Evidence carries SHA-256 + verifier that exits non-zero on tamper. |
| NFR-05 | Gate deterministic, stdlib-only, fail-closed on missing data or erroring check. |
| NFR-06 | Performance: no invented target — D3 records gate median/p95 over ≥20 cases; file reads O(n) acceptable for MVP-0 file sizes. |
| NFR-07 | Python 3.12, repo CI invocation; no new runtime dependency in MVP-0. |
| NFR-08 | Thai text is never mangled (NFKC + ZWSP corpus round-trips); docs/CLI Thai+English. |
| NFR-09 | Every tool returns structured JSON with `ok`, `code`, `data|error` (consistent with existing MCPs). |
| NFR-10 | Errors are honest: `missing_data` / `invalid_data` / `network_error` / `not_implemented` — never a guessed value; a blocked gate verdict reports every failing check. |
| NFR-11 | Retention proposal (Legal §2.5: contact/signal 12 mo from `observed_at`; unapproved draft 30 d; suppression kept) is **report-only** until Owner + counsel confirm (⚠️OQ-3). |
| NFR-12 | Linux host only in MVP-0; Windows/macOS untested (state it, don't claim). |

---

## 7. Success metrics & gates for MVP-0 (measurable)

| # | Gate | Measured by |
|:-:|:--|:--|
| G-1 | **One real campaign drafted → gated → human-approved with our tools**: ≥1 draft in state `approved` with valid approval record + evidence bundle | files exist; `verify.sh` exit 0 |
| G-2 | **100%** of drafts in `pending_approval`/`approved`/`rejected` have exactly one gate verdict matching the current `draft_sha256` | script over `outreach/` |
| G-3 | **0** `approved` drafts whose approval hash ≠ recomputed draft hash; **0** approvals with empty `approved_by` | `outreach verify` + tests |
| G-4 | **0** send paths: no send/approve tool in tool list; no `smtplib`/`imaplib`/HTTP import in module code; `sends:false` in `module_info` | tool-list + import scan |
| G-5 | **0** secret findings in `outreach/`, events, evidence | secret scan + `privacy_guard.py` |
| G-6 | **0** PII in tracked files; all data files confirmed gitignored | `git check-ignore` + regex scan |
| G-7 | **0** Sellbird imports/copies; sign-off per contributor | grep + test + PR trailers |
| G-8 | Gate matrix: every block rule ≥1 pass + ≥1 block test; suppression domain+subdomain; Thai corpus (ZWSP, NFKC, พ.ศ.); 1 fault-injection; 1 tamper → non-zero exit | pytest list + exit codes |
| G-9 | Module has **D2** (real run output + exit code) and **D3** (≥20-task table: expected / actual / root cause), maker ≠ checker | `bus/evidence/` + `profiles/CERTIFICATION-REGISTRY.md` |
| G-10 | Cost: **0** paid API calls on the MVP-0 path (module makes no model call; draft text written in the agent's session, ledger lines counted) | token ledger |
| G-11 | Pilot time-to-first-approved-draft recorded (no target; feeds P2 estimate) | session log |

**A blocked gate is a record, not a project failure** — e.g. unverified email blocks every draft until Owner supplies a verified source. Expect G-1 with 1–3 items, not volume.

---

## 8. Phases & timeline (estimates; 1 day ≈ focused implementation + tests)

| Phase | Work | Exit | Estimate |
|:--|:--|:--|:--:|
| **P0 — docs** | This PRD + ADR-044 + `outreach/README.md` + Sales/Legal memos; answers to §10; sign-off list; D1 note (§12) | Owner/CEO sign scope; Owner acks `shared_services` layer; Legal items assigned | 1–2 days |
| **P1 — MVP-0** | FR-01…FR-14, FR-16…FR-49, FR-55…FR-64 (M1–M6, M8, M9); 13 tools per ADR-044 + Δ-1 read tool; tests; D2; D3 ≥20; 1 real approved draft | G-1…G-11 | 3–5 days |
| **P1-opt-in** | Opt-in discovery CLI (FR-15) after Owner source allowlist; Δ items accepted | allowlist signed; network tests | +1–2 days |
| **P2 — send/receive** | Owner's mailbox only; send only a valid `approved` record (re-validated); per-day cap + quiet hours (config); bounce/unsubscribe → suppression; explicit reply pull; FR-50…FR-54; activity via Sales MCP; ADR-044 D7 conditions | Human counsel sign-off (Legal R5) + Owner; D3 for send path; test to Owner's own address only | 3–5 days |
| **P3 — App page / Thai channels** | Queue + gate detail + approve in `solocorp_app` (human UI, approval still human-authored); LINE/Thai channel handling (separate decision); allowlist expansion; fit calibration; experiment log via CMO | App page D3; Owner decisions on channels | after P2 |

**Dependency:** P2 is blocked until Thai counsel review (Legal §2.6, R5) and Owner's verified-email source (OQ-2). P0/P1 do not need them.

---

## 9. Risks & mitigations

| # | Risk | Mitigation |
|:-:|:--|:--|
| R1 | **Deliverability** — cold email to Thai SMEs may not land; unverified emails block most drafts | MVP-0 sends nothing; P2 gated on verified source + domain decision; never promise "sendable" (Sales memo risk 3) |
| R2 | **Privacy / PDPA** — controller basis, retention, deletion rights unresolved | minimise data; PII gitignored; `source_url`+`observed_at` mandatory; human counsel before P2 |
| R3 | **Source ToS** — scraping limits, ODbL on OSM rows, platform terms | denylist + robots + rate limit; Owner-signed allowlist (Legal R4); discovery is opt-in CLI only |
| R4 | **Scope creep into CRM** | Sales owns pipeline; outreach does not read/write `sales/pipeline.json`; no second stage set |
| R5 | **Clean-room violation** (AGPL contamination) | Legal memo §1.1 boundary; sign-off trailers; tainted-list exclusion; no-sellbird-import test |
| R6 | **Two sources of truth** — the sibling docs disagree on two points (§11): DNC file and the gate word-cap level | decided here as Δ/OQ; no union-read of two suppression lists; one gate implementation |
| R7 | **False confidence** — an `approved` record is not a delivered email | state says `approved`, never `sent`; README honest limits repeated in output; no deliverability check claimed |
| R8 | Approval fatigue | queue shows signals + sources; reject reason codes; no batch approve in MVP-0 |
| R9 | **Prompt injection via replies** (P2) | shared `prompt_injection_flag`; triage advisory; never auto-act on reply text |
| R10 | Rule churn (gate version drift) | `gate_version` recorded in checks + approval snapshot; bump-guard test |

---

## 10. Open questions

| # | To | Question | Blocks |
|:-:|:--|:--|:--|
| OQ-1 | Owner | Ack the new `shared_services` layer in `departments.json` (`mcps:["outreach"]`, not a department) — ADR-044 D1/OQ-1. *(Placement itself is settled: platform module `outreach`, tool prefix `outreach_`.)* | P1 registration PR |
| OQ-2 | Owner | How does an email become `verified` in MVP-0 (Owner-confirmed with source+date, or an external verifier at a cost)? | G-1 realistic |
| OQ-3 | Owner/Legal | Retention defaults (12 mo / 30 d) approved? Confirm `sales/suppressions.json` (legacy, tracked) is frozen and removed after the canonical `outreach/suppressions.json` migration (Legal R3, ADR-044 OQ-2). | P1 |
| OQ-4 | Owner/Legal | Source allowlist for opt-in discovery; may OSM-derived rows be stored given ODbL (Legal R4)? | P1-opt-in |
| OQ-5 | Owner/CMO | Confirm the 9 catalog codes (`confirmed:true` via `sales/signals.json`) and the fit weights (30/30/25/15 is a proposal). | FR-19 quality |
| OQ-6 | CTO/Sales | Reply taxonomy single home before P2 (Sales MCP owns it today, outside repo; enum lacks `wrong_person`/`ooo` from the Sales memo). | P2 |
| OQ-7 | CTO | Evidence bundle: `solocorp_app/evidence.build_bundle` is task-scoped (`TaskTracker` task id) — reuse by creating a task record, or write an outreach bundle in the same `SHA256SUMS`/`verify.sh` format? Also confirm adding `bus/evidence/outreach/` to retention report-only. | FR-56 |
| OQ-8 | Owner (Legal R1) | Which agents/sessions are excluded as tainted (they read Sellbird source)? Lead must not be tainted. | P1 start |
| OQ-9 | CTO | Accept the **Δ list** in §11 (esp. `outreach_lead_view`, block on >220 words, campaign `opt_out_text`, merge-tag syntaxes, `approval_decided` event). | FR numbering in §5 |

---

## 11. Reconciliation with sibling Phase-0 docs (facts vs conflicts)

**Adopted from ADR-044 / `outreach/README.md` (already decided there):** module name/tool prefix/runtime; 13-tool list with no send/approve/network/LLM; data files and schemas; `draft_sha256` formula; derived state machine; approval validity (5 conditions); tool writes `pending` only; canonical DNC = `outreach/suppressions.json`, fail-closed; events enum; all data gitignored except `README.md`; no deal linking in MVP-0.

**Deltas requested (`Δ`, for CTO — OQ-9):**

| # | Delta | Why |
|:-:|:--|:--|
| Δ-1 | +1 **read** tool `outreach_lead_view(company_id)` (qualification + deterministic fit + provenance rollup) | Sales memo MVP-0 #3 (fit) without storing a duplicate of lead state |
| Δ-2 | >220 words = **block** (README has warning) | Sales memo #5 lists word cap among blocks; gate's purpose |
| Δ-3 | Merge-tag detection adds `%…%`, `[[…]]` | Sales memo "merge tags ทุกรูปแบบ" |
| Δ-4 | Invisible characters = **warn** (README strips them; blocking would hit legitimate Thai ZWSP) | `THAI-SIGNAL-CATALOG` §4 (Thai text) |
| Δ-5 | Campaign optional `opt_out_text`, `sender_name`, `sender_reply_to` | Gate needs a checkable opt-out; sender honesty (Legal §2.6 #3) |
| Δ-6 | Add `approval_decided` to the events enum (human CLI writes it) | Audit trail of the human decision; README enum stops at `approval_requested` |
| Δ-7 | Opt-in discovery commands (`discover osm`, `fetch`) as a separate CLI, not module tools | Superior scope asks for discovery; ADR-044 D4.2 forbids network in MVP-0 → keep MVP-0 clean, ship opt-in |
| Δ-8 | `brief_ref` used as the claims/offer source (no separate `outreach/offers.json`) | ADR-044 says module is the only writer under `outreach/`; offer/claims are CMO-authored |

**Conflicts resolved in this PRD (state them so nobody re-forks):**
- **DNC file:** Sales memo §2 + Legal §2.3 (via `sales/suppressions.json`) vs ADR-044 D2/README (canonical `outreach/suppressions.json`). **This PRD follows ADR-044** (outreach owns contacts/outbox; module owns the check); `sales-new` migrates to read the canonical file; never two live lists — ⚠️OQ-3.
- **MVP-0 network/LLM:** Sales memo asks for discovery and draft creation; ADR-044 forbids network and LLM in the module. **Resolution:** MVP-0 = import + agent-written copy (module stores only); discovery = opt-in CLI (Δ-7); no LLM call inside the module ever.
- **Deal link:** Sales memo wants `deal_id` on leads + dedupe against `sales/pipeline.json`; ADR-044 forbids reading/writing pipeline. **Follows ADR-044** for MVP-0; lead↔deal linking is a P2 decision.

---

## 12. Facts used, assumptions, D1 note

**Facts (checked 2026-12-20 in this repo):** MIT licence (`pyproject.toml`) · Sellbird AGPL-3.0-only v0.5.0, 56 tools, ~25 MB, 235 `.py`, 2,254 tests, 8,856★/1,870 forks, 136 issues; gate 529 lines (`SELLBIRD-ANALYSIS` §2–3) · `sales/README.md` schema v2; `sales_pre_send_check` rules (verified email, subject ≤80, body ≤1200, links ≤2, opt-out) · `sales/signals.json`: 9 codes, all `confirmed:false` · `sales/suppressions.json` **not present** · `marketing/brand.json` has `voice.avoid` + one link · legacy `sales` MCP retired; `sales-new` external pilot, 15 tools, not in registry · CMO MCP 8 tools, D1–D4 · `sales_reply_triage` intents: `unsubscribe, objection, pricing_question, interested, info_request` (+`other`,`empty`) + `prompt_injection_flag` · registry 12 modules (9 dept + 3 platform/bridge) · evidence in `bus/evidence/`, Central Bus only (STATUS F-5) · `solocorp_app/evidence.build_bundle(task_id, out_dir, tracker=…)` is task-scoped · `ADR-044` (Proposed) + `outreach/README.md` (contract stub, 13 tools) exist untracked · `integrations/sellbird-thai/` is AGPL and separate.

**Assumptions to confirm:** MVP-0 human approval via local CLI on a TTY is the acceptable human gate (App button comes in P3) · OS user is sufficient `approved_by` identity in MVP-0 · fit weights are provisional · report-only retention is acceptable for MVP-0 · `verified` email can be Owner-attested in MVP-0.

**D1 note (5 required items).**
1. **Work:** deterministic local outreach engine — import, signals, campaign/outbox, gate, human approval, audit; no sending.
2. **Why an agent runs it:** the gate, hashing and evidence steps are rule-bound and repeatable; agents read, draft and record; the only decision that leaves the building stays with a human.
3. **Agents + tools:** Sales specialists (drafting, reply taxonomy) + CMO specialists (brief, offer/claims, brand) on the `outreach` module (13 tools + Δ-1), plus existing `sales-new`, `cmo`, `content-creator`, Central Bus; gate is code, not a model.
4. **Permission scope:** reads `sales/signals.json`, `marketing/brand.json` (+`brief_ref`); writes only `outreach/*` (data, gitignored) and, from the human CLI, `bus/evidence/outreach/*`; no network/LLM in MVP-0; no send/approve tool; approve/reject = human CLI.
5. **Finish line:** G-1…G-11 (§7), D2 + D3 evidence, maker ≠ checker.
