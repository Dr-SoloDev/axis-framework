# PRD: AXIS Outreach v0.3 — Consent-First Zero-Storage

| Field | Value |
|:--|:--|
| **Product** | AXIS Outreach — **consent-first / opt-in only**, stateless copy checker (no storage, no PII, no send, **no cold email**) |
| **Status** | 🟡 **D1 draft v0.3** — Owner direction via CEO (2026-12-21): consent-first / opt-in only; never cold email. Docs only; no code/config; not committed |
| **Date** | 2026-12-21 |
| **Amends** | `docs/prds/PRD-AXIS-OUTREACH-v0.2.md` — adds the consent-first product policy and the scope/roles/gates delta; **all other v0.2 sections (zero-storage architecture, tools, NFR, migration) stay in force** unless changed here. v0.1 stays as history only |
| **Supersedes (policy)** | any cold-outreach / discovery / prospect-list / lead-DB framing in v0.1, v0.2, ADR-044, `AXIS-OUTREACH-REQS-SALES-v0.1.md`, `AXIS-OUTREACH-REQS-CMO-v0.1.md`, `THAI-SIGNAL-CATALOG` usage as a lead source |
| **Architecture** | `decisions/ADR-046-axis-outreach-zero-storage.md` + `decisions/ADR-047-axis-outreach-consent-first.md` (both Proposed) · design `docs/plans/AXIS-OUTREACH-ZERO-STORAGE-DESIGN-v0.1.md` |
| **Read with** | Legal notes `…-ZERO-STORAGE-LEGAL-NOTE-v0.1.md` + `AXIS-OUTREACH-CONSENT-FIRST-LEGAL-NOTE-v0.1.md` · CMO memo `AXIS-OUTREACH-REQS-CMO-CONSENT-FIRST-v0.1.md` · Sales memo `AXIS-OUTREACH-REQS-SALES-v0.1-zerostorage.md` · eng note `…-ENG-NOTE-v0.1.md` · `outreach/README.md` (to be rewritten) |
| **Outcome owner** | Product (โปรดัค) · Build: CTO + Sales/CMO specialists · Checker ≠ maker |
| **Sellbird** | AGPL benchmark only — clean-room boundary unchanged (no copy, no import). Sellbird's cold-outreach/discovery capabilities are **out of scope** by policy (§1) |

> **Marking rule:** `⚠️OQ-C-n` = open question (§9); `Δ` = change requested against ADR-046/design (§10). Everything else is a fact from a named file or a requirement we choose.

---

## 1. Product policy — consent-first only

> **Owner direction (2026-12-21, via CEO): AXIS Outreach must be consent-first / opt-in only — we email only people who explicitly allowed receiving news from us (subscription/opt-in). Cold email without permission is spam; out of scope.**

**The policy, in testable words**
1. **We contact only recipients who opted in to hear from us.** Consent evidence (opt-in record, double opt-in, timestamp, source) lives in the **Owner's own email tool / ESP** — not here (§2).
2. **Never cold email.** No email to a recipient without that recipient's own opt-in — regardless of how good the offer, how public their address, or how "relevant" the signal.
3. **No prospect machinery.** No discovery, no prospect/lead lists, no purchased / rented / scraped contacts, no enrichment, no unsolicited sequences or follow-ups to non-subscribers, no LinkedIn automation, no DM outreach.
4. **Primary uses** — (a) **own-audience email** (newsletter / product updates / welcome / confirmation to subscribers), (b) **reply-triage suggestion** on inbound replies the human pastes in.
5. **A `pass` verdict is not authorization to send** — it means the copy passed text rules. `verdict: pass` = "no copy defect found", never "allowed" / "cleared".

**Explicit non-goals:** cold outbound; prospecting; lead generation; contact databases; sales sequences to strangers; "signals → email this business" (the Thai signal catalog `THAI-SIGNAL-CATALOG-v0.1` stays **market knowledge for messaging/segmentation**, is not a lead source, and no outreach tool consumes it); CRM; send/inbox.

