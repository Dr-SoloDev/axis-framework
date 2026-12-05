# Marketing data

Copy `brand.example.json` → `brand.json` and `metrics.example.json` →
`metrics.json`, then fill the Owner's real positioning and channel numbers.

- `brand.json` — `name`, `positioning`, `value_props[]`, `voice.attributes[]`, `voice.avoid[]`, `links[]`
- `metrics.json` — `{"channels": [{"name", "reach", "engagement", "leads", "spend_usd", "revenue_usd"}]}`
- `experiments.jsonl` — optional append-only experiment log

Example: `{"name": "My business", "positioning": "", "value_props": [], "voice": {"attributes": [], "avoid": []}, "links": []}`
Empty values are reported as "not configured"; they are not invented.
