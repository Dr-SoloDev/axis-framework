# PRD: AXIS Outreach v0.2 — Zero-Storage Assistive Text Checker (re-plan)

| Field | Value |
|:--|:--|
| **Product** | AXIS Outreach — **stateless, assistive-only** copy checker (no storage, no PII, no send) |
| **Status** | 🟡 **D1 draft v0.2** — Owner directive via CEO (2026-12-21): re-plan so we **do not collect or store personal data**. Docs only; no code/config; not committed |
| **Date** | 2026-12-21 |
| **Supersedes** | `docs/prds/PRD-AXIS-OUTREACH-v0.1.md` **for scope and product shape** (v0.1 stays as history + the text-rule lineage) |
| **Outcome owner** | Product (โปรดัค) · Build: CTO + Sales/CMO specialists · Checker ≠ maker |
| **Architecture (sibling Phase-0, `Proposed`)** | `decisions/ADR-046-axis-outreach-zero-storage.md` · design `docs/plans/AXIS-OUTREACH-ZERO-STORAGE-DESIGN-v0.1.md` |
| **Read with** | ADR-044 (module shape only; data contract retired) · ADR-045 (**withdrawn**) · Legal note `docs/plans/AXIS-OUTREACH-ZERO-STORAGE-LEGAL-NOTE-v0.1.md` · eng note `…-ENG-NOTE-v0.1.md` · Sales/CMO zero-storage reqs · `outreach/README.md` (to be rewritten) · `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` · `docs/plans/THAI-SIGNAL-CATALOG-v0.1.md` · `docs/STATUS.md` |
| **Sellbird** | AGPL-3.0-only benchmark only — clean-room boundary unchanged (no copy, no import) |

> **Marking rule:** `❓ASSUMPTION` = default to confirm; `⚠️OQ-Z-n` = open question (§10); `Δ` = additive request to ADR-046/design (§11). Everything else is a fact from a named file or a requirement we choose.

---

## 1. Owner constraint (the test for every option)

> **"Avoid dealing with data storage — design it so we do not collect/store personal data (contacts, prospects, replies, suppressions, any PII)."** — Owner via CEO, 2026-12-21.

Used as the test: the product must **not hold personal data at rest, must not build a contact / prospect / reply / suppression store, and must not require the user to put personal data into it.**

