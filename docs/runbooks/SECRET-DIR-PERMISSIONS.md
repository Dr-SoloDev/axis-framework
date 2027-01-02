# Secret Directory Permissions (`secret/**`)

> **Status:** gap found by audit **2027-01-02** · closed **2027-01-02** (config change, not committed yet)
> **Owner of the file:** Architect (system/config) · precedence proof still owned by Wave 4

## What was found

`secret/` holds this installation's admin key (`secret/admin.key`, mode 0600,
gitignored via `/secret/` in `.gitignore`). The permission model in
`opencode.jsonc` had **no rule matching `secret/**`**, so a read fell through to
the global `read * → allow` — every agent could read the admin key with the
read tool.

## What was changed

`opencode.jsonc` now carries, in **20 scopes**:

```jsonc
{ "action": "read", "resource": "secret/**", "effect": "deny" }
```

| Scope group | Count | Why |
|:--|:--|:--|
| Global `permissions` | 1 | Default for every agent |
| Agent blocks that already had `legal_vault/**` deny | 15 | Same protected-folder pattern; keeps the deny explicit per block |
| Control blocks with `read * → allow` (axis-ceo, ceo-turbo, coo-kit, architect-songsak) | 4 | **Required:** agent rules are appended after global rules and the last match wins, so a global deny alone loses to an agent-level `read *` allow |

In every scope the deny sits **after** the matching allow, so last-match-wins
actually resolves to deny.

## Who is (not) affected

No agent, skill or profile reads `secret/**` with the read tool by design.
The runtime reads `secret/admin.key` through Python (`solocorp_secrets.py`,
`central_bus/main.py`, `axis_mcp/auth.py`) at process level, which is not
governed by the read permission. Nothing legitimate was blocked.

## How to verify

```bash
grep -c 'secret/\*\*' opencode.jsonc            # 20 scopes
python3 scripts/validate-opencode-config.py     # exit 0
```

Open a new session afterwards — permissions are snapshotted per session.

## Known limits (not covered by this change)

- `.opencode/agents/{cto,axis-ceo,architect-songsak}.md` frontmatter each
  still declares `read * → allow`. If frontmatter rules resolve after the
  jsonc agent rules, they can override this deny — that precedence is exactly
  what Wave 4 owns proving. Do not claim `secret/**` is sealed until then.
- This is a `read` rule only. A `shell` command such as `cat secret/admin.key`
  is still allowed by the shell `* → allow` policy; that is a different layer
  and a different decision.
