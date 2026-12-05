# Web3 review data

Copy `config.example.json` → `config.json` and `accounts.example.json` →
`accounts.json`. Never put a private key or seed phrase in this folder.

- `config.json` — `chains` (`evm`/`base58`, optional `chain_id`), `spender_allowlist[]`
- `accounts.json` — public addresses only (`{"accounts": [...]}`)
- `approvals.json` — approvals exported by a human for review
- `protocols.json` — protocol facts confirmed by a human
- `reviews.jsonl` — append-only review log written by the MCP

Example: `{"chains": {"ethereum": {"chain_id": 1, "format": "evm"}}, "spender_allowlist": []}`
This workspace is advisory only; the MCP never signs, broadcasts or moves funds.