**What replaces "cold" work:** if the business needs new reach, that is **inbound / content / opt-in lead capture** work (CMO, Content, marketing site) — a person opts in **first**, then they are in the ESP list. Outreach never creates the first contact.

---

## 2. Roles — who owns what (and what the module cannot verify)

| Thing | Owner | Where it lives | AXIS outreach module |
|:--|:--|:--|:--|
| Audience list (subscribers) | Owner | Owner's **ESP / mail tool** (e.g. newsletter platform) | ❌ never sees, never stores, no list tool/field |
| Consent record (who opted in, when, source, IP/log per ESP) | Owner / ESP | ESP | ❌ cannot read or verify → output always `consent_record_not_checked: true`, `consent_verification: "outside_module"` |
| Double opt-in | Owner / ESP | ESP setting | ❌ cannot verify; the checklist item is `owner:"human", status:"not_checked"` |
| Unsubscribe link + suppression | Owner / ESP | ESP footer + ESP suppression list | ❌ cannot verify or store; copy check can only see **wording** in the text passed |
| Privacy notice / purpose statement | Owner / ESP | ESP signup form + footer link | ❌ copy check can only see whether a reference is present in text |
| Sender identity (name, reply-to) | Owner / ESP | ESP sender settings | ❌ copy check can see a visible identity only if it is in the text |
| Copy rules check (banned/claims/merge/links/caps/honesty suffix/opt-out wording) | **AXIS module** | in memory, per call | ✅ deterministic findings, nothing stored |
| Reply classification suggestion | **AXIS module** | in memory, per call | ✅ advisory enum + injection flag, nothing stored |

**Plain statement to keep in docs/output (Legal note §5 wording, adapted):** the checker keeps nothing; your ESP holds your list and consent records; your ESP sends the email and carries the unsubscribe link; you (Owner) are the sender and the controller of anything you send.

---

## 3. Module surface under consent-first (zero-storage)

The 4 compute tools from ADR-046 stay (see v0.2 §4 for inputs/caps/outputs); ADR-047 fixes the consent-first fields and adds a 5th:

| Tool | Consent-first role |
|:--|:--|
| `outreach_module_info()` | adds `policy: "consent-first"`, `consent_verification: false`, `audience_storage: false`, `cold_outreach: false`, `copy_scope: "opt_in_email_newsletter"`, `tools` = 5 (keeps `storage/writes/network/llm/telemetry/sends: false`) |
| `outreach_check_message(subject, body, opt_out_text="", brand_avoid=[], allow_merge_tags=false)` | copy check for **opted-in email / newsletter** copy (not a cold "pre-send gate"); `opt_out_text` = the exact unsubscribe sentence as it will appear (e.g. the ESP footer line) |
| `outreach_check_claims(text, offer_facts=[])` | claims/numbers check against caller-supplied facts |
| `outreach_reply_triage_suggest(text)` | inbound reply suggestion; enum v1.0 = `unsubscribe, interested, objection, pricing_question, info_request, not_now, wrong_person, out_of_office, other, empty` (CMO consent-first memo; embedded + drift test) |
| `outreach_consent_checklist()` | **static, no input, no state** — the pre-send consent checklist (§below) |

**Recommendation: YES — add the 5th compute tool `outreach_consent_checklist()` (Δ-C-2, ADR-047 D3 already recommends 4→5).** Design so it cannot be misread as consent verification:

- **Inputs: none.** No list, no email, no text, no `consent=true`/`confirmed` booleans (FR-C-09).
- **Output:** versioned static checklist, each item `{id, requirement, owner: "human", status: "not_checked"}` + `advisory:true, storage:false, sends:false, network:false, check_version` — **no `pass`, no `approved`, no `cleared`, no `present:true` field.**
- **Items (v1.0 — Owner direction + ADR-047 D3 + CMO consent-first memo):** audience is an opt-in list in the Owner's ESP · consent record exists at Owner/ESP · no purchased/scraped list · double opt-in (where used) · unsubscribe mechanism + opt-out wording present · sender identity clear · privacy notice reference · claims checked against `offer_facts` · honesty suffix · **no recipient outside the opted-in audience** · no auto-reply.
- **Rationale:** consent-first needs a callable anchor at the moment of drafting; a static checklist is honest without pretending to verify anything (it reads no text and sees no list). Everything that is an act or a record is `owner: "human"`.
- **Not in this tool (deferred):** CMO memo §2 proposed *text-presence* checking (does the copy contain sender identity / unsubscribe wording / "what you signed up for" / purchase-incentive language?). That needs input text and would change the tool's contract → recorded as ⚠️OQ-C-10; text-side signals today can only come from `outreach_check_message` (opt-out wording, honesty suffix, banned phrases).
- **Fallback:** if Owner prefers exactly 4 tools, the checklist ships as docs only (no tool) — no loss of storage guarantees.

