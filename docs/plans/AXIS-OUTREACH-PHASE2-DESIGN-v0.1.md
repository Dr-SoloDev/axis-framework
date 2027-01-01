# AXIS Outreach — Phase 2 Send / Receive Design v0.1

| Field | Value |
|:--|:--|
| **Status** | 🟡 **DRAFT — docs only, not implemented, not committed** (branch `feat/axis-outreach-phase2`) |
| **Date** | 2026-12-20 |
| **Decision record** | [`decisions/ADR-045-axis-outreach-phase2-send-receive.md`](../../decisions/ADR-045-axis-outreach-phase2-send-receive.md) |
| **Parents** | PRD `docs/prds/PRD-AXIS-OUTREACH-v0.1.md` (M7 FR-50…54, J-8/J-9, P2 gates, OQ-2/6/8) · ADR-044 (D7 conditions, D2 data contract) · `outreach/README.md` (MVP-0 contract) · Legal memo `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` (R1/R3/R5) · Sales/CMO memos |
| **Maker** | Architect (พี่ทรงศักดิ์) subagent · **Checker** CEO / Owner (ยังไม่ตรวจ) |
| **Scope** | Design only: send path, keyed approval anchor, mailbox adapter boundary, reply ingest/triage, data additions, enablement gates, CLI inventory, test plan. **No code, no config, no commit.** |

> **Marking rule:** `❓proposal` = default to Owner decision; every number in this doc is a proposal, not a measured fact. Facts are cited to repo files. No claim that Phase 2 works until D2/D3 evidence exists (rules/06).

---

## 1. Scope, invariants, non-goals

**In scope (Phase 2 / MVP-1):**

