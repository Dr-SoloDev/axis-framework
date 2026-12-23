# AXIS Outreach — Zero-Storage Design v0.1 (stateless module, consent-first)

| Field | Value |
|:--|:--|
| **Status** | 🟡 **DRAFT — docs only, rev 2026-12-21 (consent-first)** (branch `feat/axis-outreach-phase2`, PR #261 parked) · no code, no config, no commit |
| **Date** | 2026-12-21 (revised same day per Owner/CEO direction) |
| **Authority** | Owner directives 2026-12-21: **do not collect/store personal data at all** + **consent-first / opt-in only** (no cold email/discovery/prospect lists; email only to people who allowed receiving news) |
| **Decision records** | [`decisions/ADR-046-axis-outreach-zero-storage.md`](../../decisions/ADR-046-axis-outreach-zero-storage.md) (zero-storage) · [`decisions/ADR-047-axis-outreach-consent-first.md`](../../decisions/ADR-047-axis-outreach-consent-first.md) (consent-first, refines ADR-046, adds 5th tool) |
| **PRD** | `docs/prds/PRD-AXIS-OUTREACH-v0.2.md` (zero-storage Option A) · `docs/prds/PRD-AXIS-OUTREACH-v0.3-consent-first.md` (consent-first amendment; 5th tool Δ-C-2); this rev is a Δ for Owner ack |
| **Supersedes** | ADR-045 (withdrawn in full) · ADR-044 D2/D3/D4 data contract + D7 (amended) · PRD v0.1 storage requirements M1–M4/M6/M7 (retired) · PR #261 draft implementation |
| **Inputs (repo facts, 2026-12-21)** | `decisions/ADR-044-*`, `ADR-045-*`, `ADR-046-*`, `ADR-047-*`, `docs/plans/AXIS-OUTREACH-PHASE2-DESIGN-v0.1.md`, `docs/plans/AXIS-OUTREACH-ZERO-STORAGE-LEGAL-NOTE-v0.1.md`, `outreach/README.md`, `axis_mcp/outreach/*` (18 modules after `7993128`), `scripts/outreach_{approve,anchor,send,fetch,triage}.py`, `tests/test_outreach_*.py` (10 files) |

> All numbers marked ❓ are proposals, not facts. No legal advice — see Legal note; human sender remains responsible for consent/unsubscribe/email-marketing obligations.

---

## 1. Chosen shape — consent-first, stateless text checker

**AXIS Outreach = stateless assistive MCP module (pure functions over caller-supplied text) for opted-in email/newsletter copy.**

**Policy (consent-first / opt-in only):**

- The module exists to **check copy for an audience that already opted in** to receiving news/updates (newsletter, announcement, community/product update). It is **not** an outreach/cold-email/sales-prospecting engine.
- **No cold/unsolicited email, no discovery, no scraped/purchased lists, no prospect/lead/audience/enrichment features** — now or by extension of this design.
- **Audience list, consent record, unsubscribe preferences, DNC/suppression and actual sending/receiving live in the Owner's own ESP / mail tool / CRM.** AXIS never stores contacts/subscribers/replies/suppressions, never reads files, has no credentials, no send, no inbox, no mailbox adapter.
- **The module cannot verify consent or DNC (honest limit).** Every successful response carries `consent_record_not_checked: true` and `consent_verification: "outside_module"`; `outreach_check_message` and the checklist also carry `dnc_not_checked: true` (plus `checks_not_performed[]`); `outreach_module_info` advertises `consent_verification: "outside_module"`, `audience_storage: false`, `cold_outreach: false`. No field named `approved`/`cleared`/`allowed`/`consent_verified: true` exists, and the module never accepts attestation keys (`consent=true`, `subscribed=true` → `invalid_data`).
- A `verdict: pass` means **copy rules only** — it is **not** consent confirmation, **not** permission to send, **not** legal clearance. The human sender checks consent/unsubscribe in their own ESP before sending.

**Zero-storage invariants:**

- One call = one input document (inline JSON) → one deterministic result returned as JSON **in memory**, then forgotten.
- **Zero persistence:** no data directory, no files, no database, no `outreach/` runtime store, no approval/draft/outbox/inbox/sends/suppressions/proposals/anchor records, no events/evidence, no cache across calls, no log of input, no telemetry, no accounts, no env config, no secrets.
- **No PII schema:** inputs accept only copy text/options; no recipient/contact/email/phone/audience/consent fields — PII-named keys are rejected with `pii_not_accepted`.
- **No network, no LLM, no subprocess, no filesystem I/O** inside the module. Model calls stay with the caller's own agent session (outside the module and disclosed by the caller's provider terms).
- Bounded inputs; no timestamps/random/ids in output → byte-identical output for identical input.

