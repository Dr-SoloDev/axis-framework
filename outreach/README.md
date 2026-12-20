# outreach/ — AXIS Outreach data contract (MVP-0 + Phase 2)

Source of truth for outreach work shared by Sales and CMO. The `outreach` MCP
module is the **only writer** of everything here; a missing or invalid file is
`missing_data` / `invalid_data`, never a guess. **MCP tools never send email,
approve work, fetch replies, call the network or call an LLM.** Phase 2 adds
human-only TTY CLIs (keyed approval anchor, send behind gates G1–G7, explicit
reply pull, deterministic triage) — all default OFF and documented in
[Phase 2 — send/receive](#phase-2--sendreceive-mvp-1-default-off).

Architecture: [`decisions/ADR-044-axis-outreach-module-architecture.md`](../decisions/ADR-044-axis-outreach-module-architecture.md)

## Files

| File | Tracked? | Purpose |
|:--|:--:|:--|
| `README.md` | ✅ git | this contract |
| `companies.jsonl` | ❌ gitignored | append-only company records |
| `contacts.jsonl` | ❌ gitignored | append-only contact records (PII) |
| `signals.json` | ❌ gitignored | signal **observations** with provenance (`{"signals":[…]}`) |
| `campaigns.json` | ❌ gitignored | campaign records (`{"campaigns":[…]}`) |
| `outbox.json` | ❌ gitignored | draft messages (`{"drafts":[…]}`), immutable |
| `approvals/<approval_id>.json` | ❌ gitignored | approval requests; `approved`/`rejected` are human-authored |
| `suppressions.json` | ❌ gitignored | do-not-contact list (canonical, fail-closed) |
| `events.jsonl` | ❌ gitignored | append-only audit events |
| `send-config.json`, `KILL_SWITCH` | ❌ gitignored | Phase 2 flags/caps/gates/kill switch (no secrets) |
| `approvals/anchors.jsonl`, `approvals/anchor-head.json` | ❌ gitignored | keyed approval anchor chain + signed head (evidence copy in `bus/evidence/outreach/anchor-head.json`) |
| `sends.jsonl` | ❌ gitignored | append-only send state rows (ids/hashes only) |
| `inbox/replies.jsonl`, `inbox/sync-state.json`, `inbox/triage.jsonl` | ❌ gitignored | sanitized replies, cursor, deterministic triage |
| `proposals/activity-<proposal_id>.json` | ❌ gitignored | Sales activity proposal payload (never writes `sales/`) |

All data files are runtime data (ADR-043 D3) and are local-only. Gitignore
policy (added in the Phase 1 PR): `outreach/*` ignored, `!outreach/README.md`.

Data dir resolution: `SOLOCORP_OUTREACH_DIR` if set, else `paths.ensure_workspace_dir("outreach")`
(repo root in dev; `<data_root>/workspace/outreach` for packaged installs).

## Common rules

- **IDs:** `^[a-z0-9][a-z0-9_-]{0,63}$` (no path traversal, no spaces).
- **Timestamps:** ISO-8601 with timezone, e.g. `2026-12-20T10:00:00+00:00`.
- **Append-only logs** (`*.jsonl`, `signals.json`, `campaigns.json`, `outbox.json`,
  `approvals/` entries, `suppressions.json` entries): never edit or delete an existing
  row/entry. The **effective record** for an id is the last valid row with that id.
  Compaction (if ever) is an offline human operation, not a tool.
- **Validation:** a whole-file parse failure = `invalid_data`; bad rows are reported
  with their problems and excluded, never dropped silently. A write validates first
  and rejects bad input (`invalid_data`) without appending.
- **No secrets:** never store API keys, SMTP/IMAP passwords or tokens in this tree.
  Approval HMAC key and mailbox credentials live outside the repo (env or 0600
  files under `~/.config/solocorp/outreach/`).
- **MCP sends:** `sends: false` — no MCP tool sends, approves, fetches, networks or
  calls an LLM. Phase 2 actions are human-only TTY CLIs only (no daemon/cron).

## companies.jsonl

One object per line:

```json
{"ts":"2026-12-20T10:00:00+00:00","id":"c-acme","name":"Acme","domain":"acme.test","website":"https://acme.test","country":"TH","source_url":"https://acme.test/","observed_at":"2026-12-20T09:00:00+00:00","note":""}
```

Required: `ts`, `id`, `name`, `source_url` (http/https), `observed_at`.
Optional: `domain` (lowercase host), `website`, `country`, `note` (≤1000 chars).
Rows with the same `id` supersede earlier rows (append only).

## contacts.jsonl

```json
{"ts":"2026-12-20T10:05:00+00:00","id":"p-acme-1","company_id":"c-acme","email":"owner@acme.test","name":"","role":"","email_status":"unknown","source_url":"https://acme.test/contact","observed_at":"2026-12-20T09:00:00+00:00"}
```

Required: `ts`, `id`, `company_id` (must reference a known company or the row is
rejected), `email` (lowercased on check), `source_url` (http/https), `observed_at`.
`email_status`: `verified` · `risky` · `guess` · `invalid` · `unknown` (default `unknown`).
A contact whose email or domain matches `suppressions.json` is **skipped and never
stored** (the write result reports `suppressed: n`).

## signals.json (observations, not the catalog)

```jsonc
{ "signals": [
  { "id": "sig-001", "company_id": "c-acme", "code": "NO_ONLINE_BOOKING",
    "value_text": "phone only", "value_num": null,
    "source_url": "https://acme.test/", "observed_at": "2026-12-20T09:00:00+00:00",
    "confirmed": false }
] }
```

Required: `id`, `company_id`, `source_url` (http/https), `observed_at`.
Optional: `code` (UPPER_SNAKE_CASE), `value_text`, `value_num`.
`confirmed` is always `false` — the module never confirms a signal. Confirmed
signal definitions live in `sales/signals.json` (Sales owns; read-only here).

## campaigns.json

```jsonc
{ "campaigns": [
  { "campaign_id": "camp-001", "name": "Q1 booking outreach",
    "goal": "book 5 demos", "channel": "email",
    "brief_ref": "marketing/briefs/example.md", "created_at": "2026-12-20T10:10:00+00:00" }
] }
```

Required: `campaign_id`, `name`, `goal`, `channel`, `created_at`.
`channel`: `email` (MVP-0 only) — other values rejected until their phase.
`brief_ref` (optional) points at a CMO brief read-only (`marketing/briefs/…`
or an id); never copy brief content into `outreach/`.
Campaign `status` is **derived** (see state machine): MVP-0 creates `draft` only.

## outbox.json (immutable drafts)

```jsonc
{ "drafts": [
  { "draft_id": "draft-001", "campaign_id": "camp-001", "contact_id": "p-acme-1",
    "subject": "…", "body": "…", "created_at": "2026-12-20T10:15:00+00:00",
    "draft_sha256": "<64 hex>", "supersedes": null }
] }
```

Required: `draft_id`, `campaign_id`, `contact_id`, `subject`, `body`, `created_at`,
`draft_sha256`, `supersedes` (id or `null`). Drafts are never edited; to change
copy, create a new draft with `supersedes: <old draft_id>`.

`draft_sha256 = sha256(utf8(NFC(subject) + "\n" + NFC(body)))`.

Draft state machine (derived, not stored): `draft` → `pending_approval` (a pending
approval request exists) → `approved` | `rejected` (from the approval record) ·
`superseded` (a later draft names it in `supersedes`) · `sent_externally` is
Phase 2 only and never appears in MVP-0.

## approvals/<approval_id>.json

```jsonc
{ "approval_id": "apr-001", "campaign_id": "camp-001", "draft_id": "draft-001",
  "draft_sha256": "<64 hex>", "decision": "pending",
  "requested_at": "2026-12-20T10:20:00+00:00", "requested_by": "outreach-mcp",
  "gate": { "verdict": "pass", "checks": [], "evaluated_at": "2026-12-20T10:20:00+00:00" },
  "decided_at": null, "approved_by": null, "note": "" }
```

`decision`: `pending` · `approved` · `rejected` · `revoked`.
The tool writes **only** `decision: "pending"` (plus the gate snapshot). A human
writes `approved`/`rejected`/`revoked` as a **new append-only decision record**
`approvals/<approval_id>.<decision>.<seq>.json` (starting seq 1) with
`decided_at`, `approved_by` (non-empty human handle), `request_sha256`,
`previous_decision_sha256` and a self-hash `record_sha256`; the pending request
file is never edited. Every decision is also written to `events.jsonl` as an
`approval_decided` event carrying `decision`, `decision_seq`, `draft_id` and
`record_sha256`. `load_approvals` / `check_approval` cross-check the decision
files against those events and treat a missing, extra, truncated or mismatched
side as `approval_chain_invalid` (fail-closed). An approval is valid only when
**all** hold:

1. `decision == "approved"` and `approved_by` is non-empty
2. `draft_sha256` equals the recomputed hash of the current draft
3. `campaign_id`/`draft_id` exist and the draft is not superseded
4. the contact is not suppressed and the campaign is not archived
5. `outreach_pre_send_gate(draft_id)` re-evaluates to `pass`

Any failure = `blocked` with a reason code (`approval_invalid`,
`approval_chain_invalid`, `hash_mismatch`, `suppressed`, `gate_failed`,
`missing_data`, …). Approval never means "sent".

## suppressions.json

```jsonc
{ "entries": [
  { "value": "owner@acme.test", "kind": "email", "reason": "asked to stop",
    "added_at": "2026-12-20T10:00:00+00:00", "added_by": "outreach-mcp" }
] }
```

`kind`: `email` · `domain`. Matching: email compared lowercased/exact; domain
matches exact or subdomain. Append-only; restrictive only (no remove tool).
**Fail-closed:** a missing or unreadable file makes every gate verdict
`blocked` with `missing_data` — never "nothing to check".

## events.jsonl

One audit object per line, appended by every write tool:

```json
{"ts":"2026-12-20T10:20:00+00:00","event":"approval_requested","actor":"outreach-mcp","ids":{"approval_id":"apr-001","draft_id":"draft-001"},"draft_sha256":"<64 hex>","bus_forwarded":false}
```

`event`: `company_imported` · `contact_imported` · `signal_recorded` ·
`campaign_created` · `draft_created` · `approval_requested` ·
`approval_decided` (human CLI) · `suppression_added`.
Never store email bodies or credentials in events (ids and hashes only).

## Gate (`outreach_pre_send_gate`) — deterministic, no network

Input: `draft_id`. Blocking checks:

- source files readable/valid (fail-closed): outbox, contacts, companies, campaigns,
  suppressions, `marketing/brand.json`; missing/invalid → `blocked` (`missing_data` /
  `invalid_data`), and an erroring check → `blocked` (`check_error`)
- draft/contact/campaign exist and are valid; draft hash matches recomputed hash; draft
  not superseded; campaign not archived
- contact email present, `email_status == "verified"` (with source + date), not
  suppressed by email exact or domain exact/subdomain
- subject non-empty, single line, ≤80 chars; body non-empty, ≤1200 chars,
  **≤220 words (block)**
- merge tags detected on NFKC-normalised text with invisible/zero-width chars stripped:
  `{{…}}`, `{…}`, `%…%`, `[[…]]`; unresolved token or field not in the contact/company
  allowlist → block
- no banned phrases (brand `voice.avoid` + module rules incl. Thai claims); at most 1
  http(s) link and no non-http(s) link scheme (`mailto:` opt-out not counted); opt-out
  wording present (campaign `opt_out_text` when set, else versioned list);
  **honesty suffix required** (pre-release / E1-not-passed marker)

Output: `{"verdict":"pass|blocked","checks":[…],"reasons":[…],"warnings":[…],"send":false,"gate_version":"1.1.0"}`.
Warnings (invisible chars, exclamation marks, unmatched claims, brief unavailable) never
flip the verdict.

## Tool reference (MVP-0, prefix `outreach_`)

Read: `module_info` · `list_companies` · `list_contacts` · `list_signals` ·
`campaign_status` · `pre_send_gate`.
Write (append-only or pending-only): `import_companies` · `import_contacts` ·
`record_signal` · `create_campaign` · `draft_message` · `request_approval` ·
`add_suppression`.

Not in MVP-0: send · approve/reject · inbox · discovery · enrichment · LLM ·
draft edit/delete · network calls.

## Read/write ownership with Sales and CMO

- **Sales:** outreach reads `sales/signals.json` (catalog) read-only; never writes
  `sales/`. Deal creation stays with Sales/human.
- **CMO:** outreach reads `marketing/brand.json` and `brief_ref` read-only; never
  writes `marketing/`. Direction/briefs stay with CMO.
- **Content:** outreach may reference a `content_artifact_id`; never writes Content artifacts.
- **DNC:** canonical is `outreach/suppressions.json`; `sales/suppressions.json` is legacy
  (migration is an open question in ADR-044).

## Honest limits

- Empty or missing collections report zeros/`missing_data`; nothing is invented.
- Gate checks are rule-based (false positives/negatives possible); a human approves
  via TTY CLI. Phase 2 send is a human-only TTY CLI behind gates G1–G7 and never
  auto-sends; approval records prove intent, not delivery.
- **Approval-chain keyed anchor (Phase 2 implemented, CLI-only):** decisions are
  now also anchored in the append-only HMAC chain `approvals/anchors.jsonl` with
  signed head + evidence copy; unanchored MVP-0 approvals are refused for send
  (`approval_unanchored`, no grandfathering). The keyed anchor detects
  fabrication/alteration/tail deletion while the head/evidence survives; a
  same-OS-user full rollback of all local files (including evidence copy) still
  needs an external anchor (future Central Bus follow-up).
- Phase 2 send/receive is default OFF and human-CLI only; MCP tools still never
  send, approve, fetch replies or auto-reply. Design:
  [`decisions/ADR-045-axis-outreach-phase2-send-receive.md`](../decisions/ADR-045-axis-outreach-phase2-send-receive.md)
  and [`docs/plans/AXIS-OUTREACH-PHASE2-DESIGN-v0.1.md`](../docs/plans/AXIS-OUTREACH-PHASE2-DESIGN-v0.1.md).

## Phase 2 — send/receive (MVP-1, default OFF)

Phase 2 keeps the **MCP tool list at 14 tools** (no send/approve/fetch/triage
tool) and puts every action behind human-only, TTY-gated CLIs. All Phase 2
runtime files remain under gitignored `outreach/*` (except this README and the
tracked Sales enum `sales/reply_intents.json`).

### Keyed approval anchor (`hmac-sha256-v1`, stdlib)

- Every human decision record (approve/reject/revoke) now also appends one line
  to `approvals/anchors.jsonl` and rewrites `approvals/anchor-head.json`
  atomically plus a copy at `bus/evidence/outreach/anchor-head.json`.
  Fields: `v, alg, key_id, chain_seq, prev_anchor_sha256, approval_id,
  campaign_id, draft_id, draft_sha256, decision, decision_seq, record_sha256,
  decision_file_sha256, anchored_at, mac`; `mac = HMAC-SHA256(key,
  canonical_json(anchor without mac))`; `anchor_sha256 = sha256(canonical_json(anchor))`.
  `approval_decided` events include `anchor_sha256` (ids/hashes only).
- Key source (only human CLIs import `anchor.py`; `store/gate/tools/server` never
  do): env `OUTREACH_APPROVAL_KEY` (64 hex chars = 32 bytes) +
  `OUTREACH_APPROVAL_KEY_ID` (default `k1`), or `0600` file
  `~/.config/solocorp/outreach/approval-keys.json` (`v:1`, `active_key_id`,
  `keys:{id: 64hex}`). Path inside repo/outreach data dir, loose permissions,
  invalid material, unknown key id or key-id conflict → fail-closed.
- **No grandfathering:** MVP-0 unanchored approvals are never sendable
  (`approval_unanchored`); a new approval request + keyed human approve is
  required. Tools never backfill anchors.
- CLIs: `scripts/outreach_approve.py` (signs decisions; `verify-anchor`),
  `scripts/outreach_anchor.py keygen|rotate|status|verify` (TTY for mutations;
  rotation keeps old keys for verifying unexpired old approvals; never prints
  key material).
- Verify re-checks key store, contiguous chain/prev hashes/MACs, anchor→decision
  file bytes/field hashes, signed head + evidence copy, and existing
  approvals/events chain. Residual limit: a same-OS-user full rollback of all
  local files (including evidence copy) is still undetectable without an
  external anchor (future Central Bus follow-up).

### Send config, caps, quiet hours, gates

`outreach/send-config.json` (human-edited, no secrets). **Missing/unreadable/
invalid = everything OFF** (`send_disabled`/`receive_disabled`, kill switch
engaged). Schema: `version:1`, `phase2{send_enabled:false, receive_enabled:false,
triage_enabled:false, kill_switch{engaged,reason,changed_at,changed_by},
allowed_operators[], allowed_recipients[], allowed_domains[], owner_opt_in_ref,
caps{per_day_total:10, per_domain_per_day:1, per_approval_attempts:1,
soft_bounce_limit:2}, quiet_hours{enabled:true,start:"18:00",end:"09:00",
tz:"Asia/Bangkok",weekdays_only:true}, approval_max_age_hours:72,
stale_send_minutes:10}`,
`gates{legal_counsel_ref, owner_email_source_attestation_ref,
clean_room_signoff_ref, anchor_key_id, owner_self_test_send_id}`,
`mailbox{adapter:"none"|"fake"|"imap_smtp", credential_source:"env"|"file",
from_address}`. Unknown fields/types rejected. **Recipient allowlist:** default
is Owner/self-test only (`mailbox.from_address` is always allowed); sending to
any other recipient is refused (`recipient_not_allowed`) until the Owner
explicitly adds the address to `phase2.allowed_recipients` or its domain to
`phase2.allowed_domains` (exact or subdomain). G6/G7 still apply.

`outreach/KILL_SWITCH` marker presence = engaged always (stat error = engaged);
config `kill_switch.engaged` also blocks. `outreach_send.py kill engage` creates
the marker immediately; `disengage` requires TTY + operator allowlist + confirm.

Gates G1–G7 (reported ✅/❌ by `outreach_send.py gates` / `status --gates` and
`outreach_fetch.py status`): G1 legal counsel ref, G2 Owner-attested verified
email source ref, G3 mailbox auth/from_address, G4 clean-room signoff ref,
G5 active anchor key id present, G6 recorded self-test send to Owner's own
address, G7 Owner opt-in ref + non-empty `allowed_operators`. A gate check that
raises = refusal, never pass.

### Send path (human CLI only)

`scripts/outreach_send.py plan|send|status|resolve|bounce|kill|gates` — one
approval per invocation, TTY + typed `y` confirm, operator in
`allowed_operators`, no `--yes`/batch/env bypass, no daemon/cron. The whole
revalidate→append path holds an exclusive per-approval lock
(`outreach/locks/send-<hash>.lock`, `fcntl.flock`) so overlapping invocations
cannot both pass preflight and send twice; a second invocation revalidates and
gets `already_sent`/`send_in_progress`. Send revalidates in order:
config/flags/kill switch/operator → keyed anchor + approved decision +
maker≠approver + expiry (72h) → draft hash/superseded/campaign archived/
contact/suppression/verified email → gate pass (current `gate_version`) +
sender identity (`sender_name`,`sender_reply_to`,`opt_out_text`) + no
`claims_unmatched` → idempotency state → caps/attempts/soft-bounce → quiet hours
→ recipient allowlist (`recipient_not_allowed` by default for non-Owner) →
gates G1–G7 (G6 may be bypassed only for the Owner self-test recipient) →
human confirm. Uses exact approved subject/body bytes. Every terminal send
attempt writes a local evidence bundle `bus/evidence/outreach/<date>/send-<send_id>/`
(`MANIFEST.json`, `result.json`, `SHA256SUMS`, `verify.sh`; ids/hashes only, no
email/subject/body).

States derived from append-only `sends.jsonl`: `approved` (no row) → `queued`
→ `sending` → `sent` | `failed` | `unknown`; stale queued/sending after
`stale_send_minutes` derives `unknown` (the same config value gates
`resolve_send`); human `resolve <send_id> sent|not-sent`
appends `send_resolved` → `resolved_sent` / `resolved_not_sent`. Idempotency key
`sha256(approval_id:draft_sha256:decision_seq)`; terminal/in-progress states
refuse replay (`already_sent`, `send_in_progress`, `send_unknown_unresolved`);
`failed`/`resolved_not_sent` stop at `attempts_exhausted`. No auto retry.
`bounce <send_id> hard|soft`: hard bounce immediately appends suppression
(`reason: hard_bounce`, fail-safe, restrictive-only) and writes its evidence
bundle; soft appends a `bounce_soft` row and blocks at `soft_bounce_limit`.
Every suppression append (tool/triage/hard-bounce CLI) writes a local evidence
bundle `bus/evidence/outreach/<date>/<supp-id>/` (ids/hashes only; value hashed,
no plaintext email). `sends.jsonl`/events carry ids and hashes only
(recipient/domain sha256), never subject/body/full email.
`outreach_anchor.py verify <approval_id>` / `outreach_approve.py verify-anchor
<approval_id>` run the full chain/head/evidence verification and require the
anchored decision for that approval; triage CLI refuses when the kill switch is
engaged.

### Mailbox adapters & secrets

`axis_mcp/outreach/mailbox.py` exposes `MailboxAdapter` (`preflight`, `send`,
`fetch`): `none` (refuse), `fake` (local file sandbox under
`SOLOCORP_OUTREACH_MAILBOX_DIR`, no network), `imap_smtp` (live; imported lazily
from `mailbox_live.py`, the only module importing `smtplib`/`imaplib`/`ssl`).
Credentials: env `OUTREACH_IMAP_HOST/USER/PASSWORD` (+ optional `_PORT`),
`OUTREACH_SMTP_HOST/USER/PASSWORD` (+ optional `_PORT`) or `0600` file
`~/.config/solocorp/outreach/mailbox.env` outside repo — never in repo/logs/
evidence/errors. Live adapter additionally requires `SOLOCORP_OUTREACH_LIVE=1`
(and `send_enabled`/`receive_enabled` + gates). Tests default to fake only.

### Reply ingest & deterministic triage

- `scripts/outreach_fetch.py pull|status|reset-cursor` — explicit human TTY pull
  only (requires `receive_enabled`, operator, kill switch off, gates
  G1/G3/G4/G7). Read-only mailbox access (BODY.PEEK header/text only; never
  marks seen/moves/deletes). Live IMAP uses `BODYSTRUCTURE` to fetch only
  message headers and text/plain|html part sections via `BODY.PEEK`; attachment
  parts are never downloaded (single-part text uses `BODY.PEEK[HEADER]` +
  `BODY.PEEK[TEXT]`; unparseable structures return headers only). `inbox/sync-state.json` cursor has
  `{adapter,folder,uidvalidity,last_uid,updated_at,cursor_hash}`; UIDVALIDITY
  change/corrupt state → `cursor_invalid` until human `reset-cursor`.
  `inbox/replies.jsonl` is append-only, dedupes by `Message-ID` (missing →
  synthetic `sha256:<raw_sha256>` + `synthetic_id:true`), stores sanitized plain
  text ≤4000 chars (NFKC, HTML→text, quoted/signature stripped, `truncated`),
  hashes (`text_sha256`,`raw_sha256`), thread correlation via
  `In-Reply-To`→`References` against `sends.jsonl` (`rfc_message_id`/
  `provider_message_id`), `kind` (`reply`/`bounce`/`auto_reply`),
  `bounce_type`/`bounce_recipient`; attachments counted in
  `attachments_ignored` and never stored. Unmatched → `matched_send_id:null`,
  `contact_id:null` (never guesses).
- `scripts/outreach_triage.py run|classify|suppress|propose-activity|list` —
  deterministic, no LLM, no auto-reply, requires `triage_enabled` + operator for
  mutations and refuses when the kill switch is engaged. Classification enum loads at runtime from the single Sales-owned
  tracked file `sales/reply_intents.json` (`version` + `intents` list v1.0:
  `unsubscribe, objection, pricing_question, interested, info_request, not_now,
  wrong_person, out_of_office, other, empty`); missing/invalid → refuse
  (`missing_data`/`invalid_data`), no hardcoded fallback. Precedence:
  unsubscribe > wrong_person > out_of_office > not_now > objection >
  pricing_question > interested > info_request > other; empty text → `empty`.
  `prompt_injection_flag` + `injection_markers` store rule ids only (never
  matched text). **Fail-safe** (Owner-approved Δ FR-52): deterministic
  `unsubscribe`/hard bounce appends suppression immediately inside the
  human-triggered CLI (`reason: unsubscribe_reply|hard_bounce`,
  `source: triage_cli`, hashed `source_ref`); ambiguous negative wording only
  sets `suppression_proposed` until human `suppress <message_id>` (TTY confirm).
  `propose-activity` writes only `proposals/activity-<proposal_id>.json` with a
  ready `sales_log_activity` payload (`deal_ref:null`, `human_confirm_required:true`,
  bounded note without reply instructions) and never writes `sales/` or calls
  Sales MCP. Triage records append to `inbox/triage.jsonl` with
  `enum_version`, `rules_version: triage-rules-v1`, `confidence`,
  injection/suppression/proposal fields.

### Phase 2 events additions

`events.jsonl` may now also contain: `send_refused`, `send_queued`,
`send_started`, `send_accepted`, `send_failed`, `send_unknown`, `send_resolved`,
`send_self_test_recorded`, `reply_imported`, `reply_triaged`,
`suppression_proposed`, `activity_proposed`. All carry ids/hashes only — never
subject, body, full email, credentials or matched injection text.

### Retention (report-only — Owner + counsel confirm, no auto-delete)

Proposal: replies/triage/proposals 12 months; sends/events 24 months; anchors,
approvals, suppression kept while needed (suppression persists even if contact
is deleted). No automatic deletion exists.

### Phase 2 honest limits

- Deliverability is unproven; `sent` means provider accepted only.
- Local key model detects fabrication/alteration/tail deletion while anchor head
  or evidence copy survives; same-OS-user full rollback is not detectable
  without an external anchor (future Central Bus follow-up).
- Provider (SMTP/IMAP/API) sees recipient/subject/body — privacy wording must
  match the chosen path; counsel G1 gates live enablement.
- Rule-based gate/triage are deterministic heuristics (false positives/negatives
  possible); `needs_human_review` flags exist; no reply is ever auto-answered.
- Losing the approval key or mailbox credentials stops send/receive
  (fail-closed) until Owner rotates/reconfigures.
- `sales-new` must read the same `sales/reply_intents.json` before Phase 2
  enablement (Owner/CTO follow-up; no second enum list).
