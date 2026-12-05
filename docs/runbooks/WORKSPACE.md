# Workspace — department data

The department MCPs read files from one local workspace. On an installed app the
default is:

```
<data root>/workspace/
```

Resolution order:

1. `SOLOCORP_WORKSPACE` (explicit workspace)
2. `SOLOCORP_DATA_DIR` (explicit data root → `<data>/workspace`)
3. source checkout root (dev default when no data env is set)
4. XDG data home (`~/.local/share/solocorp`) → `<data>/workspace`

An explicit env var always beats auto-detection. `solocorp workspace init`
prints a warning when it would use the source checkout as the workspace while
run from inside the repo.

## Init

```bash
solocorp workspace init
```

Copies the package examples into the active workspace:

| Template | Workspace file |
|:--|:--|
| `finance/budget.example.json` | `finance/budget.json` |
| `finance/expenses.example.jsonl` | `finance/expenses.jsonl` |
| `sales/pipeline.example.json` | `sales/pipeline.json` |
| `sales/targets.example.json` | `sales/targets.json` |
| `marketing/brand.example.json` | `marketing/brand.json` |
| `marketing/metrics.example.json` | `marketing/metrics.json` |
| `web3/config.example.json` | `web3/config.json` |
| `web3/accounts.example.json` | `web3/accounts.json` |
| `legal_vault/LEGAL.example.md` | `legal_vault/LEGAL.md` |

It also copies the per-folder `README.md`. Existing files are **never**
overwritten by default; use `--force` only when you accept the warning and want
the example values back.

Exit code: `0` success, `2` when the workspace cannot be written.

## Fill each department

### Finance

- `budget.json` — `cash_balance_usd`, `departments.<dept>.monthly_usd`,
  `llm.daily_usd`
- `expenses.jsonl` — one JSON object per line: `dept`, `amount_usd`, `ts`,
  `category`
- `subscriptions.json` — optional recurring vendors

A zero budget is valid; the CFO reports `no_budget`, never an invented number.
A missing token ledger is optional for budget answers; `cfo_llm_cost` is the
only tool that requires it.

Example: `{"cash_balance_usd": 0, "departments": {"cfo": {"monthly_usd": 0}}, "llm": {"daily_usd": 1.0}}`

### Sales

- `pipeline.json` — `{"deals": [...]}` with `deal_id`, `stage`, `amount_usd`,
  `account`, `owner`, `next_step`, `email_status`
- `targets.json` — `{"monthly_target_usd": 0}`
- `signals.json` / `activities.jsonl` — optional

Allowed stages: `lead`, `qualified`, `proposal`, `negotiation`, `won`, `lost`.

### Marketing

- `brand.json` — `name`, `positioning`, `value_props[]`, `voice.attributes[]`,
  `voice.avoid[]`, `links[]`
- `metrics.json` — `{"channels": [...]}` with `name`, `reach`, `engagement`,
  `leads`, `spend_usd`, `revenue_usd`
- `experiments.jsonl` — optional

Empty positioning is reported as “not configured”.

### Web3

- `config.json` — `chains` (`evm`/`base58`, optional `chain_id`) and
  `spender_allowlist[]`
- `accounts.json` — public addresses only
- `approvals.json` / `protocols.json` — optional review inputs

Never put a private key or seed phrase in this folder.

### Legal

`legal_vault/LEGAL.md` is a review-request template. The Legal MCP writes new
requests under `legal_vault/reviews/`; every output still requires a human
reviewer.

## Environment

| Variable | Meaning |
|:--|:--|
| `SOLOCORP_WORKSPACE` | Explicit workspace directory (highest priority) |
| `SOLOCORP_DATA_DIR` | Data root; workspace defaults to `<data>/workspace` |
| `SOLOCORP_FINANCE_DIR` / `SOLOCORP_SALES_DIR` / `SOLOCORP_MARKETING_DIR` / `SOLOCORP_WEB3_DIR` | Per-department override |

`solocorp workspace init` is safe to run again; it only creates what is missing.
