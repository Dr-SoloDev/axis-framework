# CTO-MCP standalone GitHub repo created — `Dr-SoloDev/cto-workflow-mcp` (2026-12-23)

**Owner chose:** `cto-workflow-mcp` · License **MIT** · **private first** (public when ready) · EN/TH/ZH README switcher
**Created:** 2026-12-23 (CEO action after Owner choice) · **Status:** private repo live, main pushed

## Repo
- URL: https://github.com/Dr-SoloDev/cto-workflow-mcp
- `private=true` · `default_branch=main` · `license=MIT` (GitHub detected from LICENSE) · topics: agent, cto, evidence, gate, handoff, mcp, workflow
- Head: `45a1fd3` (same tree as staged branch `feat/cto-mcp-standalone` @ axis-framework)
- Push: `git push https://github.com/Dr-SoloDev/cto-workflow-mcp.git feat/cto-mcp-standalone:main`

## Root contents (gh api contents)
```
.gitignore
LICENSE
README.md
README.th.md
README.zh.md
RUNBOOK.md
cto.config.example.json
cto_mcp/
evals/
pyproject.toml
tests/
```

## Renames done for the chosen name (commit `5f62934` on axis-framework + re-split)
| Item | Before | After |
|:--|:--|:--|
| README H1 (EN/TH/ZH) | `cto-mcp — …` | `cto-workflow-mcp — …` |
| `pyproject.toml` project name | `cto-mcp` | `cto-workflow-mcp` |
| console scripts | `cto-mcp` | `cto-workflow-mcp` + `cto-mcp` alias kept |
| `MCPServer(...)` name | `cto-mcp` | `cto-workflow-mcp` |
| `LICENSE` | (missing) | MIT — `Copyright (c) 2026 SoloCorp Organization (Dr-SoloDev)` (copied from repo) |
| `docs/plans/CTO-MCP-STANDALONE-v0.1.md` §14 | questions | Owner answers recorded (name/license/private-first/3 languages) |

Not renamed (kept for compatibility): import package `cto_mcp`, config schema
`cto-mcp.config/1`, storage dir `.cto-mcp`, the axis-framework `opencode.jsonc`
MCP key `cto-mcp` (still wired to the workflow server).

## Verification after rename (before repo push)
```
$ cd cto-mcp && python -m pytest tests -q -o addopts=""
27 passed in 2.26s
$ python evals/smoke_stdio.py
ledger rows: 13 ok: True
SMOKE PASS exit 0
```

## Next
- Owner flips repo to public when ready (`gh repo edit Dr-SoloDev/cto-workflow-mcp --visibility public --accept-visibility-change-consequences`)
- Baseline head-drift decision (A/B) still open