**Not added:** `channel` param / X-LINE caps (CMO memo; ⚠️OQ-C-6), `format: "newsletter"` long-copy cap (⚠️OQ-C-5), any `dnc`/`consent_record` lookup (impossible by design → always `not_checked`).

**Honest limits in every check response (ADR-047 D2, consent-first legal note §2):** `consent_record_not_checked: true`, `dnc_not_checked: true`, plus `checks_not_performed[]` covering at least `consent_on_file`, `consent_scope`, `unsubscribe_status`, `do_not_contact`, `recipient_exists`, `recipient_verified`, `deliverability`, `send_caps` (v0.2 Δ-Z-1 extended).

---

## 4. Journeys (consent-first, nothing stored)

**J-C-1 Subscriber opts in (outside AXIS).** Person visits the signup form → ESP records opt-in (double opt-in confirmation) → person is on the audience list in the **ESP**. AXIS module is not involved and holds nothing.
**J-C-2 Write & check the newsletter.** Owner/CMO/agent writes copy in their own chat/doc → `outreach_check_message(subject, body, opt_out_text="<ESP footer unsubscribe line>")` → findings (`banned_phrase`, `claims_present`, `merge_tag_unresolved`, `opt_out_missing`, `honesty_suffix_missing`, links/caps) → agent rewrites in its own session → `outreach_check_claims(body, offer_facts=[…])` → `unmatched[]` → fix.
**J-C-3 Consent checklist before send.** Agent/user calls `outreach_consent_checklist()` (no input) → static, versioned checklist `{id, requirement, owner:"human", status:"not_checked"}` → the human confirms each item in their own ESP (opt-in list, consent record, double opt-in where used, unsubscribe footer, privacy notice) → `advisory:true, storage:false, sends:false`; never a pass verdict.
**J-C-4 Human sends via the ESP.** Owner confirms in the ESP (list is opted-in, unsubscribe footer on, sender identity set, privacy notice linked) and clicks send. The ESP attaches the unsubscribe link and records the send; **AXIS is not in the send path** and keeps no record.
**J-C-5 Replies.** Replies arrive in the ESP/human mailbox → human pastes the **text only** into `outreach_reply_triage_suggest(text)` → `suggested_category` (e.g. `unsubscribe`), `prompt_injection_flag`, `needs_human_review` → if `unsubscribe`: human clicks unsubscribe in the ESP / adds to ESP suppression **now** (module only suggests: "remove in your ESP now"). Module stores nothing, never replies.
**J-C-6 No cold path exists.** There is no tool, input, or documented workflow to get a name/address into AXIS and email them. A non-opted-in recipient is **out of scope**, not "handled with a warning".

---

## 5. Requirements — FR-C (delta) — plus carried v0.2 FR-Z