**State today (facts, 2026-12-21):**
- MVP-0 **merged** (#260, `45aea99`; `db52b81`): `outreach` module, **14 tools** (7 read incl. `outreach_lead_view`, 7 append-only write), `outreach/` data contract (companies, contacts, signals, campaigns, outbox, approvals, suppressions, events) — gitignored except `README.md`; module registered (registry 13 entries) and **disabled by default**.
- Phase 2 is **PR #261, branch `feat/axis-outreach-phase2`, commit `7993128`, DRAFT/parked**: keyed approval anchor, send/receive, inbox replies, triage (ADR-045).
- Working tree: `outreach/` holds **only `README.md`** — no data files in the repo (fact).
- The storage shape *is* the conflict: contacts, emails, replies, suppressions, drafts and approvals are exactly the "any PII" the Owner excludes.

---

## 2. Design options evaluated (honest)

| | Option | What it is | PII at rest | PII in the request | Value kept |
|:--|:--|:--|:--|:--|:--|
| **A** | **Stateless assistive-only module (recommended)** | Pure functions per call: pass **text + options** (subject, body, short lists) → get deterministic verdict/findings. Writes **nothing** — no files, DB, queue, log of input, accounts, cache, timestamps. No recipient. | **None** | **None required** (text may contain a name its author typed; in memory only, not written, not echoed) | Full copy gate, claims check, triage suggestion, advisory only |
| **B** | Bring-your-own storage | Same as A, but the human keeps contacts/DNC in their own Gmail/Sheets/CRM; module may (B1) accept an email/suppression list per call or (B2) read a user-owned file to do a DNC check | None (we don't write) | **Yes** — emails/DNC list cross the module and likely the client transcript | A + a DNC/verified check at the cost of touching PII again |
| **C** | Disable outreach | Remove the module; rely on CMO/Sales advisory tools and a human process | None | None | Gate logic discarded |

**Recommendation: A.** Why:
1. Only A satisfies the Owner's sentence without a caveat: nothing stored, nothing collected, no PII field in the schema.
2. What was unique to v0.1 is the **deterministic text rule set** (Thai banned phrases/claims, merge tags, links ≤1, word/char caps, opt-out wording, honesty suffix, NFKC/ZWSP, brand-avoid input) — v0.1 gate `1.1.0`. That is pure text; A keeps it whole.
3. B reintroduces the exact risk just closed (emails in memory + host transcript logs) to recover one check. Not worth it now; hash-only DNC is a Legal question first (⚠️OQ-Z-3).
4. C gives no privacy gain over A and loses the rule logic.
5. **Δ beyond ADR-046:** none needed — ADR-046 D1/D2 already chose A (4 compute tools). The only accepted "context" is **per-call, non-persisted** input (`brand_avoid`, `offer_facts`) — that is part of A, not B.

**Tradeoffs accepted with A (say them out loud):**
- No DNC/opt-out enforcement, no recipient-exists or verified-email check, no send caps, no approval trail, no send, no inbox. These are now **the human's responsibility**; the output reports them **not checked**.
- **A `pass` is not authorization to send** — it means the text passed copy rules.
- Their client/session may keep what they paste; the CLI path (stdin) exists for drafts where the user wants no transcript (⚠️OQ-Z-2; Legal note §1.3).
- Per-call parameters replace stored campaigns (`opt_out_text`, `brand_avoid`, `offer_facts`, `allow_merge_tags`).

---

## 3. What survives, what is lost

| Survives (A) | Lost (deliberately) |
|:--|:--|
| Deterministic **copy check** on subject/body: subject ≤80 chars single line; body ≤1,200 chars / ≤220 words (block); merge tags `{{…}}`, `{…}`, `%…%`, `[[…]]` → block unless `allow_merge_tags`; banned phrases (module list + caller `brand_avoid`, incl. Thai); links ≤1 http(s) (`mailto:` opt-out excluded); opt-out wording; **honesty suffix**; invisible chars + exclamation + claims-present → warn only | Contact DB, company store, signal observations, campaigns store, outbox, approval requests and **approval-queue memory**, keyed approval anchor, sends log, inbox/replies, triage store, suppressions store, proposals |
| **Claims check** — numeric/superlative tokens not found in caller-supplied `offer_facts` | Send/receive, mailbox adapters, caps, quiet hours, kill switch |
| **Reply triage suggestion** — ephemeral enum category + `prompt_injection_flag`, advisory, not stored | Deal linking, forecast, lead fit (Sales owns pipeline; unchanged) |
| **Campaign planning in chat only** — existing `cmo_campaign_plan` / `cmo_content_brief` / agent; nothing stored | Audit trail / evidence bundles of approvals (the human's own records are the record) |
| Thai-safe matching (NFKC/ZWSP), Thai banned/claim lists; the **Thai signal catalog stays a doc** for session research (business-level facts only, never stored by the module) | Signal observations with `source_url`; stored `email_status`; DNC enforcement |
| Clean, small MIT module; clean-room boundary intact | 14 storage tools and the whole Phase-2 surface |

No-PII company research stays **in the user's own session** (public business facts only; no person-level data transcribed; the module stores nothing and has no research tool).

---

## 4. Zero-Storage MVP — scope

**Inputs per call (text/options; caps from design §1.3, bounded memory/CPU):**

| Tool | Input (required → optional) | Cap |
|:--|:--|:--|
| `outreach_module_info()` | — | — |
| `outreach_check_message(subject, body, opt_out_text="", brand_avoid=[], allow_merge_tags=false)` | subject, body → 3 options | subject ≤400 chars raw, body ≤8,000, `opt_out_text` ≤200, `brand_avoid` ≤50 × ≤200 |
| `outreach_check_claims(text, offer_facts=[])` | text → offer_facts | text ≤8,000, facts ≤50 × ≤200 |
| `outreach_reply_triage_suggest(text)` | text | text ≤4,000 |
| (all) | JSON object only — documented fields; **any unknown field → `invalid_data`**; request ≤16 KiB | |

**Recipient decision — no recipient is accepted.** The schema has **no** `email` / `to` / `recipient` / `phone` / `name` / `contact` / `company_id` / `deal_id` field; the check is **text-only** (recipient, DNC and send are the human's/system's outside AXIS). Δ: name these keys explicitly with `pii_not_accepted` rather than generic `invalid_data` (§11 Δ-Z-3).

**Outputs:** `{verdict: pass|blocked, checks[], reasons[], warnings[], check_version, storage:false, advisory:true, sends:false, network:false}` (plus `suggested_category`, `prompt_injection_flag`, `matched_rules`, `needs_human_review` for triage; `verdict: ok|unmatched`, `unmatched[]`, `facts_checked` for claims). No echo of the input; no timestamps; no ids; no environment values → **byte-identical output for identical input** (design §1.1). Δ: add `checks_not_performed[]` naming `recipient_exists`, `recipient_verified`, `do_not_contact`, `deliverability`, `send_caps` so no caller can mistake `pass` for "allowed to send" (§11 Δ-Z-1).

**Forbidden (must be provable, §7):** no data directory, no files/temp files/DB/cache, no log/print of input, no telemetry, no network, no accounts, no secrets, no model call, no background job/cron, no `outreach/` runtime store, no `SOLOCORP_OUTREACH_DIR` read. Static **rules** (banned/opt-out/claims/triage lists, honesty suffix text, versions) are tracked package data / embedded constants — non-PII. Module reads **no file** at all (no `marketing/brand.json`; `brand_avoid` is caller input — ADR-046 D3).

**CLI:** `solocorp outreach check` reads the draft from **stdin only** (never argv, no `--file`, no output file → no shell-history trace of the body; Legal note hard rule 7); prints the same JSON; no state.

**Human-only boundary:** the human copies text out of the tool into their own mail client; AXIS never approves, sends, or receives.

---

## 5. User journeys (no persistence at any step)

**J-Z-1 Check a draft.** User or agent has a draft → `outreach_check_message(subject, body, opt_out_text="…", brand_avoid=[…])` → `verdict: blocked`, `reasons: [banned_phrase(3), honesty_suffix_missing]`, `checks_not_performed: [recipient_exists, recipient_verified, do_not_contact, deliverability, send_caps]`, `storage:false` → user edits in their own editor → call again → `verdict: pass` (text rules only) → user copies to their mail client. **Nothing saved; the next call shares nothing with this one.**
**J-Z-2 Claims.** `outreach_check_claims(body, offer_facts=[…])` → `unmatched: [{token:"100%", index:12, kind:"numeric"}]` → user removes or sources the claim, or adds it to their facts.
**J-Z-3 Reply triage.** User pastes a reply into `outreach_reply_triage_suggest(text)` → `suggested_category: "unsubscribe"`, `prompt_injection_flag: false`, `advisory: true` → user decides; the module stores nothing and never replies.
**J-Z-4 Approve & send.** The human verifies recipient/consent in their own systems, checks their own DNC/opt-out list, sends from their own mailbox. The module is not in the send path; the human's systems are the record.
**J-Z-5 Plan a campaign.** In chat: `cmo_campaign_plan` / `cmo_content_brief` → lint drafts with `outreach_check_message` → done. Prospect lists live in the user's own CRM/Sheets.

---

## 6. Requirements — FR-Z (each testable)

| ID | Requirement | Proof |
|:--|:--|:--|
| FR-Z-01 | Module is stateless and stores nothing: no data dir, no files, no DB, no cache across calls; `SOLOCORP_OUTREACH_DIR` unused; v0.1 storage removed (§8). | two calls share nothing; grep; fs snapshot unchanged |
| FR-Z-02 | **No writes:** no file/temp/DB created by any tool; `open(...,"w")`, `sqlite3`, `tempfile` blocked harness → all 4 tools still answer. | write-guard run (design Z-2) |
| FR-Z-03 | **No log/print of input:** module has no `logging`/`print` in the tool path; stdout/stderr/log capture contains no substring of subject/body/reply text; errors are generic codes only. | capture + fuzz (design Z-4) |
| FR-Z-04 | **No network, no subprocess, no LLM, no accounts, no secrets:** import graph has no `socket`/`http`/`urllib`/`smtplib`/`subprocess`; no auth; no env credentials. | AST/import scan; socket-blocked suite |
| FR-Z-05 | **No PII fields:** schema accepts only documented fields; keys `email`/`to`/`recipient`/`phone`/`name`/`contact`/`company_id`/`deal_id` → `invalid_data` (Δ: `pii_not_accepted`; names the key, never the value). | per-key tests |
| FR-Z-06 | **No echo:** output contains no subject/body/reply text; only rule ids, indices, counts, reason codes, and tokens the caller itself supplied (`offer_facts` match in claims tool). | assertion on every response |
| FR-Z-07 | Input caps enforced before rule work (per §4) → `input_too_large` / `invalid_data`, **no truncation, no partial pass**; missing required field never defaults to empty-pass. | boundary tests (design Z-8, Z-9) |
| FR-Z-08 | Fail-closed: a check that raises → `verdict: blocked` + `check_error` (claims tool `ok:false`); never pass on error. | fault injection |
| FR-Z-09 | `outreach_check_message` rules: subject non-empty/single line/≤80 chars; body non-empty/≤1,200 chars/≤220 words (block); merge tags 4 syntaxes → block unless `allow_merge_tags: true`; banned phrases = module list + caller `brand_avoid` (Thai + English) → block; links ≤1 http(s), any other scheme → block (`mailto:` opt-out excluded); opt-out wording (`opt_out_text` or default list); **honesty suffix**; invisible chars / exclamation / claims-present → warn only. | positive + negative per rule |
| FR-Z-10 | Normalization for matching: NFC for hash, NFKC + invisible/zero-width stripped for checks only; Thai corpus (ZWSP, พ.ศ. date text, Thai banned phrase) behaves as specified; original text never altered or returned. | Thai fixtures |
| FR-Z-11 | `outreach_check_claims`: numeric/superlative tokens not present in `offer_facts` → `unmatched[]` with token/index/kind; never fabricates facts; `offer_facts: []` yields all tokens unmatched. | fixtures |
| FR-Z-12 | `outreach_reply_triage_suggest`: returns a single enum category from the embedded versioned list v1.0 (`unsubscribe, objection, pricing_question, interested, info_request, other, empty` + extensions if sales agrees), `prompt_injection_flag` + `matched_rules`, `needs_human_review` (true when unmatched/empty); **advisory only, no reply, nothing stored**; enum drift test against v1.0. | fixtures; drift test |
| FR-Z-13 | Rules versioned: `check_version` in every output (design `z1.0.0`); changing a rule without bumping fails a guard test; `module_info` lists the same version and limits. | bump-guard test |
| FR-Z-14 | `outreach_module_info` advertises `storage:false, writes:false, network:false, llm:false, telemetry:false, sends:false`, tool list, limits, `check_version`; tool list = exactly these 4 compute tools (no read/write/approve/suppress/send/import/list/campaign/draft). | tool-list test |
| FR-Z-15 | Deterministic: no timestamp, no random, no request id → same input twice = byte-identical JSON incl. check order; output independent of cwd/env. | hash compare (design purity) |
| FR-Z-16 | Advisory labels present: `advisory:true`, `storage:false`, `sends:false`; `checks_not_performed` (Δ-Z-1); no field or tool named approve/approved/send/sent/queue. | schema test |
| FR-Z-17 | Clean-room & MIT unchanged: no `sellbird` import/copy; stdlib only; no new dependency; clean-room sign-off per contributor; tainted list respected (Legal memo §1.1, taint list). | grep + scan + PR trailers |
| FR-Z-18 | No background work: nothing runs unless invoked (no cron/loop_runner/automation hook). | import scan |

### Non-functional (NFR-Z)

| ID | Requirement |
|:--|:--|
| NFR-Z-01 | Memory-only processing; peak memory bounded by caps; no claim of forensic zero-residue (swap/crash dumps are OS-level). |
| NFR-Z-02 | Safe I/O: CLI reads stdin only; no output file; generic error strings; verbose/debug logging of content disabled (Legal hard rules 7–8). |
| NFR-Z-03 | Stateless & concurrency-safe: no shared mutable state; parallel calls independent. |
| NFR-Z-04 | Python 3.12, stdlib only, Linux host only (state it, don't claim others). |
| NFR-Z-05 | Honest labels in responses and docs: "advisory, not legal advice"; "no data stored by this tool"; "you send from your own mailbox"; residual host/clipboard/shell-history/OS caveats stated. |
| NFR-Z-06 | Thai text never mangled; messages Thai + English. |
| NFR-Z-07 | Performance: no target invented — D3 records median/p95 for a 1,200-char body check. |
| NFR-Z-08 | Rules are non-PII tracked data in-package; no rule list is fetched at runtime. |

---

## 7. Acceptance gates & metrics (Zero-Storage MVP)

| # | Gate | Measured by |
|:-:|:--|:--|
| GZ-1 | All 4 tools answer over MCP and CLI (`check` from stdin) | transcripts + exit codes (D2) |
| GZ-2 | **0 files written** across the suite: fs snapshot before/after identical; write-guard harness | harness output |
| GZ-3 | **0 lines** of stdout/stderr/log contain any input substring; no input in errors | capture + fuzz |
| GZ-4 | **0 network/subprocess/model** calls (socket-blocked suite passes; import scan clean) | test run |
| GZ-5 | Deterministic: two runs byte-identical, incl. across cwd/env | hash compare |
| GZ-6 | PII-named keys rejected (`invalid_data`, Δ `pii_not_accepted`) for all 8 keys | per-key tests |
| GZ-7 | Rule matrix green: each text rule ≥1 pass + ≥1 block; Thai corpus; honesty suffix; 4 merge-tag syntaxes + `allow_merge_tags`; links; char/word caps; opt-out; claims; triage; warning rule never flips verdict | pytest list (design Z-1…Z-9) |
| GZ-8 | Every response: `check_version`, `storage:false`, `advisory:true`, `sends:false`, no echo, `checks_not_performed` (Δ) | schema test |
| GZ-9 | Pilot: **≥10 real drafts** (Owner's own copy) checked; verdicts and top reason codes recorded in the session log only (no text, no PII); time-to-verdict measured — no target invented | session log |
| GZ-10 | D2 (real runs) + D3 (≥20-task table, maker ≠ checker); clean-room sign-off; no Sellbird import | evidence + registry |
| GZ-11 | After the suite `git status` shows no new data files; `outreach/` contains only `README.md` | git state |

**Not claimed:** pass rate, deliverability, "compliance", or that anything was sent. `pass` = text matches our rules.

---

## 8. Migration — MVP-0 (#260) and PR #261

| Artifact | Recommendation | Why |
|:--|:--|:--|
| **PR #261 / `feat/axis-outreach-phase2`** (`7993128`: send/receive/inbox/triage/anchor/mailbox, ~32 files, ~9,590 lines) | **Close as superseded; never merge.** No cherry-pick. Keep branch/commit for reference or delete after ADR-046 passes | Every Phase-2 path persists contacts, replies, sends, suppressions, credentials → against the constraint |
| **MVP-0 write tools (7)** — import companies/contacts, record signal, create campaign, draft message, request approval, add suppression | **Remove** | They create the collection the Owner excluded |
| **MVP-0 read tools (7)** — list companies/contacts/signals, campaign status, lead view, pre-send gate (by draft id) | **Remove / replace** — `pre_send_gate` becomes `outreach_check_message` (text in, verdict out) | Their inputs are stored rows that will no longer exist |
| **`store.py`, `cli.py` (approval), `evidence.py`, `anchor.py`**; and on #261 `send.py`, `fetch.py`, `triage.py`, `mailbox*.py`, `gates.py`, `config.py` | **Remove** | Storage, approval-queue memory, evidence of PII, credentials |
| **`gate.py` pure rules + rule lists** (banned, opt-out, honesty, merge tags, links, caps, Thai/NFKC) | **Keep — the lineage.** Refactor to input→findings; `gate_version` becomes `check_version` | The durable value, no PII |
| **`axis_mcp/outreach/tools.py` / `server.py`** | **Rewrite** to the 4 compute tools (ADR-046 D2) | Surface is small and provable |
| **`outreach/README.md`** (445 lines, storage contract + Phase 2) | **Rewrite in place** as the zero-storage contract (no files, no data dir; inputs/outputs; honest limits; residual risks). Keep the path (docs already link it) — ⚠️OQ-Z-6 | Contract must match module |
| **`config/module-registry.json` `outreach` entry**, `config/departments.json` `shared_services`, `opencode.jsonc` block (disabled), `axis_mcp/paths.py` `WORKSPACE_READMES["outreach"]` | Keep module id (disabled by default), update description; **remove** `WORKSPACE_READMES` seeding so no outreach dir is created; remove `.gitignore` `outreach/*` exception lines (no data dir) — ⚠️OQ-Z-7 | No directory should be created for data |
| **Tests** (`test_outreach_store/approval/gate/module`, `outreach_support.py`; Phase-2 8 files) | Delete storage/approval/Phase-2 tests; rewrite `test_outreach_gate/module` around pure calls; add `test_outreach_zero_storage.py` (design Z-tests) | Proof lives in tests |
| **Data on disk** if anyone ran MVP-0 (companies/contacts/signals/campaigns/outbox/approvals/suppressions/events) | **Human deletes**; runbook lists exact files; repo tree has none today; module never reads/deletes it | No cleanup path that would read PII |
| **ADR-044** (D2/D3/D4/D7), **ADR-045** (all) | Status amendments: ADR-044 data contract retired, module shape kept; **ADR-045 withdrawn** — for CEO/architect to apply; this PRD does not edit ADRs | Single source of truth (ADR-040) |
| **PRD v0.1**, Phase-2 design, Phase-2 legal gates, clean-room memos | v0.1 marked superseded for scope; Phase-2 docs historical; Legal §1.1 clean-room + taint list stay in force; privacy wording rewritten (⚠️OQ-Z-4) | Traceability |
| **`sales/reply_intents.json`** (ADR-045 proposal) | **Drop**; enum embedded in module (v1.0 + drift test) | No stored reply data; sales can still own its own file later |
| **`sales/suppressions.json`** (legacy) | Untouched — Sales' file, not in repo | Out of scope; DNC is the human's responsibility |

**Sequencing:** (1) Owner/CEO sign this PRD + ADR-046; (2) close PR #261; (3) CTO single removal/rewrite PR on `main` (strip storage → 4 compute tools → tests → D2/D3 → docs/count sync); (4) docs sync (README contract, ADR statuses, STATUS). Effort: **~2–3 focused days** after sign-off (ADR-046 D5), docs day 0.

---

## 9. Risks & mitigations

| # | Risk | Mitigation |
|:-:|:--|:--|
| RZ-1 | `pass` read as "ready to send" / compliance proof | Every response: `advisory:true`, `storage:false`, `sends:false`, `checks_not_performed` (Δ); docs repeat "pass ≠ authorization" |
| RZ-2 | Pasted text still lands in the host session transcript, clipboard, shell history, OS swap/crash dumps | Module stores nothing and never logs input; CLI reads stdin only (no argv); docs state the residual risks — never claim "nothing anywhere is stored" (Legal note §1.3) |
| RZ-3 | No DNC/opt-out enforcement in code — a human could contact someone who opted out | Output always reports `do_not_contact: not_checked`; docs: check your own list; the human sender owns it |
| RZ-4 | Scope creep back to storage ("just a small contact list…") | PRD + tests: no write path, no PII fields, no data dir; any storage change needs a new ADR + Owner decision |
| RZ-5 | Rule-based false positives (Thai matching) | Rules are versioned data + tests; warnings separate from blocks; pilot (GZ-9) feeds review |
| RZ-6 | Legal: sender obligations (PDPA, anti-spam, opt-out, truth of claims) sit with the human sender; false sense of legal clearance | Advisory labels; no send/verify/store; no "cleared legally" wording; ⚠️OQ-Z-3 |
| RZ-7 | Lost Sales/CMO value (lead lists, fit, forecast, campaign memory) | Sales MCP + CMO briefs unchanged; data stays in the user's own tools; Option B only if Owner + Legal decide |
| RZ-8 | Dormant storage code left in tree (`#260` merged, `#261` parked) | Remove (not flag off) in the same PR; close #261; ADR status amendments |
| RZ-9 | External LLM drafting sends text to a provider | Out of module; disclosed in docs/privacy wording (Legal note §1.3) |

---

## 10. Open questions (Owner / Legal / CTO)

| # | To | Question | Blocks |
|:-:|:--|:--|:--|
| OQ-Z-1 | Owner | Confirm **Option A** (stateless, text-only, no storage) and the 4-tool surface per ADR-046 — and that no file (not even `marketing/brand.json`) is read: `brand_avoid` comes from the caller. | start |
| OQ-Z-2 | Owner | The caller's own session may keep pasted text (OpenCode session log). Acceptable if documented, or **CLI-only (stdin)** for real drafts? | tool surface |
| OQ-Z-3 | Legal | (a) In-memory processing with nothing stored — what duties (if any) attach to the tool provider? (b) Is an email hash for a possible DNC-by-hash check personal data? (c) Required disclaimer wording on outputs. *(Not legal advice.)* | Option B, wording |
| OQ-Z-4 | Legal | Rewrite the privacy sentence (Legal memo §2.7) for the new shape — must not imply "nothing leaves your machine" when a host transcript or external LLM is involved. | docs sync |
| OQ-Z-5 | Owner | Disposition of PR #261: close (recommended) and keep/delete branch. Confirm it is never merged. | migration |
| OQ-Z-6 | Owner/CTO | Keep the docs in repo history (ADR-044/045, Phase-2 legal gates) marked "superseded/parked", or remove the storage design from the tree? Also: `outreach/README.md` stays at its path as the zero-storage contract, or moves to `docs/`? | migration PR |
| OQ-Z-7 | CTO | Keep `outreach` registered (disabled) in registry/opencode + `shared_services` layer, or de-register? Remove `WORKSPACE_READMES["outreach"]` seeding and `.gitignore` exception in the same PR? | migration PR |
| OQ-Z-8 | CTO/Sales | Reply enum: embedded constant v1.0 (recommended) vs tracked `sales/reply_intents.json`; and do we add `not_now`/`wrong_person`/`out_of_office` to v1.0? | FR-Z-12 |
| OQ-Z-9 | Owner | Is losing the "audit trail / approval record" acceptable (caller owns their mail/CRM records)? | close-out |

---

## 11. Deltas vs ADR-046 / design (small, additive)

| # | Delta | Why |
|:-:|:--|:--|
| Δ-Z-1 | `checks_not_performed[]` in every check response (`recipient_exists`, `recipient_verified`, `do_not_contact`, `deliverability`, `send_caps`) | Makes "pass ≠ authorization" visible in the payload, not only in docs |
| Δ-Z-2 | `text_sha256` (hash of the checked text) in `check_message` response | Lets a human keep their own receipt without trusting our memory; no storage on our side — ❓confirm with Legal that a hash is benign |
| Δ-Z-3 | Explicit `pii_not_accepted` reason code for PII-named unknown keys (instead of generic `invalid_data`) | Clearer caller feedback; still no value echoed |
| Δ-Z-4 | Suggest `brand_avoid`/rule lists stay in-package defaults; caller overrides per call (no config read) | Keeps module input-only (aligns with ADR-046 D3; Sales memo's `config_unavailable` fail-closed then applies to missing required inputs only) |

---

## 12. Facts used, assumptions, D1 note

**Facts (2026-12-21):** MVP-0 merged (#260, `45aea99`); 14 tools (7 read/7 write) in `axis_mcp/outreach/tools.py`; `outreach` registered (13 modules), disabled by default; `outreach/` tree holds only `README.md`; gate `1.1.0` rules (honesty suffix, ≤220-word block, 4 merge-tag syntaxes, NFKC, fail-closed); PR #261 branch `feat/axis-outreach-phase2` at `7993128` (parked/draft); ADR-046 `Proposed` (stateless 4-tool design; `check_version` `z1.0.0`; limits: subject 400 / body 8,000 / claims 8,000 / reply 4,000 / list 50×200 / opt_out 200 / request 16 KiB); design doc lists Z-1…Z-9 tests; Legal note hard rules 1–10 + residual risks; `marketing/brand.json` has `voice.avoid`; Thai catalog 9 codes all `confirmed:false`; `sales/suppressions.json` and `sales/reply_intents.json` do not exist.

**Assumptions to confirm:** `outreach_reply_triage_suggest` ships in MVP-Z (ADR-046) · caps as in design §1.3 · CLI reads stdin only · CLI is optional (MCP + CLI both) · module id/registry retained (disabled).

**D1 note (5 items).**
1. **Work:** strip outreach to a stateless text checker; no collection, no storage, no send.
2. **Why an agent runs it:** deterministic copy rules stated once; the human decides and sends; the machine keeps nothing.
3. **Agents + tools:** Sales/CMO specialists on `outreach_module_info` / `outreach_check_message` / `outreach_check_claims` / `outreach_reply_triage_suggest` (+ CLI `check`); `cmo_campaign_plan`, `cmo_content_brief`, `sales_*` unaffected.
4. **Permission scope:** inputs are text/options only; **no writes anywhere**, no reads of files, no network, no PII fields, no accounts.
5. **Finish line:** GZ-1…GZ-11 (§7), D2 + D3 evidence, maker ≠ checker.