### 1.1 Options evaluated

| Option | Verdict |
|:--|:--|
| **A. Stateless pure-function module (chosen)** | Keeps deterministic copy checks, claims check, triage suggestion and a static consent checklist; removes all collection/storage/approval/mailbox/send machinery. |
| B. Bring-your-own-storage (module writes caller-defined files) | Rejected as module responsibility; only **per-call inline context** (`brand_avoid`, `offer_facts`) is accepted and never persisted — part of A. |
| C. Remove the module entirely | Rejected: discards reusable MIT rule logic (Thai claims/honesty, copy checks, triage suggestion). |
| D. Keep storage minimized / behind flag | Rejected by zero-storage directive and keeps PII/legal surface. |
| E. Active send/receive (ADR-045) | Withdrawn (PR #261 closed/parked, not merged); also conflicts with consent-first/no-cold-outreach policy. |
| F. Cold email / discovery / prospect engine (ADR-044 v0.1 scope) | Rejected by consent-first direction. |

---

## 2. Tool contracts (5 tools, all read/compute; no write tools)

All tools: input = JSON object with **only** the documented fields; no file paths, no URLs-as-input, no nested objects. Unknown fields: PII-named keys (§2.6) → `pii_not_accepted`; other unknown fields → `invalid_data`. Output envelope: `{"ok": bool, "code": str, "data": {...}}` or `{"ok": false, "code": "...", "error": {"code","message"}}`. No `ts`, no random, no ids, no echo of input, no environment values — **byte-identical output for identical input** across runs/cwd/env.

Common advisory fields in every successful response (directly in `data`): `advisory: true`, `storage: false`, `sends: false`, `network: false`, `consent_record_not_checked: true`, `consent_verification: "outside_module"`, `check_version: "z1.0.0"`. `outreach_check_message` and `outreach_consent_checklist` additionally carry `dnc_not_checked: true` and `checks_not_performed[]`.

### 2.1 `outreach_module_info()`

Input: none. Output (static):

```jsonc
{ "ok": true, "code": "ok", "data": {
  "module": "outreach", "version": "0.2.0", "phase": "zero-storage",
  "policy": "consent-first", "copy_scope": "opt_in_email_newsletter",
  "storage": false, "writes": false, "network": false, "llm": false,
  "telemetry": false, "sends": false,
  "consent_verification": "outside_module", "audience_storage": false, "cold_outreach": false,
  "tools": ["outreach_module_info", "outreach_check_message",
            "outreach_check_claims", "outreach_reply_triage_suggest",
            "outreach_consent_checklist"],
  "honest_limits": ["consent_record_not_checked", "dnc_not_checked",
                    "recipient_not_checked", "no_send", "advisory_only"],
  "check_version": "z1.0.0",
  "triage_rules_version": "triage-rules-z1",
  "reply_enum_version": "1.0",
  "limits": { "subject_raw_chars": 400, "body_raw_chars": 8000,
              "claims_text_chars": 8000, "reply_text_chars": 4000,
              "context_items": 50, "context_item_chars": 200,
              "opt_out_text_chars": 200, "request_bytes": 16384 } } }
```

### 2.2 `outreach_check_message(subject, body, opt_out_text="", brand_avoid=[], allow_merge_tags=false)`

Scope wording: **opted-in email / newsletter copy check** (not a cold-outreach gate, not a send approval).

- Required: `subject`, `body` (strings; empty string is allowed as input and fails a check — never omitted-with-default-pass).
- Optional: `opt_out_text` (string ≤200), `brand_avoid` (list ≤50 strings ×200 chars), `allow_merge_tags` (bool, default false).
- **Not accepted (PII-named → `pii_not_accepted`, value never echoed):** `email`, `to`, `recipient`, `recipients`, `cc`, `bcc`, `phone`, `name`, `contact`, `company_id`, `deal_id`, `subscriber`, `subscribers`, `audience`, `list`, `consent`, `consent_record`, `source_url`. Other unknown keys (`path`, `file`, `url`, `draft_id`, nested objects) → `invalid_data`.

**Checks (blocking unless marked warn):**

| Check | Rule | Reason code |
|:--|:--|:--|
| input/schema | types, limits, unknown/PII keys, NUL/control chars rejected | `invalid_data` / `pii_not_accepted` / `input_too_large` |
| `subject_non_empty` | non-empty after NFKC + whitespace collapse | `subject_empty` |
| `subject_single_line` | no CR/LF | `subject_multiline` |
| `subject_length` | ≤80 chars normalized | `subject_too_long` |
| `body_non_empty` | non-empty after normalization | `body_empty` |
| `body_length` | ≤1,200 chars normalized | `body_too_long` |
| `body_words` | ≤220 words | `body_too_many_words` |
| `links_http_count` | ≤1 `http(s)://` link | `too_many_links` |
| `links_scheme` | any other `scheme://` link blocks; `mailto:` opt-out not counted | `link_scheme_not_allowed` |
| `merge_tags` | `{{x}}`, `{x}`, `%x%`, `[[x]]` detected on NFKC-normalized text with invisible chars stripped; block unless `allow_merge_tags: true` (then passes with `detail.allowed_by_caller: true`) | `merge_tag_unresolved` |
| `banned_phrases` | module's clean-room list (Thai absolute health/outcome claims + pre-release/honesty claims, carried from gate v1.1.0) **plus** caller `brand_avoid` (normalized substring match) | `banned_phrase:mod-<n>` / `banned_phrase:caller-<n>` |
| `opt_out_wording` | contains a phrase from the versioned opt-out list or the caller's `opt_out_text` (normalized substring) — required for opted-in marketing/newsletter copy | `opt_out_missing` |
| `honesty_suffix` | contains a versioned honesty marker (`pre-release`, `e1 not passed`, `e1 ยังไม่ผ่าน`, …) | `honesty_suffix_missing` |
| `check_error` | any check raising → verdict blocked | `check_error` |
| ⚠ warn `invisible_chars` | zero-width/invisible present (legitimate in Thai) | warning only |
| ⚠ warn `exclamation_marks` | `!`/`！` present | warning only |
| ⚠ warn `claims_present` | numeric/superlative tokens present — advise `outreach_check_claims`; never flips verdict | warning only |

**Not checked here (honest limits, included in output):** `consent_record_not_checked: true`, `dnc_not_checked: true`, `recipient_exists`, `recipient_verified`, `deliverability`, `send_caps`, sender identity/ESP setup, legal compliance. No recipient/consent/DNC data exists in the module — **`pass` ≠ permission to send**.

Output schema:

```jsonc
{ "ok": true, "code": "ok", "data": {
  "verdict": "pass",                    // pass | blocked
  "checks": [ { "name": "subject_length", "severity": "block",
                "passed": true, "reason_code": null,
                "detail": { "chars": 41, "max": 80 },
                "check_version": "z1.0.0" } ],
  "reasons": [], "warnings": ["exclamation_marks"],
  "consent_record_not_checked": true, "dnc_not_checked": true,
  "checks_not_performed": ["consent_record", "do_not_contact", "recipient_exists",
                           "recipient_verified", "deliverability", "send_caps"],
  "advisory": true, "storage": false, "sends": false, "network": false,
  "check_version": "z1.0.0" } }
```

- Error/fail-closed: invalid schema/types/PII key → `ok:false` with `invalid_data`/`pii_not_accepted`; oversize → `input_too_large`; no partial pass; missing required field errors (never empty-pass). Internal check exception → `verdict: "blocked"`, reason `check_error`.
- Deterministic: no clock/random; versioned rule tables; changing a blocking rule without bumping `CHECK_VERSION` fails a guard test.
- Interview note on newsletter copy: the rule set is inherited from gate v1.1.0; whether newsletter length/link limits should differ is an Owner open question (§6) — until decided, keep parity and bump `check_version` if changed.

### 2.3 `outreach_check_claims(text, offer_facts=[])`

- Input: `text` ≤8,000 chars (required); `offer_facts` list ≤50 strings ×200 chars (default `[]`); same PII/unknown-key rules.
- Extracts numeric tokens (`\d+(?:[.,]\d+)?%?`) and versioned superlative tokens (`best`, `fastest`, `guaranteed`, `#1`, `100%`, `ดีที่สุด`, `อันดับ 1`, …) after NFKC normalization; tokens not found (case-insensitive normalized substring) in any `offer_facts` item → `unmatched`.
- Output: `{"ok":true,"code":"ok","data":{"verdict":"ok"|"unmatched","unmatched":[{"token":"100%","index":12,"kind":"numeric|superlative"}],"facts_checked":N,"advisory":true,"storage":false,"sends":false,"network":false,"check_version":"z1.0.0"}}`. Invalid/oversize → errors; check raise → `ok:false, code:"check_error"`.
- Advisory only (does not decide truth); tokens returned ephemerally to caller; nothing stored.

### 2.4 `outreach_reply_triage_suggest(text)`

- Input: `text` ≤4,000 chars (required); no headers/email addresses/recipient fields; same PII/unknown-key rules. Caller passes reply body text they already hold from their own ESP/mail tool.
- Deterministic precedence rules (versioned `triage-rules-z1`): `unsubscribe` > `wrong_person` > `out_of_office` > `not_now` > `objection` > `pricing_question` > `interested` > `info_request` > `other`; empty/whitespace-only → `empty`.
- Embedded enum v1.0 (10 values): `unsubscribe, objection, pricing_question, interested, info_request, not_now, wrong_person, out_of_office, other, empty`; `reply_enum_version: "1.0"`. Change = version constant + drift test (no runtime file read).
- `prompt_injection_flag`: deterministic markers → bool + `injection_markers` = rule ids only. Advisory: no reply generated, no message sent, no text executed, no classification stored; user applies any unsubscribe handling in their own ESP.
- Output: `{"ok":true,"code":"ok","data":{"suggested_category":"unsubscribe","enum_version":"1.0","rules_version":"triage-rules-z1","matched_rules":["unsub-001"],"prompt_injection_flag":false,"injection_markers":[],"needs_human_review":false,"advisory":true,"storage":false,"sends":false,"network":false,"check_version":"z1.0.0"}}`. Invalid/oversize → errors; no match → `other` + `needs_human_review: true`.

### 2.5 `outreach_consent_checklist()` — 5th tool (static compute-only, no input, no storage)

- Input: **none** (any argument/field → `invalid_data`; it is an argument-less static computation). It rejects attestation keys (`consent`, `subscribed`, `consent_record`) — the module cannot manufacture consent evidence.
- Returns a fixed, versioned pre-send checklist for the human sender. **No state:** every item always has `status: "not_checked"`; the tool does not record, accept, or verify anything. No pass/approved/cleared verdict field exists.
- **PRD v0.3 Δ-C-2 variant (open question):** PRD v0.3 proposes optional `subject`/`body`/`kind` text inputs returning presence findings (`present: true|false|"unknown"|"not_checkable_by_text"`, `human_only[]`, `status: "human_action_required"`, `verified_by_module: false`, no pass verdict). That remains compute-only/no-storage; this design chooses the static **no-input** form per Owner directive wording and leaves the variant as OQ (§6 #2). Invariants identical either way.
- Output:

```jsonc
{ "ok": true, "code": "ok", "data": {
  "policy": "consent-first", "scope": "opt_in_email_newsletter",
  "status": "not_checked",
  "items": [
    { "id": "audience_opt_in", "owner": "human", "status": "not_checked",
      "requirement": "Recipients are on the owner's own opt-in audience list in their ESP/mail tool." },
    { "id": "consent_record_held_by_owner", "owner": "human", "status": "not_checked",
      "requirement": "Consent/opt-in record (source + date) is held in the owner's ESP/CRM — not in AXIS." },
    { "id": "no_purchased_scraped_list", "owner": "human", "status": "not_checked",
      "requirement": "Audience was not bought, scraped, or assembled from unsolicited contacts." },
    { "id": "unsubscribe_mechanism", "owner": "human", "status": "not_checked",
      "requirement": "The ESP provides working unsubscribe and the message contains opt-out wording." },
    { "id": "sender_identity", "owner": "human", "status": "not_checked",
      "requirement": "Sender identity / reply address / honest subject are set by the owner." },
    { "id": "claims_checked", "owner": "human", "status": "not_checked",
      "requirement": "Factual claims were checked against offer_facts (outreach_check_claims)." },
    { "id": "honesty_suffix", "owner": "human", "status": "not_checked",
      "requirement": "Pre-release honesty suffix is present where applicable." },
    { "id": "no_cold_recipients", "owner": "human", "status": "not_checked",
      "requirement": "No recipient outside the opted-in audience is included." },
    { "id": "no_auto_reply", "owner": "human", "status": "not_checked",
      "requirement": "Replies are handled by the owner/ESP; AXIS stores nothing and never auto-replies." }
  ],
  "consent_record_not_checked": true, "dnc_not_checked": true,
  "consent_verification": "outside_module", "verified_by_module": false,
  "checks_not_performed": ["consent_record", "do_not_contact", "recipient_exists",
                           "recipient_verified", "deliverability", "send_caps"],
  "advisory": true, "storage": false, "sends": false, "network": false,
  "check_version": "z1.0.0" } }
```

- The checklist is advisory: it cannot verify consent, opt-in source, or unsubscribe state; the human checks those in their ESP. No pass/approved/cleared verdict field exists.

### 2.6 Shared limits, schema rejection & CLI

| Item | Limit ❓ |
|:--|:--|
| `subject` raw | ≤400 chars (check cap 80 normalized) |
| `body` raw | ≤8,000 chars (check cap 1,200 normalized / 220 words) |
| `claims text` | ≤8,000 chars |
| `reply text` | ≤4,000 chars |
| list fields (`brand_avoid`, `offer_facts`) | ≤50 items × ≤200 chars |
| `opt_out_text` | ≤200 chars |
| total serialized request | ≤16 KiB; depth ≤2 (`object → string/boolean/list<string>`) |

- **PII-named keys** (`email`, `to`, `recipient`, `recipients`, `cc`, `bcc`, `phone`, `name`, `contact`, `company_id`, `deal_id`, `subscriber`, `subscribers`, `audience`, `list`, `consent`, `consent_record`, `source_url`) → `pii_not_accepted` (names the key, never echoes the value). Other unknown/nested/path/file/url keys → `invalid_data`.
- Limit breaches reject before rule work (`input_too_large`/`invalid_data`/`pii_not_accepted`), no truncation, no partial pass.
- **CLI: stdin only.** `solocorp outreach check` reads the draft text from **stdin** (never body in argv, no `--file`, no output-file option); prints the same JSON; `solocorp outreach check-claims` and `solocorp outreach triage` likewise stdin-only; `solocorp outreach consent-checklist` prints the static checklist. No state, no shell-history body trace. CLI is optional (MCP + CLI both); neither writes files.

---

## 3. Privacy & security architecture

| Property | Design | Verification |
|:--|:--|:--|
| Disk writes | none — no `os`/`pathlib`/`shutil`/`tempfile`/`sqlite3`/`shelve`; no data dir, no `.jsonl`, no `outreach/` runtime files | AST/import guard + monkeypatched `open`/`os.open`/`Path` writers + snapshot test with empty temp dir |
| Data dir / env | module reads **no env** (`SOLOCORP_OUTREACH_DIR` removed/unused); no config file | run with env cleared + `SOLOCORP_OUTREACH_DIR` pointing at empty dir → dir stays empty |
| Logging / audit | none — no `logging`, no `print` in tool path, no events/evidence/files; results returned only to caller | capture stdout/stderr/logging handlers during all tool calls → empty |
| Network / LLM | none — no `socket`/`urllib`/`http`/`ssl`/`smtplib`/`imaplib`/`subprocess`; no model call | AST import guard + socket monkeypatched to raise during all tests |
| Secrets | none required; no key/token/env read | grep/AST: no `environ`, `getenv`, `hmac`, `secrets` import |
| Untrusted text | regex/NFKC/string ops only; never `eval`/`exec`/`format`-render/template; reply text is data, never commands | code scan + fixture with injection strings |
| PII schema | no email/contact/recipient/audience/consent/source-url fields; PII-named keys → `pii_not_accepted`; other unknown fields rejected | negative schema tests |
| Consent / DNC | **not verifiable** by module (no audience/consent/DNC data, no network/file); every response carries `consent_record_not_checked: true`, `consent_verification: "outside_module"`; message check + checklist also `dnc_not_checked: true`; `module_info` reports `consent_verification: "outside_module"`, `audience_storage: false`, `cold_outreach: false`; sender checks in ESP | schema/output tests + wording review |
| Memory-only | per-call function locals; no module-level mutable state/cache; no background threads/`atexit` | determinism test across calls; scan for module globals mutated |
| Fail-closed | invalid/oversize/missing required/PII key/raise → error or `blocked`, never pass | fault-injection test |
| Host transcript note | **Honest limit:** the MCP client/session may log tool arguments in its own session transcript (outside this module). Module adds no logging; callers pass only copy text they already have — never recipient/audience/contact lists; CLI stdin path exists for drafts the user prefers not to put in a chat transcript. | documented in module instructions/README |

**Audit statement:** no module audit trail by design (nothing persisted). Any org audit is kept by the caller's own systems under their policy.

**Integrations after zero-storage:** `outreach` reads no files (`sales/signals.json`, `marketing/brand.json` not read); callers pass `brand_avoid`/`offer_facts` inline. Audience/consent/unsubscribe/DNC live in the Owner's ESP/mail tool; Sales/CMO own their own data contracts; outreach advises on text only.

---

## 4. Removal / migration plan (unchanged by consent-first; tool count 5)

### 4.1 Disposition of PR #261 and merged PR #260

| Item | Action |
|:--|:--|
| **PR #261** (`7993128`, +9,590 lines, 32 files, DRAFT/parked) | **Close as superseded** (do not merge). Keep branch/commit for reference until ADR-046/047 are checked, then delete branch. No cherry-picks. |
| **Merged PR #260** (storage MVP-0 on `main`) | **Follow-up removal PR** on `main` after Owner/CEO ack ADR-046/047 + CEO/Owner check (maker ≠ checker). Remove storage code and replace tool surface with §2 (5 tools). |
| **Module enabled state** | `outreach` **stays disabled by default** in `opencode.jsonc` / module registry **until QA + Owner check** after the rewrite (no auto-enable on merge). |
| Local runtime data (`outreach/*.jsonl`, `approvals/`, etc.) | Not in git; module never reads/deletes. Owner/user removes manually if any exists from testing — no migration needed (no production data). |

### 4.2 Files on `main` (from #260) — delete / rewrite

| File | Action |
|:--|:--|
| `axis_mcp/outreach/store.py` | **delete** (1,536 lines: files, approvals, events, suppression, validation-of-files) |
| `axis_mcp/outreach/cli.py`, `scripts/outreach_approve.py` | **delete** (human approval CLI writing files) |
| `axis_mcp/outreach/gate.py` | **rewrite to pure** — keep rule lists/logic, drop `store` import and file reads; input = subject/body/options; export `CHECK_VERSION` |
| `axis_mcp/outreach/tools.py` | **rewrite** — 5 tools (§2), no `_existing_*`/file helpers, no `uuid`/writes |
| `axis_mcp/outreach/server.py` | **rewrite tool registration** (5 tools; `--smoke`/`--tools`/`--version`); instructions state consent-first, stateless, no storage/send |
| `axis_mcp/outreach/__init__.py` | version bump (`0.2.0`), `PHASE = "zero-storage"` |
| `outreach/README.md` | **rewrite** as stateless + consent-first module contract (inputs/outputs/limits/versioning/no-storage/no-cold-outreach guarantees + honest limits); drop all data-file schemas |
| `.gitignore` | remove `outreach/*` / `!outreach/README.md` runtime-data rules if no data dir remains ❓ |
| `config/module-registry.json` `outreach` entry | update description (consent-first zero-storage, disabled default) + keep module (stdio); `opencode.jsonc` block stays disabled |
| `config/departments.json` `shared_services` | unchanged (outreach still a shared module, not a department — ADR-044 D1) |
| `tests/test_outreach_store.py`, `test_outreach_approval.py` | **delete** |
| `tests/test_outreach_gate.py` | **rewrite/port** cases to pure text-input tests + consent flags/PII keys |
| `tests/test_outreach_module.py` | **rewrite** (5 tools, tool-list guard: no write/send/fetch/approve/list/import; module_info flags; consent checklist static; smoke) |
| `tests/test_outreach_zero_storage.py` | **new** (§5) |
| `tests/test_mcp_card.py`, `test_mcp_hub.py`, `test_pool_audit_evidence.py` | update counts/descriptions if they assert outreach tool/module totals |

### 4.3 Files on #261 branch only (discarded with PR close, no action on `main`)

Phase-2 modules `anchor.py`, `anchor_cli.py`, `config.py`, `evidence.py`, `fetch.py`, `gates.py`, `mailbox.py`, `mailbox_live.py`, `send.py`, `triage.py`; scripts `outreach_{anchor,send,fetch,triage}.py`; tests `test_outreach_{anchor,fetch,mailbox,phase2_config,send,triage}.py`, `tests/outreach_support.py`; docs `AXIS-OUTREACH-PHASE2-DESIGN-v0.1.md`, `AXIS-OUTREACH-PHASE2-LEGAL-GATES-v0.1.md`, `AXIS-OUTREACH-CLEAN-ROOM-TAINT-LIST.md`; `sales/reply_intents.json` + `sales/README.md` +23 lines; ADR-045 stays in history as **Withdrawn**; `outreach/README.md` Phase-2 additions dropped by rewrite.

### 4.4 Effort estimate

- **Removal + stateless rewrite PR:** ~2–3 focused days ❓ — Day 1: pure rules/tools/server rewrite (5 tools) + rewrite gate/module tests; Day 2: zero-storage/consent test suite + counts/docs/README + CI; Day 3 (half): D2 run output + D3 ≥20-task table + independent check (maker ≠ checker), evidence under `bus/evidence/outreach/`.
- Net code: delete ~2,500+ lines storage/CLI/tests from #260, add ~650–950 lines pure rules/tools/tests. #261's ~9,590 lines are never merged.
- No data migration; no new runtime dependencies.

---

## 5. Test plan & acceptance (for the removal/rewrite PR)

### 5.1 `tests/test_outreach_zero_storage.py` (new)

| # | Test | Expectation |
|:-:|:--|:--|
| Z-1 | AST/import guard on `axis_mcp/outreach/*.py` | no import of `os`, `pathlib`, `shutil`, `tempfile`, `sqlite3`, `logging`, `socket`, `urllib`, `http`, `ssl`, `smtplib`, `imaplib`, `subprocess`, `hmac`, `secrets`, `random`, `time`, `datetime`; no `open(`/`environ`/`getenv`; no `print(` in tool path; no module-level mutable state |
| Z-2 | Filesystem write guard | monkeypatch `builtins.open` (write modes), `os.open`, `Path.write_text/write_bytes/mkdir/open`, `tempfile.*`, `sqlite3.connect` to raise → every tool still works; 0 calls |
| Z-3 | No data dir / env | run all tools with env cleared and `SOLOCORP_OUTREACH_DIR=<empty temp>`; assert temp stays empty; no `outreach/` created in cwd |
| Z-4 | No stdout/stderr/log | capture stdout/stderr/logging during all tools → empty (only returned JSON) |
| Z-5 | Network-blocked | monkeypatch `socket.socket` to raise → all tools work |
| Z-6 | Determinism | identical input twice (and from different cwd/env) → byte-identical JSON; no `ts`/time/random fields |
| Z-7 | Schema rejects PII/unknown | `to`, `email`, `recipient`, `recipients`, `cc`, `bcc`, `phone`, `name`, `contact`, `company_id`, `deal_id`, `subscriber`, `audience`, `list`, `consent`, `consent_record`, `source_url` → `pii_not_accepted` (key named, value not echoed); `path`, `file`, `url`, `draft_id`, nested → `invalid_data` |
| Z-8 | Bounds | subject >400 / body >8000 / reply >4000 / claims >8000 / >50 items / item >200 / request >16 KiB / NUL byte → `input_too_large` or `invalid_data`, never pass |
| Z-9 | Fail-closed | missing required field → `invalid_data`; injected check exception → `verdict blocked` + `check_error` (never pass) |
| Z-10 | Tool surface | `--tools`/`server` list exactly 5 tools; no write/send/fetch/approve/list/import/import-contacts/discovery tool; `module_info` booleans false for storage/writes/network/llm/telemetry/sends/audience_storage/cold_outreach; `consent_verification: "outside_module"`, `policy: "consent-first"` |
| Z-11 | Consent checklist static | `outreach_consent_checklist()` takes no fields (extra arg → `invalid_data`); returns fixed items all `status: "not_checked"`; no pass/approved/cleared field; two calls byte-identical; no disk/env/log/network; no input accepted; attestation keys rejected |
| Z-12 | Consent honest-limits | Every tool response carries `consent_record_not_checked:true`, `consent_verification:"outside_module"`; `outreach_check_message` also `dnc_not_checked:true`, `checks_not_performed` incl. `consent_record`/`do_not_contact`; flags true on pass and block; module docs/README state `pass` ≠ consent/permission to send |
| Z-13 | No cold-outreach features | grep/AST: no send/import/discovery/enrich/prospect/lead/contact-list/audience-storage/mailbox code or tool names; no filesystem/network code paths |
| Z-14 | CLI stdin-only (if CLI ships) | `outreach check` reads body only from stdin; rejects body-in-argv/`--file`; no stdout echo of input; writes nothing; no shell-history body via argv |
| Z-15 | No consent attestation accepted | inputs `consent`, `subscribed`, `consent_record`, `consent_verified` (any tool, any value) → `invalid_data`/`pii_not_accepted`; no tool returns `consent_verified:true`/`approved`/`allowed`/`cleared` |

### 5.2 Ported rule tests (`test_outreach_gate.py` → `outreach_check_message`)

- Each blocking check ≥1 passing + ≥1 blocking case (subject empty/multiline/over-80; body empty/over-1200/over-220 words; links 0/1/2 + non-http scheme + `mailto` excluded; 4 merge-tag patterns + `allow_merge_tags`; banned module list + caller `brand_avoid`; opt-out list + caller `opt_out_text`; honesty suffix present/absent).
- Warnings (invisible chars, exclamation, claims-present) never flip verdict.
- Thai corpus: NFKC, ZWSP (warn only), พ.ศ. digits, Thai opt-out/honesty phrases round-trip un-mangled.
- Version bump guard: changing a rule without bumping `CHECK_VERSION` fails; output carries `check_version`.
- `outreach_check_claims`: numeric/superlative in `offer_facts` → `ok`; unmatched → listed (not pass); list/threshold bounds.
- `outreach_reply_triage_suggest`: each of 10 enum values; empty → `empty`; precedence; injection markers flag + rule ids only; unknown/plain text → `other` + `needs_human_review`; enum version constant; advisory true; no store fields.
- Newsletter/consent wording & honest limits: output labels advisory/storage/sends/network flags; docs state verdict ≠ send authorization; no suppression/DNC/email_status/consent field accepted.

### 5.3 Acceptance gates

- **ZS-1:** removal PR removes all storage/write/file/CLI writing code paths; `grep`/AST proves zero filesystem/network/log/secret capability in module.
- **ZS-2:** Z-1…Z-14 pass; ported rule tests pass; CI invocation unchanged (`python -m pytest tests/ central_bus/tests/ ...`).
- **ZS-3:** D2 (run output + exit code) and D3 (≥20-task table: expected / actual / root cause) for zero-storage module; maker ≠ checker; evidence `bus/evidence/outreach/`.
- **ZS-4:** Registry/config/docs updated (module-registry description; README zero-storage + consent-first contract; PR #261 closed; ADR-045 marked Withdrawn; counts tests updated).
- **ZS-5:** `outreach_module_info` and `--smoke` report 5 tools, `policy: consent-first`, `storage:false … sends:false`, `consent_verification:"outside_module"`, `audience_storage:false`, `cold_outreach:false`; `outreach` module stays **disabled by default** in `opencode.jsonc` until QA + Owner check.

---

## 6. Open questions for Owner/CEO

1. **5th tool:** approve adding static compute-only `outreach_consent_checklist()` (4 → 5 tools; PRD v0.2 amendment) — **static no-input (this design) or PRD v0.3 Δ-C-2 optional `subject/body/kind` presence-findings variant**? Checklist item wording/coverage ok?
2. **Newsletter caps:** keep gate v1.1.0 limits for opted-in newsletters (body ≤220 words, links ≤1) or allow newsletter-specific caps (requires bumping `check_version` and new rules)? Recommended: keep parity until decided.
3. **Contract path:** keep `outreach/README.md` as the stateless + consent-first contract (tracked, same path) or move it under `docs/`?
4. **Tool names:** approve `outreach_module_info`, `outreach_check_message`, `outreach_check_claims`, `outreach_reply_triage_suggest`, `outreach_consent_checklist`; CLI subcommands (`check`, `check-claims`, `triage`, `consent-checklist`)?
5. **Reply enum:** embed enum v1.0 + version constant in module (recommended, no file) or keep `sales/reply_intents.json` tracked?
6. **Module default & placement:** keep `outreach` disabled by default in `opencode.jsonc`/registry until QA + Owner check; keep `shared_services` layer in `departments.json`?
7. **PR #261:** confirm close as superseded (no cherry-picks) and removal PR directly from `main` post-#260.
8. **Legacy local data:** confirm Owner deletes any local `outreach/` runtime files manually after removal PR (module will not touch them).
9. **Legal wording:** approve privacy sentence rewrite (Legal note §5) + state "consent-first policy, advisory only, not legal advice; owner is sender/controller; counsel review recommended before first real campaign" (OQ-Z-4).

---

*Zero-Storage Design v0.1 rev consent-first (2026-12-21) — Architect draft, docs only · not implemented, not committed · maker ≠ checker pending*