| ID | Requirement (consent-first delta) | Proof |
|:--|:--|:--|
| FR-C-01 | **Policy encoded in the module:** `outreach_module_info()` returns `policy:"consent_first"`, `cold_outreach:false`, `prospecting:false`, `consent_records:"outside_module"`; module description/README state "consent-first / opt-in only — no cold email". | `module_info` test + docs grep |
| FR-C-02 | **No contact/prospect surface exists:** no tool, parameter, or file field for recipients, emails, lists, import, list-*, discover, prospect, scrape; unknown fields still `invalid_data`; `pii_not_accepted` for `email`/`to`/`recipient`/`phone`/`name` (v0.2 Δ-Z-3). | tool-list + schema tests |
| FR-C-03 | **Consent labels in every response:** `consent_record_not_checked:true`, `dnc_not_checked:true`, `advisory:true`, `storage:false`, `sends:false`; `checks_not_performed[]` includes `consent_on_file`, `consent_scope`, `unsubscribe_status`, `do_not_contact`, `recipient_exists`, `recipient_verified`, `deliverability`, `send_caps`; no field named `approved`, `cleared`, `allowed`, `sent`, `consent_verified:true`. | schema test over all tools |
| FR-C-04 | **`outreach_consent_checklist()`** as §3: **no inputs**; static versioned list of `{id, requirement, owner:"human", status:"not_checked"}`; `advisory:true, storage:false, sends:false, network:false, check_version`; **no pass/approved/cleared/present:true field**; deterministic. | golden fixture; no-`pass` assertion; input-kwarg rejected |
| FR-C-05 | Checklist v1.0 items present: opt-in audience in ESP · consent record at Owner/ESP · no purchased/scraped list · double opt-in (where used) · unsubscribe mechanism + opt-out wording · sender identity · privacy notice reference · claims vs `offer_facts` · honesty suffix · no recipient outside opted-in audience · no auto-reply. | item-id assertion test |
| FR-C-06 | **Reply triage enum v1.0 = 10 values** (§3) embedded with drift test; `unsubscribe` suggestion text says "remove in your ESP/suppression list now — this tool stores nothing"; `needs_human_review` true for unmatched/empty; never auto-replies or acts. | fixtures + suggestion text test |
| FR-C-07 | **Docs test (no cold framing):** module README/help contain the consent-first statement and do not present discovery/prospecting/lead-list/cold-email as a use; any mention of "cold email" is in a prohibited context ("not supported / out of scope"). | docs assertion test |
| FR-C-08 | **Consent-first acceptance checklist documented** (Owner/ESP side): opt-in record, double opt-in, unsubscribe link, sender identity, privacy notice, purpose match, no purchased/scraped list, ESP suppression respected. The module repeats it; the **Owner/ESP** executes and keeps proof. | README section + checklist items |
| FR-C-09 | **No invented consent tools:** no tool accepts `consent=true`, `subscribed=true`, `confirmed`, `opt_in`, or any attestation — the module cannot be used to manufacture consent evidence. | schema test: such keys → `invalid_data` |

**Carried from v0.2 (still binding):** FR-Z-01…FR-Z-18 (stateless, no writes, no logs of input, no network/LLM/accounts, no PII fields, no echo, caps, fail-closed, rules versioned `check_version z1.0.0`, deterministic, advisory labels, clean-room, no background work) and NFR-Z-01…08. **Superseded by this file:** none of FR-Z; the only v0.2 deltas that change are Δ list additions (below).

---

## 6. Acceptance gates & metrics (consent-first)