1. **Keyed approval anchor** — closes the residual Phase-1 limitation (`outreach/README.md` "Honest limits": unkeyed local files could be rewritten/deleted consistently).
2. **Send path** — `approved → queued → sending → sent | failed | unknown`, exact revalidation at send time, caps, quiet hours, kill switch, idempotency, bounce/unsubscribe → suppression.
3. **Mailbox adapter boundary** — `MailboxAdapter` interface, fake + live (Owner's own mailbox only), secrets outside repo, Owner opt-in + counsel gate.
4. **Reply ingest & triage** — explicit pull only, immutable reply store, header-based threading, shared-enum classification + injection flag, failure-safe suppression, Sales activity **proposal** (never writes `sales/`).
5. **Enablement gates** — feature flags off by default; system refuses to send until every gate is met and documented.

**Hard invariants (never relaxed in Phase 2):**

- **No MCP tool sends, approves, fetches replies from a mailbox, or auto-replies.** MCP tools stay at the 14 MVP-0 tools (read + draft/request-approval/suppression/import).
- **Human-written, keyed, hash-bound approval** for the exact `draft_sha256` — revalidated at send time, not trusted from the approved state.
- **Tools never sign.** Signing key is readable only by human-only TTY CLIs; MCP module code never imports the anchor signer or reads key material.
- **Fail-closed:** missing/invalid key, config, suppression file, enum file, anchor head, or readable gate reference = refusal/blocked, never "assume OK".
- **No LLM inside the module, no background loops/daemons/cron** in MVP-1. Every send/fetch/triage action is an explicit human-triggered CLI command.
- **Secrets never stored in repo/`outreach/`/logs/evidence.** PII stays runtime data (gitignored).
- **Zero Sellbird coupling** (clean-room, FR-61). This design used repo docs only; no Sellbird source was read.
- **`sales/` and `marketing/` never written by outreach** (ADR-044 D2). Activity/deal changes are **proposals** for Sales MCP / humans.

**Out of scope (deferred):** auto-send/scheduler, multi-sender, warmup networks, paid email verifier, hosted multi-user, LINE/Thai channel automation, App UI button (P3), auto-reply, inbox LLM classifier, cross-CRM sync.

---

## 2. Enablement gates & feature flags (fail-closed)

### 2.1 Feature flags

Runtime config file: `outreach/send-config.json` (gitignored, human-edited; schema §5). If the file is **missing, unreadable, or invalid** → every Phase-2 CLI refuses with `send_disabled` / `receive_disabled` (never defaults to on).

| Flag | Default | Effect when false/absent |
|:--|:--:|:--|
| `phase2.send_enabled` | `false` | `outreach_send.py` refuses in preflight (`send_disabled`), no provider call, no send row |
| `phase2.receive_enabled` | `false` | `outreach_fetch.py pull` refuses (`receive_disabled`), no IMAP connection |
| `phase2.kill_switch.engaged` | `true` (when file missing or unreadable) | any send refused (`kill_switch_engaged`); engage is also possible by creating `outreach/KILL_SWITCH` |
| `phase2.triage_enabled` (triage CLI runs local only) | `false` | triage CLI refuses (`triage_disabled`) — optional convenience flag |

`outreach/KILL_SWITCH`: a plain file (any content). **Presence = engaged** — a fast emergency brake that does not require parsing JSON; `stat` error is treated as engaged (fail-closed).

### 2.2 Prerequisite gates recorded in config

All of these must be present and refer to existing (non-empty) artifacts before `send_enabled`/`receive_enabled` may be `true`. The send/fetch CLI re-checks them at runtime; any missing → refusal with a specific reason code.

| Gate | Value in config | What it proves | Owner of gate |
|:--|:--|:--|:--|
| **G1 — Legal counsel (R5)** | `gates.legal_counsel_ref`: path to signed checklist/evidence | Human Thai counsel reviewed PDPA bases, email-marketing consent/opt-out, sender identification, retention, privacy wording (`CLEAN-ROOM-AND-COMPLIANCE` §2.6, R5) | Owner + counsel |
| **G2 — Verified email source (OQ-2)** | `gates.owner_email_source_attestation_ref` | Owner-attested rule for `email_status: verified` (`verified_source` + `verified_at`, FR-12) | Owner |
| **G3 — Mailbox auth** | `mailbox.credential_source` + `mailbox.from_address`; secrets present in env/0600 file outside repo | Owner's own mailbox authenticated; secrets never in repo/config | Owner |
| **G4 — Clean-room (OQ-8)** | `gates.clean_room_signoff_ref` | Per-contributor sign-off trailers + Owner-published tainted exclusion list; implementer/checker non-tainted | Owner/Legal |
| **G5 — Approval key** | `gates.anchor_key_id` matching key file (§3) | Key exists, 0600, outside repo; key id active | Owner |
| **G6 — Owner self-test** | `gates.owner_self_test_send_id` (`send_accepted` to Owner's own address) | One real send to the Owner's own address recorded before any third-party recipient | Owner |
| **G7 — Owner opt-in** | `phase2.owner_opt_in_ref` + `phase2.allowed_operators` (non-empty OS usernames) | Explicit Owner opt-in to live send/receive; operator allowlist | Owner |

`outreach_send.py status --gates` / `outreach_fetch.py status` print each gate ✅/❌ with the reason code of the first failing gate. A gate check that raises is a refusal, never a pass.

### 2.3 Counsel checklist (what G1 must contain before enabling)

1. Lawful basis for B2B email to a named person in Thailand (PDPA) — confirmed by counsel, not by us (`CLEAN-ROOM-AND-COMPLIANCE` §2.6 #1).
2. Data-subject rights handling: access/correct/delete contact while keeping suppression (§2.6 #2).
3. Email marketing requirements: sender identification (`sender_name`, `sender_reply_to`), honest subject, opt-out wording + honoring (§2.6 #3).
4. Transfer/processor disclosure if a mailbox provider (IMAP/SMTP or API) processes contact data/body (§2.6 #4) — privacy wording (§2.7) must match actual path.
5. Retention schedule confirmed (§7; §2.6 #5).
6. Breach/incident handling note and contact point.
7. Written sign-off artifact referenced by `gates.legal_counsel_ref`.

---

## 3. Keyed approval anchor (closes the Phase-1 residual limitation)

### 3.1 Problem & decision

MVP-0 approval decisions are append-only and cross-checked against `approval_decided` events, but all are **unkeyed local files**: a local writer who rewrites the decision record, its event, and the chain consistently (or deletes the tail record + matching event) cannot be detected (`outreach/README.md` "Honest limits"). Phase 2 requires a keyed anchor before any send can trust an approval.

**Chosen primitive: `hmac-sha256-v1` — stdlib `hmac` + `hashlib`, zero new runtime dependency.**

| Option | Verdict |
|:--|:--|
| **HMAC-SHA256 (chosen)** | ✅ stdlib, no dependency change (NFR-07), fits MIT core; key is a 0600 file/env outside the repo; only human CLIs load it, so MCP tools cannot sign (enforced by code boundary + AST guard test). |
| Ed25519 via `cryptography` | ❌ would add a runtime dependency to the MIT core (`pyproject.toml` pins 7 deps, `cryptography` is not one). Kept as an additive future `alg` value (`ed25519-v1`) if the key ever moves to a different trust boundary. |
| External KMS/HSM | Out of scope for local-first MVP-1. |

**Honest residual limit:** a local actor who controls the same OS user can still roll back **all** local state (keys file excluded if stored elsewhere) to an older consistent snapshot. The keyed anchor detects fabrication, alteration, and tail deletion whenever the anchor head survives; it does not defeat full-rollback by the same OS user. Remote/append-only anchoring of the head (Central Bus) is an optional follow-up, not claimed in MVP-1.

### 3.2 Key material & source

- **Preferred:** `~/.config/solocorp/outreach/approval-keys.json` (mode `0600`, directory `0700`, **outside repo and outside `outreach/`**):
  ```jsonc
  { "v": 1, "active_key_id": "k1",
    "keys": { "k1": "<64 hex chars = 32 bytes>", "k0": "<kept for verifying older decisions>" } }
  ```
- **Alternative (single key):** env `OUTREACH_APPROVAL_KEY` (64 hex) + `OUTREACH_APPROVAL_KEY_ID` (default `k1`).
- **Refusals (fail-closed):** path inside repo root or `outreach/` (`anchor_key_in_repo`), file mode has group/other bits (`anchor_key_permissions`), key < 32 bytes or not hex (`anchor_key_invalid`), no key/missing file (`anchor_key_missing`), unknown `key_id` (`anchor_key_unknown`), key_id reused with different material (`anchor_key_conflict`).
- Only human-only CLI modules read keys: `axis_mcp/outreach/anchor.py` (sign/verify helpers) + `cli.py` (approve) + `send` CLI. `tools.py`, `server.py`, `gate.py`, `store.py` **never import `anchor` and never read the key env/file** (AST/import guard test).
- Key material never printed, logged, stored in events/evidence, or returned in errors (errors name the field).

### 3.3 Anchor record & head

New runtime files under `outreach/approvals/` (gitignored, append-only):

**`approvals/anchors.jsonl`** — one line per human decision, written by the human CLI **after** the decision record + event succeed (or as part of the same command; order: decision file → event → anchor line → head rewrite; a crash between steps leaves a decision without anchor = **unsendable**, detected as `anchor_missing`):

```jsonc
{ "v": 1, "alg": "hmac-sha256-v1", "key_id": "k1",
  "chain_seq": 1, "prev_anchor_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
  "approval_id": "apr-001", "campaign_id": "camp-001", "draft_id": "draft-001",
  "draft_sha256": "<64 hex>", "decision": "approved", "decision_seq": 1,
  "record_sha256": "<64 hex from decision record>",
  "decision_file_sha256": "<sha256 of the decision file bytes>",
  "anchored_at": "2026-12-20T11:00:00+00:00",
  "mac": "<64 hex>" }
```

- `mac = HMAC-SHA256(key(key_id), canonical_json(anchor_without_mac))` where canonical JSON = UTF-8, `sort_keys=True`, `separators=(",",":")`, `ensure_ascii=False` (same convention as `store.approval_record_hash`).
- `anchor_sha256 = sha256(utf8(canonical_json(anchor_including_mac)))` (computed, not stored in the line).
- `prev_anchor_sha256` = previous line's `anchor_sha256` (genesis = 64 zeros).

**`approvals/anchor-head.json`** — signed head, rewritten atomically (tmp + `os.replace`) by the human CLI after each anchor; a copy is written to `bus/evidence/outreach/anchor-head.json` on every decision so truncating both `anchors.jsonl` and `anchor-head.json` under `outreach/` still leaves the evidence copy to contradict it:

```jsonc
{ "v": 1, "alg": "hmac-sha256-v1", "key_id": "k1",
  "chain_seq": 1, "line_count": 1, "anchor_sha256": "<64 hex>",
  "updated_at": "2026-12-20T11:00:00+00:00", "mac": "<64 hex>" }
```

The decision record itself (`approvals/<id>.<decision>.<seq>.json`) is **unchanged** in format except optional `anchor_sha256` recorded in the `approval_decided` event ids (extra id field, ids/hashes only). This keeps MVP-0 record hashing (`record_sha256`) untouched.

### 3.4 Verify path (used by `outreach_approve.py verify-anchor`, `outreach_send.py` preflight, `outreach_send.py status`)

All must hold; any single failure = `anchor_invalid` (or the specific code):

1. Key source valid (§3.2); every `key_id` referenced by any anchor/head exists in the key store (old keys kept until their anchored approvals are expired/revoked).
2. `anchors.jsonl` parses; `chain_seq` is contiguous `1..N`; each `prev_anchor_sha256` matches the previous line; every `mac` recomputes with its `key_id`.
3. Each anchor maps to an existing decision file whose bytes match `decision_file_sha256`, whose `record_sha256` matches, and whose `approval_id`/`decision`/`decision_seq`/`draft_sha256` match the anchor.
4. Every decision record dated in the Phase-2 era must have **exactly one** anchor; an anchor without a decision or a decision without an anchor = `anchor_mismatch` (deleted tail detected against `anchors.jsonl` or head).
5. `approvals/anchor-head.json` matches the last anchor (`chain_seq`, `line_count`, `anchor_sha256`) and its `mac` recomputes; the `bus/evidence/outreach/anchor-head.json` copy exists and matches the same head (`anchor_head_missing` / `anchor_head_mismatch` → fail-closed).
6. Existing MVP-0 checks still pass (`load_approvals` chain + event cross-check → `approval_chain_invalid`).
7. **No grandfathering:** a decision record with no anchor (all MVP-0 approvals) is **not sendable** (`approval_unanchored`). The human must create a new approval request + human-keyed approve. No tool backfills anchors.

### 3.5 Signing path & rotation

- Only `scripts/outreach_approve.py` (`approve`/`reject`/`revoke`) signs, inside the existing TTY + typed-confirm flow (`cli.main` → `decide`), after writing the decision record and event. Missing/invalid key → decision command **fails before writing the decision** (`anchor_key_missing`/`anchor_key_invalid`), exit non-zero. (A rejected/revoked decision is also anchored so the chain stays complete.)
- New helper CLI `scripts/outreach_anchor.py` (human-only, TTY):
  - `keygen --key-id k2` — appends a fresh 32-byte key to the `0600` keys file (prints only `key_id`, never the key).
  - `rotate --to k2` — sets `active_key_id=k2`; old keys stay for verification.
  - `status` / `verify` — head, chain length, active/known key ids, per-approval anchor status.
  - `list-tainted`/no — not in scope.
- Rotation does not re-sign old decisions. Losing a key makes approvals anchored with it unverifiable → not sendable (fail-closed); Owner re-approves with the new active key (new request/approval, new draft is not required if the draft is still current and gate still passes — but the approval must be requested pending again; document in implementation runbook).

### 3.6 Anchor tests (see §11)

Positive: approve with valid key → anchor line + head + evidence copy verify; reject/revoke anchored; rotation old approvals still verify under old `key_id`. Negative: no key; wrong key id; key in repo path; mode 0644; tamper amount/decision/`record_sha256`/`mac`; delete tail anchor; delete tail decision record; rewrite decision + event consistently without re-anchoring; delete/alter head or evidence copy; stale `chain_seq`; `prev_anchor` break; unanchored MVP-0 record refused for send; tools/server/gate/store import-scan shows no key read/signing.

---

## 4. Send path state machine (human-triggered CLI only)

### 4.1 Why a CLI and not a tool

- MCP tools remain no-send/no-network (PRD G-4 legacy, ADR-044 D3); an agent session can never trigger a send, a fetch, or a reply.
- `scripts/outreach_send.py` is a **human-only TTY CLI** (Owner operator in `allowed_operators`), one approval per invocation, **no `--all`/batch**, no `--yes`, no env bypass. It is the only code path that calls a mailbox adapter's `send`.
- **No daemon, no cron/loop_runner/automation job** in MVP-1 (explicitly not registered in any schedule). Future automation requires a new ADR.

### 4.2 States (derived from append-only `sends.jsonl`; never stored on the draft)

Per approval/draft, effective send state = last valid `sends.jsonl` row for that `approval_id`:

| State | Meaning | Next allowed |
|:--|:--|:--|
| *(none, approval valid)* ≡ `approved` | anchored approval valid, no send row | human `send` |
| `queued` | preflight passed + human confirmed; `send_queued` row written before any provider call | CLI proceeds to `sending` in same run; crash here → stale after `stale_send_minutes` (10) = `unknown` |
| `sending` | `send_started` row written immediately before `adapter.send()`; provider call in flight | → `sent` \| `failed` \| `unknown` (timeout/crash) |
| `sent` | `send_accepted` with provider `message_id`/`provider_message_id`, `accepted_at` | terminal; idempotency blocks re-send |
| `failed` | `send_failed` (definite pre-accept/provider rejection) with `error_code`, `retryable` | no auto-retry; attempts cap applies (§4.5) |
| `unknown` | `send_started` stale or `send_unknown` after ambiguous provider outcome | blocked until human `resolve` (`sent`/`not-sent` confirmation with note) |
| `resolved_sent` / `resolved_not_sent` | human resolution of `unknown` (`send_resolved`) | `resolved_sent` terminal; `resolved_not_sent` follows attempts cap |

### 4.3 Exact revalidation at send time (preflight, in order; any fail → refusal, no provider call, append `send_refused` event only)

1. **Config & flags:** config readable/valid; `send_enabled == true`; `kill_switch.engaged == false`; `outreach/KILL_SWITCH` absent; operator OS handle in `allowed_operators`; TTY present.
2. **Approval anchor & validity:** keyed anchor verify (§3.4); effective decision `approved`; `approved_by` non-empty and ≠ `requested_by`; approval belongs to this `draft_id`/`campaign_id`/`draft_sha256`; not revoked; not expired (`now − decided_at ≤ approval_max_age_hours`, default 72 ❓proposal); decision record's `record_sha256` and `decision_file_sha256` valid.
3. **Draft & gate:** recompute `draft_sha256(subject, body)` equals approved hash; draft not superseded; campaign not archived; `gate(draft_id)` re-evaluates `pass` under current `gate_version` (gate result recorded in the send row); contact exists; `email_status == "verified"` with `verified_source` + `verified_at`.
4. **Suppression (fail-closed):** `suppressions.json` readable/valid; email exact + domain exact/subdomain re-checked; match → refuse `suppressed`.
5. **Caps (count from `sends.jsonl` `send_accepted` + `send_started` in the current local calendar day in `quiet_hours.tz`):**
   - `per_day_total` (default **10** ❓proposal) — self-test counts.
   - `per_domain_per_day` (default **1** ❓proposal) — by recipient domain hash.
   - `per_approval_attempts` (default **1** ❓proposal) — count of `send_queued` rows for this approval.
   - `soft_bounce_limit` (default **2** ❓proposal) — soft bounces recorded for the contact block further sends pending human review.
6. **Quiet hours:** `quiet_hours.enabled`, `start`/`end` (default 18:00–09:00 `Asia/Bangkok` ❓proposal), `weekdays_only` (default true ❓proposal). Inside quiet window or excluded day → refuse `quiet_hours`. Time = host clock (`zoneinfo`), overridable by `SOLOCORP_OUTREACH_NOW` in tests.
7. **Idempotency/dedupe:** `idempotency_key = sha256(f"{approval_id}:{draft_sha256}:{decision_seq}")` — any existing `sends.jsonl` row for this key in state `sent`/`queued`/`sending`/`unknown` → refuse (`already_sent` / `send_in_progress` / `send_unknown_unresolved`); `failed`/`resolved_not_sent` allowed only while attempts remain (`attempts_exhausted`).
8. **Human confirmation:** print summary — approval id, masked recipient (`store.mask_email`), recipient domain hash, subject, `draft_sha256` prefix, gate verdict/version, date-time, "type `y` to confirm send". Anything else → `cancelled` (no row except optional `send_refused`).

### 4.4 Provider call & recording (exact body only)

1. Append `send_queued` row (with `idempotency_key`, `approval_id`, `draft_id`, `draft_sha256`, `gate_version`, `operator`, `recipient_hash`, `domain_sha256`).
2. Append `send_started`; call `adapter.send(OutboundMessage)` with the **exact subject/body bytes** whose hash was approved (no re-quoting, no added tracking pixel/UTM rewrite). The adapter adds only standard headers (`From`, `To`, `Subject`, `Date`, `Message-ID` generated deterministically from `idempotency_key` + sender domain, plus `In-Reply-To`/`References` never on first contact).
3. On acceptance receipt: append `send_accepted` with `provider_message_id`, `rfc_message_id`, `accepted_at`. On definite error: append `send_failed` (`error_code`, `retryable`). On timeout/ambiguous exception after submission: append `send_unknown` and exit non-zero.
4. **Never auto-retry.** `outreach_send.py resolve <send_id> sent|not-sent --note "..."` requires TTY + operator allowlist, appends `send_resolved` (attempt cap unchanged).
5. Every transition also appends one `events.jsonl` line (`send_queued`, `send_started`, `send_accepted`, `send_failed`, `send_unknown`, `send_resolved`, `send_refused`) with ids/hashes only — never body, never full email (masked/`sha256:` prefix only).

### 4.5 Bounce / unsubscribe handling

- **Hard bounce / provider invalid-recipient** (reported by adapter or a human-recorded bounce): fail-safe **append suppression** immediately (`kind: "email"`, `reason: "hard_bounce"`, `source`, `source_ref`), recorded in event `suppression_added`. Reversible only by human.
- **Soft bounce**: appended to `sends.jsonl` as `bounce_soft` row (or `events.jsonl`); reaching `soft_bounce_limit` blocks further sends to the contact pending human review.
- **Unsubscribe from reply** — see §6.4 (fail-safe immediate suppression, resolved against PRD FR-52 wording; Owner ack required).

---

## 5. Config, secrets, and file additions

### 5.1 `outreach/send-config.json` (runtime, gitignored, human-written; no secrets)

```jsonc
{
  "version": 1,
  "phase2": {
    "send_enabled": false,
    "receive_enabled": false,
    "triage_enabled": false,
    "kill_switch": { "engaged": true, "reason": "", "changed_at": null, "changed_by": null },
    "allowed_operators": ["<os-username>"],
    "owner_opt_in_ref": null,
    "caps": { "per_day_total": 10, "per_domain_per_day": 1,
              "per_approval_attempts": 1, "soft_bounce_limit": 2 },
    "quiet_hours": { "enabled": true, "start": "18:00", "end": "09:00",
                     "tz": "Asia/Bangkok", "weekdays_only": true },
    "approval_max_age_hours": 72,
    "stale_send_minutes": 10
  },
  "gates": {
    "legal_counsel_ref": null,
    "owner_email_source_attestation_ref": null,
    "clean_room_signoff_ref": null,
    "anchor_key_id": null,
    "owner_self_test_send_id": null
  },
  "mailbox": {
    "adapter": "none",              // none | fake | imap_smtp
    "credential_source": "env",     // env | file (secrets live there, never here)
    "from_address": null
  }
}
```

Validation: unknown top-level keys rejected; `send_enabled` etc. must be booleans; `adapter` in enum; missing/invalid → fail-closed for both CLIs. `outreach_send.py kill engage|disengage` only manipulates kill switch (engage allowed always; disengage requires TTY + operator allowlist). The `outreach/KILL_SWITCH` marker file is checked first and cannot be bypassed by config.

### 5.2 Secrets boundary

| Secret | Allowed location | Never |
|:--|:--|:--|
| Approval HMAC key(s) | `~/.config/solocorp/outreach/approval-keys.json` (0600) or env `OUTREACH_APPROVAL_KEY(_ID)` | repo, `outreach/`, events, logs, evidence, error text |
| Mailbox credentials | env (`OUTREACH_SMTP_*`, `OUTREACH_IMAP_*`) or `~/.config/solocorp/outreach/mailbox.env` (0600) | same |
| Config references | path/ref names only in `send-config.json` | secret values |

Loader refuses any `outreach/` data file containing `password`/`secret`/`token` keys (existing FR-08 check extends to new files). Secret scan + `privacy_guard.py` run before any commit.

### 5.3 New runtime files (all gitignored under existing `outreach/*` ignore, except contract docs)

| File | Schema summary | Append-only? |
|:--|:--|:--:|
| `outreach/send-config.json` | §5.1 | human-edited (config) |
| `outreach/KILL_SWITCH` | marker file, content ignored | presence |
| `outreach/approvals/anchors.jsonl` | §3.3 anchor lines | ✅ |
| `outreach/approvals/anchor-head.json` | §3.3 signed head | atomic rewrite by human CLI |
| `outreach/sends.jsonl` | send state rows: `ts, send_id, event, state, approval_id, draft_id, draft_sha256, idempotency_key, attempt, gate_version, operator?, recipient_hash, domain_sha256, provider_message_id?, rfc_message_id?, error_code?, retryable?, note?` | ✅ |
| `outreach/inbox/replies.jsonl` | §6.2 sanitized replies | ✅ |
| `outreach/inbox/sync-state.json` | `{adapter, folder, uidvalidity, last_uid, updated_at, cursor_hash}` | rewrite by fetch CLI |
| `outreach/inbox/triage.jsonl` | §6.3 triage records | ✅ |
| `outreach/proposals/activity-<proposal_id>.json` | §6.5 Sales activity proposal | ✅ |

Events (`events.jsonl`) additions: `send_refused`, `send_queued`, `send_started`, `send_accepted`, `send_failed`, `send_unknown`, `send_resolved`, `reply_imported`, `reply_triaged`, `suppression_proposed` (only when not immediate), `activity_proposed`, `send_self_test_recorded` (or flag on `send_accepted`). Existing enum stays; no body/full email in events. `anchors.jsonl`/`anchor-head.json` are the keyed audit; events remain ids/hashes.

`outreach/README.md` remains the only tracked file under `outreach/` (Phase 2 contract lives here + ADR-045 until implementation adds contract updates). `sales/reply_intents.json` (§6.5) would be a new tracked contract file owned by Sales.

---

## 6. Mailbox adapter & reply ingest/triage

### 6.1 Adapter boundary (`MailboxAdapter`)

Smallest interface (design only — no code in this phase):

```
MailboxAdapter (Protocol)
  name: str
  preflight() -> {ok, detail}            # credential presence + connection test; detail never contains secrets
  send(OutboundMessage) -> SendReceipt   # {accepted: bool, provider_message_id, rfc_message_id, error_code?, retryable?}
  fetch(cursor: str | None, limit: int) -> FetchPage
      # FetchPage: {messages: [raw rfc822 bytes / parsed envelope], next_cursor, uidvalidity}
```

- **Adapters:** `none` (default — every call refuses), `fake` (tests/local; stores sent messages and serves fixture inbox under `SOLOCORP_OUTREACH_MAILBOX_DIR`, no network), `imap_smtp` (live; `imaplib`/`smtplib` with SSL; app password/OAuth token from env/0600 file). Alternative `gmail_api` (OAuth) is deferred until Owner/counsel choose it.
- **Code boundary:** live adapter imports `smtplib`/`imaplib` and is imported only by CLI modules (`outreach_send.py`, `outreach_fetch.py`). `server.py`/`tools.py`/`gate.py`/`store.py` never import it or any socket/network module (AST/import scan test; `sends: false` remains in `outreach_module_info`).
- **Live opt-in only:** live adapter path is never exercised unless `send_enabled`/`receive_enabled` true, all §2.2 gates pass, `SOLOCORP_OUTREACH_LIVE=1` is set for live tests, and the recipient is first the Owner's own address (G6 self-test send recorded, counts toward caps). Network tests are skipped by default and never hit the network in CI.
- **Privacy on the wire:** body bytes unchanged from approved draft; no tracking pixels, no click rewrites, no open tracking; standard headers only. The provider sees recipient/subject/body (privacy wording `CLEAN-ROOM-AND-COMPLIANCE` §2.7 discloses this).
- **Error handling:** adapter errors map to `error_code` enums (`auth_failed`, `connection_failed`, `timeout`, `rejected_recipient`, `invalid_message`); timeout/unknown after submission → `send_unknown`; error text is filtered of credential values before logging.

### 6.2 Reply ingest (`scripts/outreach_fetch.py pull`)

- **Explicit pull only** — human-triggered, requires `receive_enabled`, adapter ≠ none, gates G1/G3/G4/G7, and receive ruling; no background job, no IDLE push, no webhook.
- **Cursor:** `inbox/sync-state.json` holds `folder`, `uidvalidity`, `last_uid`. `UIDVALIDITY` change or unreadable state → refuse `cursor_invalid` (human reset with `--reset-cursor`, TTY confirm); never re-import silently.
- **Read-only IMAP:** `SELECT INBOX` (read-only), `BODY.PEEK[]` so messages stay unread; never delete, never move, never mark seen; attachments ignored — counted only, **bytes never downloaded or stored** (BODYSTRUCTURE check; skip fetching attachment parts when possible; if a single-part message, parse text only).
- **Sanitization:** MIME → plain text; HTML → text (stdlib `html.parser`, scripts/styles dropped); **quoted text stripped** (lines starting with `>` plus best-effort "On … wrote:" / Thai "เมื่อ … เขียน:" blocks); signature blocks trimmed; whitespace collapsed; text capped at 4,000 chars (**truncated flag** if cut). Nothing from reply text is ever executed, interpreted as a command, or fed to a model.
- **Dedupe & immutability:** dedupe by `Message-ID` (if absent, synthesize `sha256:<content-hash>` with `synthetic_id: true`). Existing `message_id` → skipped (`duplicate: true`). `inbox/replies.jsonl` rows are append-only and never edited.

```jsonc
{ "message_id": "<rfc822 id>", "synthetic_id": false,
  "received_at": "2026-12-20T12:00:00+07:00", "fetched_at": "2026-12-20T12:05:00+07:00",
  "from_email": "owner@acme.test", "from_display": "",
  "contact_id": "p-acme-1", "company_id": "c-acme",
  "matched_send_id": "snd-001", "campaign_id": "camp-001", "thread_key": "<root message-id>",
  "in_reply_to": "<id@domain>", "references": ["<id@domain>"],
  "subject": "Re: …", "text": "sanitized plain text ≤4000 chars", "text_sha256": "<64>",
  "raw_sha256": "<64 of original bytes>", "truncated": false, "quoted_stripped": true,
  "attachments_ignored": 0, "src_folder": "INBOX", "src_uid": 123 }
```

- **Thread correlation:** match `In-Reply-To`, then last `References` id against `sends.jsonl` `rfc_message_id`/`provider_message_id`; then (only if exactly one candidate contact) subject-token match. Otherwise keep with `matched_send_id: null`, `contact_id: null` (`unmatched: true`). Never guess a contact when ambiguous.
- **Bounce messages:** sender daemon / `Content-Type: multipart/report` / `Auto-Submitted: auto-replied` detected and stored with `kind: "bounce"|"auto_reply"`; hard bounce appends suppression (fail-safe); auto-reply is classified `other`/`out_of_office` but never auto-responded to.

### 6.3 Triage (`scripts/outreach_triage.py`)

- **Deterministic, no LLM in module.** Versioned rule table `TRIAGE_RULES_VERSION` (module constant, bump-guard test like `gate_version`): keyword/pattern → enum value; precedence: `unsubscribe` > `wrong_person` > `out_of_office` > `not_now` > `objection` > `pricing_question` > `interested` > `info_request` > `other`; empty text → `empty`. No match → `other` with `needs_human_review: true`.
- **Prompt-injection flag:** deterministic markers (e.g. "ignore previous instructions", "system prompt", "you are now", instructions to email/forward/click, encoded/obfuscated instruction blocks) set `prompt_injection_flag: true` and list rule ids (`injection_markers: ["inj-001", …]`) — store rule ids only, not matched text. The flag never changes contact state by itself; it raises review priority and is copied into any proposal.
- **Classification never executes anything**; reply text is data only (ADR-044 D4.5).

```jsonc
{ "ts": "…", "triage_id": "tri-001", "message_id": "<id>",
  "classification": "unsubscribe", "enum_version": "1.0",
  "rules_version": "triage-rules-v1", "confidence": "rule_match",
  "prompt_injection_flag": false, "injection_markers": [],
  "needs_human_review": false, "suppression_ref": null, "suppression_proposed": null,
  "proposal_ref": null }
```

### 6.4 Unsubscribe/bounce suppression — reconciliation (PRD FR-52 vs Legal)

**Conflict:** PRD FR-52 says `unsubscribe`/bounce "proposes suppression; human confirms; never automatic". Legal memo §2.3 says opt-out from any channel → suppress immediately, and taking off requires human approval. Task asks to decide with fail-safe.

**Decision (fail-safe, supersedes FR-52's "propose-only" — Owner ack required):**

- **Deterministic opt-out signal** (rule-matched `unsubscribe` in a human-triggered triage/fetch CLI, or a provider hard bounce) → **append suppression immediately** (`suppressions.json`, restrictive-only: it can only stop contact) with `reason: "unsubscribe_reply" | "hard_bounce"`, `source`, `source_ref` (message id hash). This is applied by the **human-triggered CLI process**, not by an MCP tool or background job; it is reversible only by a human; the triage record and `suppression_added` event record what happened for review.
- **Ambiguous** negative wording (not matching deterministically) → `suppression_proposed` only; human runs `outreach_triage.py suppress <message_id>` (TTY confirm) to append.
- MCP `outreach_add_suppression` keeps its existing restrictive-only capability (agents may add, never remove).
- Rationale: suppression only reduces harm and is reversible only by a human; waiting for confirmation after a clear opt-out would keep contacting someone who asked to stop — the legal fail-safe direction is to stop first.

### 6.5 Shared classification enum — OQ-6 resolution

- **Recommendation: single home = tracked contract file `sales/reply_intents.json`** (Sales-owned, versioned; outreach reads it read-only — same ownership pattern as `sales/signals.json` in ADR-044 D2). This avoids outreach inventing a second list and lets `sales-new`'s `sales_reply_triage` load the same file.
- Content (v1.0): `["unsubscribe","objection","pricing_question","interested","info_request","not_now","wrong_person","out_of_office","other","empty"]` — today's Sales enum (7 values) + Sales memo's gaps `not_now`, `wrong_person`, `out_of_office`. CMO's separate `cmo_reply_triage` categories remain CMO-owned; mapping table (e.g. CMO `opt_out` → `unsubscribe`, `complaint` → `objection` + review flag, `auto_reply` → `out_of_office`) is documented here, not a second outreach enum.
- If the file is missing/invalid → triage CLI refuses to classify (`missing_data`) and writes nothing; never falls back to a hardcoded copy. Drift test: every classification written must exist in `sales/reply_intents.json`; outreach code contains no enum literal list (import scan). `sales-new` must be updated to read the same file before outreach Phase-2 enablement (Owner/CTO follow-up); until then, only `other`/unchanged enum values would match — so updating `sales-new` is listed as an enablement dependency.
- If Sales/CTO instead want outreach to own the enum under `outreach/`, it becomes `outreach/reply_intents.json` (tracked exception) and `sales-new` reads that path; pick one in the PR that creates the file — **do not create both**.

### 6.6 Sales integration — proposals only (never writes `sales/`)

- Triage CLI `propose-activity <message_id>` writes `outreach/proposals/activity-<proposal_id>.json` containing a ready-to-call `sales_log_activity` payload:
  ```jsonc
  { "proposal_id": "actp-001", "message_id": "<id>", "contact_id": "p-acme-1",
    "company_id": "c-acme", "deal_ref": null, "suggested_kind": "email",
    "note": "Reply classified unsubscribe — suppression applied; no further outreach. (message sha256:…1234)",
    "classification": "unsubscribe", "enum_version": "1.0",
    "prompt_injection_flag": false, "human_confirm_required": true, "created_at": "…" }
  ```
- `deal_ref` stays `null` because outreach does not read `sales/pipeline.json` (ADR-044 D2); a human/Sales agent calls Sales MCP `sales_log_activity(deal_id, kind, note)` with the deal they own. The proposal note is bounded (≤500 chars), sanitized, and never includes instructions found in the reply. Outreach never writes `sales/`; no auto-call to Sales MCP.
- **No auto-reply, ever** (FR-54): any response is a brand-new draft through the same gate + approval + send path.

---

## 7. Retention (proposals — Owner + counsel confirm; report-only tooling)

| Data | Proposal | Notes |
|:--|:--|:--|
| Contacts/signals | 12 months from `observed_at` unless refreshed (existing NFR-11) | unchanged |
| Unapproved drafts | 30 days | unchanged |
| `inbox/replies.jsonl`, `inbox/triage.jsonl`, `proposals/` | 12 months from `received_at`/`created_at` | PII minimized; raw bytes not stored |
| `sends.jsonl`, `events.jsonl` | 24 months ❓proposal (ids/hashes; no body) | audit trail |
| `approvals/*` decisions, `anchors.jsonl`, `anchor-head.json`, evidence copies, `suppressions.json` | keep while needed; suppression kept even if contact deleted | minimal record; removal human-only |
| Report tool | extend retention report to list new paths; **never deletes** | same pattern as evidence-retention loop |

---

## 8. Tools & CLI inventory

**MCP tools stay 14 (unchanged, no new send/fetch/triage tools).** `outreach_module_info` adds honest fields: `phase: "MVP-0"` (unchanged until implementation), `sends: false`, `send_cli: true` only in Phase-2 implementation, `anchor: "required_for_send"`.

| CLI (human-only unless noted) | Commands | Trigger requirements |
|:--|:--|:--|
| `scripts/outreach_approve.py` (existing, extended) | `approve|reject|revoke|status|verify` + `verify-anchor` | TTY + typed confirm (existing); valid key required for decisions |
| `scripts/outreach_anchor.py` (new) | `keygen`, `rotate`, `status`, `verify` | TTY; key file outside repo; Owner |
| `scripts/outreach_send.py` (new) | `plan <approval_id>`, `send <approval_id>`, `status <approval_id>`, `resolve <send_id>`, `kill engage|disengage`, `gates` | TTY + typed confirm per message; operator in `allowed_operators`; one approval per call |
| `scripts/outreach_fetch.py` (new) | `pull [--limit N]`, `status`, `reset-cursor` | explicit command; `receive_enabled` + gates; no schedule |
| `scripts/outreach_triage.py` (new) | `run` (new replies), `classify <message_id>`, `suppress <message_id>`, `propose-activity <message_id>`, `list` | local deterministic; `triage_enabled`; suppression append is immediate for deterministic unsubscribe |

No `--yes`, no batch approve/send, no env bypass, no new automation/loop registration in MVP-1.

---

## 9. Decisions requested from Owner/CEO (short list)

| # | Decision | Recommendation |
|:-:|:--|:--|
| 1 | **OQ-2 verified email source** | Owner-attested manual verification only (`verified_source` + `verified_at`; zero paid API). Paid verifier deferred. |
| 2 | **OQ-6 enum home** | `sales/reply_intents.json` (tracked, Sales-owned, read-only to outreach); values v1.0 = 10 above; `sales-new` reads same file before enablement. |
| 3 | **OQ-8 taint list** | Legal/Owner publish explicit excluded handles (authors of `SELLBIRD-ANALYSIS-v0.1` + `integrations/sellbird-thai/**`, plus any session that read Sellbird source) before implementation; per-contributor clean-room sign-off trailer; Lead/implementer/checker non-tainted. |
| 4 | **Suppression fail-safe delta** | Approve immediate append on deterministic unsubscribe/hard bounce (supersedes PRD FR-52 "propose-only") — restrictive-only, reversible only by human. |
| 5 | **Anchor algorithm** | `hmac-sha256-v1`, stdlib; key in 0600 file/env outside repo; CLI-only signing; no grandfathering of MVP-0 approvals. |
| 6 | **Send defaults** (§4.3/§5.1) | caps 10/day total, 1/domain/day, 1 attempt/approval, soft-bounce limit 2; quiet hours 18:00–09:00 Asia/Bangkok weekdays only; approval expiry 72h; `allowed_operators` Owner only. All ❓proposal. |
| 7 | **Mailbox adapter** | Start `imap_smtp` (app password, env/0600 file) after counsel + Owner opt-in + self-test to Owner's own address; Gmail API OAuth deferred. |
| 8 | **Retention** | §7 proposals (replies 12 mo; sends/events 24 mo; anchors/suppressions kept). |

---

## 10. Risks & honest limits

- **Deliverability is still unproven; sending does not equal delivered.** Approval records prove intent; `sent` only means provider accepted. No warmup, no deliverability claim.
- **Local key model:** protects against tampering/deletion without key and against consistent rewrites when anchor head/evidence copy survives; full local rollback by the same OS user is not detectable without external anchoring (optional Central Bus head append follow-up).
- **Provider sees data:** recipient/subject/body leave the machine via Owner's mailbox provider (privacy wording must disclose; counsel gate G1).
- **Rule-based triage/gate false positives/negatives:** classification and gate are deterministic heuristics; human review flag exists; no guarantee of perfect intent detection.
- **One key, one operator:** if the Owner loses key/credentials, sending stops (fail-closed) until rotated — acceptable.
- **No automation:** humans must run each command; volume is intentionally low in MVP-1.

---

## 11. Test plan & acceptance (Phase 2 — proposal for implementation PR)

All tests local; **no network in default test run**; fake mailbox only; live adapter tests behind `SOLOCORP_OUTREACH_LIVE=1` and skipped in CI. Tests are listed positive + negative per rule; implementation target D3 ≥20 tasks table with expected/actual/root-cause.

### 11.1 Anchor (new `tests/test_outreach_anchor.py`)

| # | Case | Expected |
|:-:|:--|:--|
| A1 | approve with valid key (TTY/confirm mocked) | decision + event + anchor line + head + evidence head written; verify passes |
| A2 | reject / revoke | each anchored; chain contiguous |
| A3 | no key file/env | `anchor_key_missing`, decide exits non-zero, **no decision written** |
| A4 | key path inside repo/`outreach/` | `anchor_key_in_repo` |
| A5 | key file mode 0644 | `anchor_key_permissions` |
| A6 | wrong key material / unknown `key_id` | `anchor_invalid` / `anchor_key_unknown` |
| A7 | tamper decision field / `record_sha256` / `mac` | verify fails `anchor_invalid` |
| A8 | delete tail anchor line | head/chain mismatch detected |
| A9 | delete tail decision file (and its event) keeping anchor | `anchor_mismatch` |
| A10 | rewrite decision + event consistently without key | anchor mac mismatch |
| A11 | delete/alter `anchor-head.json` or evidence head | verify fails `anchor_head_missing`/`mismatch` |
| A12 | rotate key k1→k2; old approval verifies under k1, new signs k2 | pass; key reuse with different material → `anchor_key_conflict` |
| A13 | unanchored MVP-0 approved record at send preflight | `approval_unanchored`, send refused |
| A14 | AST/import guard | `tools.py`/`server.py`/`gate.py`/`store.py` do not import `anchor`/`hmac`, do not read key env/file; no signing path in MCP |

### 11.2 Send path (`tests/test_outreach_send.py`, fake adapter)

| # | Case | Expected |
|:-:|:--|:--|
| S1 | valid approval, flags on, all gates, TTY confirm | `send_queued→send_started→send_accepted` rows; fake adapter got exact subject/body matching hash; events appended |
| S2 | config missing / `send_enabled: false` | `send_disabled`; no row; no adapter call |
| S3 | `KILL_SWITCH` file present / config engaged / unreadable | `kill_switch_engaged`; engage works even when JSON broken |
| S4 | operator not in allowlist | `operator_not_allowed` |
| S5 | non-TTY / declined confirm | `human_required` / `cancelled`; no send |
| S6 | approval revoked / rejected / pending / expired | refused (`approval_invalid`/`expired`) |
| S7 | draft hash mismatch / superseded / campaign archived | `hash_mismatch`/`draft_superseded`/`campaign_archived` |
| S8 | gate re-run blocked (e.g. banned phrase injected) | `gate_failed` |
| S9 | suppressed after approval (email exact; domain; subdomain) | `suppressed`; fake adapter not called |
| S10 | suppression file missing/invalid | `missing_data`/`invalid_data` (fail-closed) |
| S11 | email_status not verified | `email_not_verified` |
| S12 | per-day total cap reached (incl. self-test) | `cap_day_total` |
| S13 | per-domain cap reached on next calendar day | allowed; same day refused |
| S14 | quiet hours inside window / weekend | `quiet_hours`; outside → allowed (clock via `SOLOCORP_OUTREACH_NOW`) |
| S15 | idempotency: second send same approval | `already_sent` (after sent), `send_in_progress` (queued), `send_unknown_unresolved` (unknown) |
| S16 | adapter definite failure | `send_failed` row; no auto-retry; attempts cap refuses second |
| S17 | adapter timeout after submit | `send_unknown`, exit non-zero; `resolve not-sent`/`sent` appends `send_resolved`; sent→terminal |
| S18 | stale `send_started` (>10 min) | derived `unknown`; send refused |
| S19 | crash between queued and started | derived `queued` stale → unknown path; no duplicate |
| S20 | hard bounce recorded / soft bounce limit | suppression appended / subsequent sends blocked |
| S21 | body/subject in `sends.jsonl`/events? | never present; email only masked/hash; secret scan 0 |

### 11.3 Mailbox adapter & credentials (`tests/test_outreach_mailbox.py`)

| # | Case | Expected |
|:-:|:--|:--|
| M1 | `fake` adapter send/fetch round-trip | receipts + fixture replies; no socket created (monkeypatched `socket.socket` raises) |
| M2 | `adapter: "none"` | `adapter_disabled` |
| M3 | MCP module import graph | no `smtplib`/`imaplib`/`socket`/`urllib` import reachable from `server.py`/`tools.py` |
| M4 | credential missing | `auth_failed`/`mailbox_credentials_missing`; error text contains no secret values |
| M5 | secret scan of events/sends/evidence/errors | 0 findings |
| M6 | live adapter tests | skipped unless `SOLOCORP_OUTREACH_LIVE=1`; first live send to Owner address only |

### 11.4 Reply ingest & triage (`tests/test_outreach_fetch.py`, `test_outreach_triage.py`)

| # | Case | Expected |
|:-:|:--|:--|
| R1 | fetch new replies (fake IMAP fixtures) | replies stored append-only; `sync-state` cursor advances; dedupe on re-pull |
| R2 | `receive_enabled: false` / gates missing | refused before any adapter call |
| R3 | HTML mail, quoted history, signature | text stripped/sanitized; original bytes not stored; `raw_sha256` only |
| R4 | attachment present | ignored, count only; no attachment bytes stored |
| R5 | thread correlation via `In-Reply-To` / `References` | matches `sends.jsonl` `rfc_message_id`; ambiguous → `matched_send_id: null` |
| R6 | dedupe by Message-ID; missing Message-ID | skip duplicate; synthesize id flagged `synthetic_id` |
| R7 | `UIDVALIDITY` change / bad cursor | `cursor_invalid`; no import until human reset |
| R8 | classification for each enum value | deterministic rule maps; no hardcoded enum; loaded from `sales/reply_intents.json` |
| R9 | enum file missing/invalid | triage refuses `missing_data`; nothing classified/guessed |
| R10 | injection text ("ignore previous instructions…") | `prompt_injection_flag: true`, markers are ids only; no action taken |
| R11 | deterministic `unsubscribe` / hard bounce | **immediate** suppression append + event; reversible only by human |
| R12 | ambiguous negative reply | `suppression_proposed` only; `suppress` CLI (TTY) appends |
| R13 | activity proposal | file contains valid `sales_log_activity` payload; no write to `sales/` (fs snapshot unchanged); `deal_ref: null`; injection text not echoed as instruction |
| R14 | auto-reply guard | code scan: no send call path exists in fetch/triage modules |
| R15 | Thai text corpus | sanitization/classification rules handle Thai without mangling (NFKC test) |

### 11.5 Acceptance gates for Phase 2 (P2-A1…A8)

- **P2-A1:** All anchor/send/triage tests above pass (positive + negative per rule); CI invocation unchanged (`python -m pytest tests/ central_bus/tests/ ...`).
- **P2-A2:** D2 (real run output + exit code) and D3 (≥20-task table with expected/actual/root cause) for the send path; maker ≠ checker; evidence under `bus/evidence/outreach/`.
- **P2-A3:** G1 counsel sign-off artifact + G2–G7 gate references present; `outreach_send.py gates` shows all ✅ only when truly present.
- **P2-A4:** Secret scan + `privacy_guard.py` 0 findings over new runtime files, events, evidence; `git check-ignore` shows every new runtime file ignored.
- **P2-A5:** Zero network in default test run (socket-blocked test); live send tested only to Owner's own address first, recorded in `sends.jsonl` + evidence.
- **P2-A6:** Tool list unchanged 14; `outreach_module_info` still `sends: false` for MCP; no send/approve/fetch tool.
- **P2-A7:** `sales-new` reads canonical `sales/reply_intents.json` (or chosen home) — verified before enablement; no second enum list in outreach.
- **P2-A8:** Kill switch drill: `touch outreach/KILL_SWITCH` stops send immediately (test); disengage requires TTY + owner; emergency drill recorded.

---

*Architect draft — Phase 2 docs only. No code, config, or commit in this PR.*
