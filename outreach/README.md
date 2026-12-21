# outreach/ — AXIS Outreach data contract (MVP-0)

Source of truth for outreach work shared by Sales and CMO. The `outreach` MCP
module is the **only writer** of everything here; a missing or invalid file is
`missing_data` / `invalid_data`, never a guess. **Nothing in this module sends
email, approves work, calls the network or calls an LLM in MVP-0.**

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
- **Sends:** `sends: false` — no tool sends, approves, or networks.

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
  and sends in their own inbox tool. Approval records prove intent, not delivery.
- **Residual approval-chain limitation (must be resolved before any Phase 2 send
  path):** approval decisions are append-only and cross-checked between
  `approvals/*.json` and `approval_decided` events in `events.jsonl`, but those files
  are unkeyed local files. A local filesystem writer who deletes both the tail
  decision record and its matching event (or rewrites the whole history
  consistently) cannot be detected without a keyed/external anchor; adding one is a
  Phase 2 prerequisite.