| # | Gate | Measured by |
|:-:|:--|:--|
| GC-1 | Tool list = **exactly 5** compute tools (info, check_message, check_claims, reply_triage_suggest, consent_checklist); no recipient/list/import/discover/send/approve tool or param anywhere | tool-list + schema tests |
| GC-2 | **100% of the send path is outside the module:** no send/queue/mailbox code path exists; README journey states the human sends via the ESP with the ESP unsubscribe footer | grep/import scan + docs |
| GC-3 | Every tool response carries the consent labels (FR-C-03); `outreach_consent_checklist` never returns a pass/approved/cleared field | schema test |
| GC-4 | `module_info` policy fields present (`consent_first`, `cold_outreach:false`, `prospecting:false`); docs test forbids cold/prospecting framing (FR-C-07) | tests |
| GC-5 | Checklist: deterministic, no-input, versioned item ids cover FR-C-05; every item `owner:"human"`, `status:"not_checked"`; no `pass`/`approved`/`cleared`/`present:true`; any kwarg → `invalid_data` | schema + item-id test |
| GC-6 | Reply enum v1.0 (10 values) drift test passes; `unsubscribe` suggestion text matches FR-C-06 | test |
| GC-7 | Zero-storage gates from v0.2 hold: **0 files written, 0 log lines with input, 0 network/LLM, deterministic byte-identical output, PII keys rejected** | v0.2 GZ-1…GZ-11 |
| GC-8 | Pilot (Owner's own opted-in audience only): 1 real newsletter copy checked with `check_message` + `check_claims` + `consent_checklist`, sent via the Owner's ESP; replies triaged via `reply_triage_suggest`; verdicts/reason codes/time recorded in the session log only (no text, no PII) | session log |
| GC-9 | D2 + D3 (≥20-task table, maker ≠ checker); clean-room sign-off; no Sellbird import | evidence + registry |

**Not claimed:** consent verification, deliverability, "compliance", "cleared to send", or that any email was sent by AXIS. A consent-first pilot may yield **zero** sends until the Owner's ESP list and opt-in flow exist — that is a valid outcome, not a failure.

---

## 7. Migration — retire cold framing & storage remnants

| What | Action | Owner |
|:--|:--|:--|
| **PR #261** (`feat/axis-outreach-phase2`, `7993128`: send/receive/inbox/triage/anchor/mailbox) | **Closed/parked — never merged** (v0.2 §8 unchanged); no cherry-pick. Branch/commit kept for reference | CTO |
| **MVP-0 storage code + 14 tools** (`#260` merged) | Remove per v0.2 §8 (storage, approval, evidence, tests; keep pure rule lineage) — unchanged | CTO |
| **PRD v0.1** — discovery FR-12/FR-13/FR-15, J-1/J-2 (discover/signal observation), M3 dedupe/suppression, M4 qualify/fit, M5 campaign/outbox, M6 approval, M7 reply store, M9 deal linking, §7 G-1…G-11, §8 P1/P2/P3, OQ-2/3/4/5 | **Retired** — mark the file "history only; cold-outreach & storage scope withdrawn (v0.3)" | Product (in a docs sync PR; no edit here) |
| **PRD v0.2** | Amended by this file (policy + §2 roles + 5th tool + consent gates); zero-storage sections stay valid | Product |
| **ADR-044** (data contract D2–D4, D7) and **ADR-045** (Phase 2, all) | Status amendments: data contract retired, ADR-045 withdrawn (as v0.2 §8); **ADR-047** (consent-first) accepted once Owner signs; ADR-046 amended **4→5 tools** if Owner accepts Δ-C-2 | CEO/architect |
| **Sales memo v0.1 / CMO memo v0.1** (storage, discovery, cold-outreach framing) | Superseded by the zero-storage and consent-first memos; keep for history | Sales/CMO |
| **`THAI-SIGNAL-CATALOG-v0.1`** | Stays as market knowledge for messaging/segmentation; **header note**: not a lead source, no outreach tool consumes it; "signals → email this business" is not a workflow | CMO |
| **Legal Phase-2 gates / Phase-2 design / Phase-0 compliance memo (§2 contact data, suppression)** | Parked/historical; still in force: clean-room boundary, taint list, "no storage/sending returns without gates" (Legal note §4) | Legal |
| **`outreach/README.md`** | Rewrite as the **zero-storage + consent-first** contract (no files/data dir; 5 tools; policy statement; ESP/consent ownership; honest limits) | CTO |
| **Registry / `opencode.jsonc` / `paths.py` / `.gitignore`** | Per v0.2 §8 (keep module disabled; remove data-dir seeding and gitignore exception) | CTO |

---

## 8. Risks & mitigations (consent-first delta)

| # | Risk | Mitigation |
|:-:|:--|:--|
| RC-1 | A user **does** cold email anyway and calls the checker → looks "validated" | No recipient/list fields; consent labels on every response; checklist flags cold-outreach phrasings; README says cold email is out of scope and spam; no discovery tools exist |
| RC-2 | The module is treated as the consent record ("we passed the checklist") | `consent_record_not_checked:true`, `dnc_not_checked:true`, `checks_not_performed[]`; checklist items `status:"not_checked"` + no pass verdict; docs: consent proof = ESP |
| RC-3 | Copy "pass" is read as legal clearance / "allowed to send" | `advisory:true`, `checks_not_performed` (v0.2 Δ-Z-1), "verdict ≠ authorization" wording; Legal note §5 |
| RC-4 | Newsletter copy exceeds the strict email caps (1,200 chars / 220 words) → blocked or bypassed | Do not bypass: add a `format: "newsletter"` cap decision (⚠️OQ-C-5); until decided, keep strict caps and document the limit |
| RC-5 | ESP injects the unsubscribe link in the footer → `opt_out_text` absent from the body | Document: pass the exact footer sentence as `opt_out_text`; the checklist carries the unsubscribe requirement (static); the footer remains the ESP's job |
| RC-6 | Expectation of cold growth returns ("just for research") | This PRD + v0.2 guards (no write path, no PII fields); new-lead work is inbound/content/opt-in lead capture (CMO/Content), not outreach |
| RC-7 | Reply enum drift between Sales (7) and CMO (10 values) | v1.0 = 10 values here; embedded + drift test; Sales confirms (⚠️OQ-C-7) |

---

## 9. Open questions (Owner / Legal / CTO / Sales)

| # | To | Question | Blocks |
|:-:|:--|:--|:--|
| OQ-C-1 | Owner | Confirm the consent-first policy as written (§1) — including: **only** recipients with their own opt-in; no discovery/prospect/lead lists; `THAI-SIGNAL-CATALOG` is not a lead source | start |
| OQ-C-2 | Owner | Which ESP/mail tool is **the** consent record (holds list, double opt-in, unsubscribe, suppression)? Should the checklist items mirror that ESP's exact steps/settings? | checklist v1.0 |
| OQ-C-3 | Owner | Confirm boundary cases: past customers / business-card contacts / "they replied to us once" — out of scope unless they opted in? (Recommend: yes — opt-in only; everything else is out) | policy edge |
| OQ-C-4 | Legal | Which consent elements must the checklist demand (opt-in timestamp? source? IP/log from ESP?); is double opt-in required or recommended? Final consent-first wording + privacy note. *(Not legal advice; counsel decides.)* | checklist wording |
| OQ-C-5 | Owner/CMO | Newsletter copy is longer than the strict email caps: add `format:"newsletter"` with a higher documented cap (not a bypass), or keep strict caps? | FR-Z-09 cap |
| OQ-C-6 | CMO/CTO | Add `channel` (`email`/`x_post`/`x_reply`/`line`) for channel-aware caps (CMO memo §2), or keep email-only MVP (no `channel` param)? | tool schema |
| OQ-C-7 | Sales | Confirm reply enum v1.0 = 10 values (adds `not_now`, `wrong_person`, `out_of_office` to the Sales 7) and that Sales adopts it | FR-C-06 |
| OQ-C-8 | Owner/CTO | Confirm Δ-C-2 (5th static tool `outreach_consent_checklist()`) and the ADR-046 4→5 amendment (ADR-047 D3 recommends it; items list per FR-C-05) | FR-C-04 |
| OQ-C-9 | Owner/CTO | Carried from v0.2: session-transcript caveat (OQ-Z-2), privacy wording (OQ-Z-4), keep/remove storage docs (OQ-Z-6), registry keep/remove (OQ-Z-7), accept no audit trail (OQ-Z-9) | docs sync |
| OQ-C-10 | CMO/CTO | Add **text-presence mode** to the checklist (CMO memo §2: sender identity / unsubscribe wording / "what you signed up for" / purchase-incentive language in the copy)? Needs input text → contract change; defer unless Owner asks. Today copy-side text checks come only from `check_message` | scope |

---

## 10. Deltas vs ADR-046 / ADR-047 / design (this file)

| # | Delta | Why |
|:-:|:--|:--|
| Δ-C-1 | `outreach_module_info` fields **as ADR-047 D3**: `policy:"consent-first"`, `consent_verification:false`, `audience_storage:false`, `cold_outreach:false`, `copy_scope:"opt_in_email_newsletter"`, `tools`=5 (keeps `storage/writes/network/llm/telemetry/sends:false`) | Makes policy machine-readable and testable |
| Δ-C-2 | 5th compute tool **`outreach_consent_checklist()` — static, no inputs** (ADR-046 4→5) returning `{id, requirement, owner:"human", status:"not_checked"}` + `advisory/storage/sends/network/check_version`; **no pass verdict** | Callable anchor for consent-first at drafting; honest because it verifies nothing |
| Δ-C-3 | Every check response adds `consent_record_not_checked:true`, `dnc_not_checked:true` and `checks_not_performed[]` = `consent_on_file, consent_scope, unsubscribe_status, do_not_contact, recipient_exists, recipient_verified, deliverability, send_caps` (extends v0.2 Δ-Z-1) | Honest limits stated in payload (ADR-047 D2, consent-first legal note §2) |
| Δ-C-4 | Checklist items include: no purchased/scraped list · no recipient outside the opted-in audience · double opt-in where used · privacy notice reference · no auto-reply (item list per FR-C-05) | Consent elements the Owner named + CMO memo |
| Δ-C-5 | Reply enum v1.0 = 10 values (CMO consent-first memo: 7 + `not_now`, `wrong_person`, `out_of_office`) embedded + drift test | Single vocabulary; closes CMO memo R3 (Sales confirms, OQ-C-7) |

---

## 11. Facts used & assumptions

**Facts (2026-12-21):** Owner direction via CEO (consent-first / opt-in only; never cold email) · v0.2 PRD exists (zero-storage, Option A, 4 tools) · ADR-046 `Proposed` (stateless 4-tool surface, `check_version z1.0.0`, caps: subject 400 / body 8,000 / claims 8,000 / reply 4,000 / lists 50×200 / request 16 KiB) · design doc Z-1…Z-9 · **ADR-047 `Proposed`** (consent-first; ESP/Owner owns audience+consent; 4→5 tools with static `outreach_consent_checklist()`; `module_info` fields; `checks_not_performed`) · **consent-first legal note**: consent/opt-in record is the Owner/ESP's; module `consent_checked:false`; G1 counsel **not a release gate** for the module, recommended before the first real opt-in campaign; gates re-activate if storage/send/network returns; approved TH/EN wording · zero-storage legal note: §5 wording "Paste text only — not contact lists" · CMO consent-first memo: enum v1.0 proposal (10 values), checklist text-presence proposal, newsletter cap gap, brand positioning line · CMO zero-storage memo: CMO `cmo_reply_triage` enum differs from Sales enum · Sales zero-storage memo: "no storage ≠ can send", `advisory_checks_passed` hazard · PR #261 (`7993128`) closed/parked; MVP-0 (#260) merged with 14 tools + storage contract; `outreach/` tree holds only `README.md`; `sales/suppressions.json` and `sales/reply_intents.json` do not exist; `marketing/brand.json` has `voice.avoid`.

**Assumptions to confirm:** 5th static tool accepted (Δ-C-2) · checklist items v1.0 · reply enum 10 values · email is the only MVP channel · the ESP is the consent record · no text-presence checklist in this MVP (OQ-C-10).

**D1 note (5 items).**
1. **Work:** amend AXIS Outreach to consent-first / opt-in only on top of the zero-storage design — own-audience email copy check, claims/consent checklist, reply-triage suggestion; no storage, no send, no cold outreach.
2. **Why an agent runs it:** deterministic copy/consent rules stated once, callable at drafting time; the human + ESP hold list, consent and sending; the machine keeps nothing.
3. **Agents + tools:** Sales/CMO specialists on `outreach_module_info` / `outreach_check_message` / `outreach_check_claims` / `outreach_reply_triage_suggest` / `outreach_consent_checklist` (+ CLI `check` from stdin); `cmo_*`, `sales_*` unchanged; ESP outside.
4. **Permission scope:** text/options only; no recipient, no list, no consent record; **no writes anywhere**, no reads, no network, no PII fields; `pass` ≠ authorization.
5. **Finish line:** GC-1…GC-9 (§6) + v0.2 GZ gates, D2 + D3 evidence, maker ≠ checker.
