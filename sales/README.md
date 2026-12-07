# sales/ — Sales data contract (D2)

Source of truth for pipeline numbers. Tools read **only** these files; a
missing or invalid file is `missing_data` / `invalid_data`, never a guess.

| File | Tracked? | Purpose |
|:--|:--:|:--|
| `pipeline.json` | ✅ git | deals: id, account, stage, amount, owner, next step, email_status, updated_at |
| `signals.json` | ✅ git | the signal catalog the Owner/CMO confirms (+ observations) |
| `suppressions.json` | ✅ git, optional | do-not-contact emails/domains the pre-send gate must block |
| `targets.json` | ✅ git | monthly target (0 until the Owner sets it) |
| `activities.jsonl` | ❌ gitignored | append-only activity log |

## pipeline.json

```jsonc
{ "deals": [
  { "deal_id": "D-001", "account": "Acme", "stage": "proposal",
    "amount_usd": 2000, "owner": "sales",
    "next_step": "send revised quote", "updated_at": "2026-11-30T12:00:00+00:00" }
] }
```

Stages: `lead` · `qualified` · `proposal` · `negotiation` · `won` · `lost`.
Weights: 0.1 · 0.25 · 0.5 · 0.75 · 1 · 0.

`email_status`: `verified` · `risky` · `guess` · `invalid` · `unknown` (default `unknown`).
`sales_pre_send_check` only passes when the address is `verified`; it never sends.

## activities.jsonl

One object per line (append-only, never edit history):

```json
{"ts":"2026-11-30T12:00:00+00:00","deal_id":"D-001","kind":"call","note":"..."}
```

`kind`: `note` · `call` · `email` · `meeting` · `proposal`.

## signals.json (schema v2)

Each row is a catalog entry and may carry the observation that supports it:

```jsonc
{ "signals": [
  { "id": "no-online-booking", "name": "No online booking",
    "description": "…", "confirmed": true,
    "code": "NO_ONLINE_BOOKING",          // optional, UPPER_SNAKE_CASE
    "value_text": "phone only",           // optional
    "value_num": null,                    // optional number
    "observed_at": "2026-12-07T10:00:00+00:00",  // optional ISO-8601
    "source_url": "https://example.test/"        // optional http(s)
  } ] }
```

`sales_signals` validates every row and reports the invalid ones with their
problems; it never writes. Old rows (`id`, `name`, `description`, `confirmed`)
stay valid.

## suppressions.json (optional)

```json
{ "emails": ["owner@example.test"], "domains": ["example.test"] }
```

`sales_pre_send_check` blocks when the deal's `email` (pipeline.json) matches an
address, or its domain matches (or is a subdomain of) a listed domain.
No file = nothing to match (the check says so, it does not pretend to have checked).

## sales_pre_send_check

Block: unverified email · empty subject/body · multi-line subject · subject > 80
chars · body > 1200 chars · DNC match · unfilled merge tags (`{{x}}` or `{x}`) ·
banned phrases · more than 1 link · no opt-out wording.
Warn: body > 220 words · invisible characters (stripped before checking) ·
exclamation marks. It is advisory: AXIS never sends email.
