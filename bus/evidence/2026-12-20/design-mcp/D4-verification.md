# D4 — Independent verification of Design MCP runbook

> **Checker:** Reality Checker (independent checker — maker ≠ checker, `rules/06-certification.md`)
> **Delegation:** CEO, 2026-12-20 · **Run timestamp (UTC):** 2026-12-20T15:31:29Z
> **Commit checked:** `0e3104a` on `feat/design-mcp` (base `origin/main` @ `a1a9d19`)
> **Runbook:** `docs/runbooks/DESIGN-MCP.md` (read-only — maker file not edited)
> **Environment:** clean clone of the branch at `/tmp/opencode/design-mcp-check-XWURp5`
> (`git clone -q -b feat/design-mcp /tmp/opencode/design-mcp …`), no `.venv` in the clone,
> Python 3.12.3 from `/data/projects/Lab-solocorp-os2.4/.venv/bin/python`, `PYTHONPATH=.`.
> Runs were executed in the clone so the maker's worktree / evidence files were not overwritten.

## 1. Commands run — actual results

`PY=/data/projects/Lab-solocorp-os2.4/.venv/bin/python` · `export PYTHONPATH=.` · cwd = clone root.

| # | Runbook step | Command | Actual output (summary) | Exit |
|:-:|:--|:--|:--|:--:|
| 1 | §3.1 unit tests | `$PY -m pytest tests/test_design_mcp.py --no-cov -q -p no:cacheprovider` | `36 passed in 1.72s` | **0** |
| 2 | §3.2 D2 harness | `$PY scripts/verify-design.py` | `19/19 checks passed` · `result: PASS` · evidence written in clone (`D2-eval.{json,log}`); 19 check names + ok flags identical to committed `D2-eval.json` | **0** |
| 3 | §3.3 D3 replay | `$PY scripts/d3_design_eval.py --verify-against bus/evidence/2026-12-20/design-mcp/D3-eval.json` | `VERIFY PASSED — 29 cases reproduced with the same verdicts and identical hashes (3 files; harness excluded).` | **0** |
| 4 | §3.4 fresh D3 | `$PY scripts/d3_design_eval.py` | `cases=29 pass=29 fail=0 · 1.7s` · `evidence: not written` · `result: PASS` · 12 new untracked `.md` files, all under `central_bus/design/` | **0** |
| 5a | §3.5a mutate (no force) | `$PY scripts/d3_design_eval.py --mutate` | `refusing to overwrite bus/evidence/2026-12-20/design-mcp/D3-mutation.json — use --force` | **1** |
| 5b | §3.5b mutate (force) | `$PY scripts/d3_design_eval.py --mutate --force` | `mutations=7 ok=7 restored=True` · `result: PASS`; source sha256 restored to `c4b681b9…053a` | **0** |
| 5c | §3 restore | `git checkout -- bus/evidence/2026-12-20/design-mcp/D3-mutation.json` (in clone) | restored | **0** |
| 6a | §4 snippet — literal | `PYTHONPATH=. .venv/bin/python3 - <<'PY' …` | `/bin/bash: .venv/bin/python3: No such file or directory` | **127** |
| 6b | §4 snippet — adapted per §2 | same snippet with `/data/projects/Lab-solocorp-os2.4/.venv/bin/python3` as interpreter and subprocess command | `ok 6 True` | **0** |

**Runbook expected vs actual:** steps 1–5b all matched the expected table in `docs/runbooks/DESIGN-MCP.md` §3 exactly (including the two different exit codes for `--mutate` and `--mutate --force`). Step 6a fails literally in a worktree without `.venv`; §2 of the same runbook documents the fix (use the main repo `.venv` path), and step 6b with that path gives `ok 6 True` — see Finding F2 below.

## 2. Extra independent checks (beyond the runbook)

| Check | Command / method | Result |
|:--|:--|:--|
| Source hashes match D3 evidence | `sha256sum axis_mcp/departments/design_mcp.py scripts/d3_design_eval.py scripts/verify-design.py tests/test_design_mcp.py` | all 4 match `D3-design-mcp.md` §2 and `D3-eval.json` `product_sha256` |
| Artifact hashes on disk match D3 evidence | re-hash every artifact payload `path`+`sha256` in `D3-eval.json` | 12 checked, 0 bad |
| Symlink escape — write | temp design root with `briefs/` symlinked outside → `design_create_brief` over stdio | `error: invalid_path`, `review_required: true`, 0 files written outside |
| Symlink escape — read | artifact file symlinked outside root → `design_handoff_pack` | `error: missing_artifact`, `review_required: true` |
| All output flags | inspect all 13 D2 payloads | `review_required: true` on 13/13 (incl. errors); no payload has `approved: true`; handoff `published: false` |
| Scope vs `origin/main` | `git diff --name-only origin/main..HEAD` | 25 files; **0** under `config/`, `opencode.jsonc`, `profiles/`, `docs/STATUS.md` |
| Not pushed | `git branch -r --list '*design*'` in main repo | only `origin/docs/design-spec-v1`; no `origin/feat/design-mcp` |

## 3. Sign-off (§10 of `docs/runbooks/DESIGN-MCP.md`)

| Field | Value |
|:--|:--|
| Verifier | Reality Checker — independent checker (maker ≠ checker) |
| Commit ที่ตรวจ | `0e3104a` (`feat/design-mcp`, base `origin/main` `a1a9d19`) |
| คำสั่งที่รัน + exit code | pytest **0** (36 passed) · verify-design.py **0** (19/19) · d3 `--verify-against` **0** (29 reproduced) · d3 plain **0** (29/29) · `--mutate` **1** (refusal) · `--mutate --force` **0** (7/7, restored=True) · §4 adapted **0** (`ok 6 True`); see §1 |
| §4 snippet | Literal snippet **exit 127** in worktree (no `.venv`); adapted with main-repo venv per §2 → `ok 6 True`, exit **0** |
| Restore | All runs in clean clone `/tmp/opencode/design-mcp-check-XWURp5`; mutation `restored=True` + `git checkout -- D3-mutation.json`; maker worktree `git status --short` empty before this checker's files |
| Findings | 5 LOW documentation findings (F1–F5, `CHECKER-REPORT-design-mcp.md`); no functional/safety defect found |
| Verdict | **PASS (D4)** — runbook reproduces all recorded numbers from a clean environment; findings are documentation-only |

**Timestamp:** 2026-12-20T15:31:29Z
**Checker:** Reality Checker (independent) — evidence in `bus/evidence/2026-12-20/design-mcp/`
