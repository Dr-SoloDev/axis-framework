# axis-sellbird-thai

AXIS extension for [Sellbird](https://github.com/ethanplusai/sellbird) (AGPL-3.0).
It registers:

- **send rule `axis_thai.claims`** — cancels an outgoing email with a hard Thai
  compliance finding (health/guarantee claims, unfilled placeholders, invisible
  characters, possible secrets, over-long subject). It never lets an email
  through that Sellbird's own checks stopped.
- **CLI `sellbird thai-check <text-or-file> [--all]`** — the same checks by hand.
- **dashboard routes** (behind the dashboard sign-in):
  - `GET /api/axis-thai/rules` — the rule catalog (no user data)
  - `POST /api/axis-thai/check` `{"subject","body"}` — findings + blocking codes

## Install (into Sellbird's venv)

```bash
~/.opencode/sellbird/.venv/bin/pip install -e integrations/sellbird-thai
~/.opencode/sellbird/.venv/bin/sellbird thai-check "ครีมนี้รักษาโรคหายขาด"
```

## License

AGPL-3.0-only, matching Sellbird. This package is separate from the MIT
SoloCorp core and is not part of it. See `docs/plans/SELLBIRD-THAI-EXTENSION-v0.1.md`
for the license review and the boundaries.
