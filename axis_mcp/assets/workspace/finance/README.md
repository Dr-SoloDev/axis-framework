# Finance data

Copy `budget.example.json` → `budget.json` and `expenses.example.jsonl` →
`expenses.jsonl`, then replace the zero values with real numbers.

- `budget.json` — `cash_balance_usd`, `departments.<dept>.monthly_usd`, `llm.daily_usd`
- `expenses.jsonl` — one JSON object per line: `dept`, `amount_usd`, `ts`, `category`
- `subscriptions.json` — optional recurring vendors: `{"subscriptions": [...]}`

Example: `{"cash_balance_usd": 0, "departments": {"cfo": {"monthly_usd": 0}}, "llm": {"daily_usd": 1.0}}`
A zero budget is valid and reported as `no_budget`; it is never guessed.
