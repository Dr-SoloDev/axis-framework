# CTO-MCP standalone — Owner decisions + repo name candidates (2026-12-23)

## Owner decisions (2026-12-23)
| Item | Decision |
|:--|:--|
| License | **MIT** (confirmed) |
| Visibility | **private first** — make public when ready |
| Languages | **English primary + ไทย + 中文** — 3-way language switcher on the repo front page (README) |

## Repo name — candidates proposed by CEO (all verified 404 in org + no exact-name collision on GitHub search)

| # | Name | Rationale | Churn if chosen |
|:-:|:--|:--|:--|
| **1** | **`cto-mcp`** *(recommended)* | matches package (`cto-mcp`), server name `MCPServer("cto-mcp")`, tool prefix / config example; shortest, obvious search hit for "CTO MCP" | none |
| 2 | `cto-workflow-mcp` | says what it is (workflow, not another coder): handoff → evidence → gate; discoverable for "workflow MCP" | rename README title + repo link only (package can stay `cto-mcp`) |
| 3 | `cto-gate` | short brandable; emphasizes the gate/veto ("no evidence, no deploy") | pyproject name could stay cto-mcp; repo title differs slightly |
| — | `axis-cto-mcp` (reserve) | AXIS brand-linked; less obvious for outside users | — |
| — | `evidence-gate-mcp` (reserve) | descriptive of evidence+gate core | — |

GitHub check (gh api repos/Dr-SoloDev/<name> → 404 = free; gh search repos → no exact match):
`cto-mcp`, `cto-workflow-mcp`, `cto-gate`, `handoff-gate`, `axis-cto-mcp`, `evidence-gate-mcp` — all free.

⚠️ GitHub README has no native language switcher for a repo front page; the
standard is a language bar at the top of each README file linking the variants
(`README.md`, `README.th.md`, `README.zh.md`). Implemented.

## Implemented now
- `cto-mcp/README.md` — top bar `**English** · [ไทย](README.th.md) · [中文](README.zh.md)`
- `cto-mcp/README.th.md` — Thai translation (same structure, same top switcher)
- `cto-mcp/README.zh.md` — Simplified Chinese translation (same structure, same top switcher)

## Still pending
- Owner picks final repo name (recommendation: `cto-mcp`) → create **private** GitHub repo from staged branch `feat/cto-mcp-standalone` → later flip to public
- Baseline head-drift restart decision (A/B) still open
