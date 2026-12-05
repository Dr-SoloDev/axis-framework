# Sales data

Copy the examples to `pipeline.json` and `targets.json`, then add real deals.

- `pipeline.json` — `{"deals": [{"deal_id", "account", "stage", "amount_usd", "owner", "next_step", "email_status", "updated_at"}]}`
- `targets.json` — `{"monthly_target_usd": 0}`
- `signals.json` — optional buying signals consumed by `sales_signals`
- `activities.jsonl` — append-only activity log

Allowed stages: `lead`, `qualified`, `proposal`, `negotiation`, `won`, `lost`.
Example: `{"deal_id": "d-001", "account": "Acme", "stage": "lead", "amount_usd": 0, "email_status": "unknown"}`
Empty `deals` is valid and returns zero, never invented deals.
