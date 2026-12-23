# CTO-MCP — standalone repo staging (2026-12-23)

**Stage:** extraction-ready branch (no new GitHub repo, no publish — gated on Owner: name / license / visibility)

## Branch
- `feat/cto-mcp-standalone` @ `415eb32fcc2f0c4d672973c57d242841786a9231` — pushed `origin/feat/cto-mcp-standalone`
- created with `git subtree split -P cto-mcp -b feat/cto-mcp-standalone` (history preserved)

### History (oldest → newest)
- 1fb9427 feat(cto-mcp): P1 scaffold — standalone CTO workflow MCP server (9 tools, hash-chained ledger, 27 tests + stdio smoke PASS)
- d612b16 feat(cto-mcp): 20-task A/B benchmark (bare model vs cto-workflow) + D3 eval table
- 4ba9d11 feat(cto-mcp): D4 independent replay PASS + hard/blind task sets + opencode binary fix
- 415eb32 chore(cto-mcp): add standalone .gitignore (caches, evidence storage, build)

### Tree at root (45 files, no `cto-mcp/` prefix)
```
.gitignore
README.md
RUNBOOK.md
cto.config.example.json
cto_mcp
evals
pyproject.toml
tests
```

## Verification on the standalone branch (clean worktree detached at 415eb32, repo .venv)
```
$ git worktree add --detach /tmp/cto-mcp-standalone-wt feat/cto-mcp-standalone
$ cd /tmp/cto-mcp-standalone-wt && export PYTHONPATH=$PWD
$ python -m pytest tests -q -o addopts=""
........................... [100%]
27 passed in 2.04s
$ python evals/smoke_stdio.py
ledger rows: 13 ok: True
SMOKE PASS exit 0
$ python evals/run_benchmark.py --no-bare --task-set easy --out-dir /tmp/cto-mcp-standalone-replay
cto_workflow: defect_catch_rate 1.0 · evidence_completeness 1.0
```

## Contents ready
- \`pyproject.toml\` (name \`cto-mcp\`, deps \`mcp>=2.3.0\`, script \`cto-mcp = cto_mcp.server:main\`)
- \`README.md\` · \`RUNBOOK.md\` · \`cto.config.example.json\` · \`.gitignore\`
- \`cto_mcp/\` (9 tools, ledger, prompts) · \`tests/\` · \`evals/\` (tasks, harness, D3/D4 docs, results)

## Pending Owner (blocking only publish/final naming)
1. Repo name: `cto-mcp` (branch uses that) vs `axis-cto-mcp` — rename before creating repo if different.
2. License: pyproject currently has MIT text placeholder (inherited from source repo) — Owner confirm.
3. Visibility: public GitHub vs private first.
4. Persona language: English default (+ Thai variant?).

## Publish steps once Owner decides (not run)
```bash
# option A: new repo from the staged branch
gh repo create <org>/<name> --<public|private> --source=/tmp/cto-mcp-standalone-wt --push   # or: git push <new-remote> feat/cto-mcp-standalone:main
# option B: subtree merge back to keep syncing (git subtree push --prefix cto-mcp <remote> main)
```
