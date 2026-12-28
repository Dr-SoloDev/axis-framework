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

---

## 4. Re-verify addendum — maker commit `93df11a` (F1–F6 closure)

> **Checker:** Reality Checker (independent, ≠ maker) · **Timestamp (UTC):** 2026-12-20T15:36:42Z
> **Commit re-verified:** `93df11a` on `feat/design-mcp` (previous verified: `0e3104a` / checker commit `d35bcae`)
> **Environment:** fresh clean clone `/tmp/opencode/design-mcp-recheck-*` (branch `feat/design-mcp`, HEAD `93df11a`, **no `.venv`**), `PYTHONPATH=.`, Python 3.12.3 from `/data/projects/Lab-solocorp-os2.4/.venv/bin/python`.

### 4.1 Change review — `git show 93df11a --stat` / `git diff d35bcae 93df11a`

Changed files (4 only):
- `bus/evidence/2026-12-20/design-mcp/D1-design-department.md` (docs)
- `bus/evidence/2026-12-20/design-mcp/D3-design-mcp.md` (docs)
- `docs/runbooks/DESIGN-MCP.md` (docs)
- `scripts/d3_design_eval.py` — **1 line, comment-only** inside the `_doc()` triple-quoted markdown template (`# evaluate; writes nothing` → `# evaluate; writes no evidence files (writes 12 new artifacts …)`); no logic change; `py_compile` OK; sha `912d0b89…7f21a` → `642b066b…2eee`

Unchanged (verified `git diff --stat d35bcae 93df11a -- <paths>` empty): `axis_mcp/departments/design_mcp.py` (`c4b681b9…053a`), `tests/test_design_mcp.py` (`4657ac94…8f05`), `scripts/verify-design.py` (`5ffc9320…44a0`), `config/`, `opencode.jsonc`, `profiles/`, `docs/STATUS.md`, `central_bus/design/` (all 12 artifacts), `D2-eval.{json,log}`, `D3-eval.{json,log}`, `D3-table.md`, `D3-mutation.json`, `D4-verification.md` (pre-addendum), `CHECKER-REPORT-design-mcp.md` (pre-addendum).
No verdict, artifact id, sha256 or run result was altered in the docs (`D3-eval.json` `product_sha256` still records the `1f52192` run; harness sha drift is documented in `D3-design-mcp.md` post-checker note).

### 4.2 Commands re-run (fresh clone, HEAD `93df11a`)

| # | Check | Command | Result | Exit |
|:-:|:--|:--|:--|:--:|
| R1 | §4 snippet — **literal** (block extracted verbatim from runbook, no `.venv` in clone) | `bash <extracted §4 block>` | `.venv/bin/python: No such file or directory` | **127** |
| R2 | §4 snippet — PY override per inline comment | same block with `PY=/data/projects/Lab-solocorp-os2.4/.venv/bin/python` | `ok 6 True` | **0** |
| R3 | pytest | `$PY -m pytest tests/test_design_mcp.py --no-cov -q -p no:cacheprovider` | `36 passed in 1.71s` | **0** |
| R4 | D3 replay | `$PY scripts/d3_design_eval.py --verify-against bus/evidence/2026-12-20/design-mcp/D3-eval.json` | `VERIFY PASSED — 29 cases reproduced with the same verdicts and identical hashes (3 files; harness excluded).` | **0** |
| R5 | harness syntax | `$PY -m py_compile scripts/d3_design_eval.py` | OK | **0** |

### 4.3 Finding status after `93df11a`

| Finding | Status | Evidence |
|:--|:--:|:--|
| F1 (D1 stale D2–D4 "ยังไม่ทำ") | **CLOSED** | D1 §5/§6 updated to real status; matches D2 19/19, D3 29/29, D4 PASS @ `d35bcae` |
| F2 (runbook §4 snippet hardcodes `.venv/bin/python3`) | **OPEN (partially fixed)** | Snippet now uses `$PY` + `sys.executable`, but line `PY=.venv/bin/python` is still the literal default; in a clone without `.venv` the literal block still exits **127** (R1). Works only after applying the inline comment override (R2, `ok 6 True`). |
| F3 (D3 §9 "writes nothing" wording) | **CLOSED** | D3 §9 + harness `_doc()` comment corrected; post-checker note records sha drift (comment-only) |
| F4 (D1 `approved: false` wording) | **CLOSED** | D1 §4 now matches runbook §1 and code/payloads (info/error have no `approved` key; no `approved: true`) |
| F5 (D1 read scope / write_text) | **CLOSED** | D1 §4 documents `freshness()` (mtime stat + `/proc/<pid>/stat`, `ps` fallback) and `Path.write_text` (not exclusive create; random 8-hex suffix) — matches code |
| F6 (cosmetic markdown table escaping) | **CLOSED (documented limitation)** | Runbook §8 explicitly documents the limitation; code escape deferred to preserve checker-verified hashes — not silently closed |

### 4.4 Re-verify sign-off

| Field | Value |
|:--|:--|
| Verifier | Reality Checker — independent (≠ maker) |
| Commit re-verified | `93df11a` (`feat/design-mcp`) |
| Commands + exit code | R1 literal §4 **127** (F2 open) · R2 override `ok 6 True` **0** · R3 pytest 36 passed **0** · R4 replay 29/29 **0** · R5 compile **0** |
| Verdict | **D1–D4 PASS unchanged; 1 LOW finding open (F2)** — no code/evidence regression, protected files untouched |

---

## 5. Re-verify addendum #2 — F2 fix (`c968dca` + `9061490`)

> **Checker:** Reality Checker (independent, ≠ maker) · **Timestamp (UTC):** 2026-12-20T15:41:12Z
> **Commits re-verified:** `c968dca` (runbook §4 `$PY` fallback) + `9061490` (runbook §3 same pattern) on `feat/design-mcp`
> **Environment:** fresh clean clone `/tmp/opencode/design-mcp-f2-*` (HEAD `9061490`, **no `.venv`**), `PY` unset, `PYTHONPATH=.`

### 5.1 Change review

- `git show c968dca --stat` → `docs/runbooks/DESIGN-MCP.md` only (2 insertions, 1 deletion): §4 `PY=` line → `PY="${PY:-.venv/bin/python}"; [ -x "$PY" ] || PY=/data/projects/Lab-solocorp-os2.4/.venv/bin/python` + comment.
- `git show 9061490 --stat` → `docs/runbooks/DESIGN-MCP.md` only (2 insertions, 1 deletion): same fallback line in §3.
- `git diff --name-status ba07664 HEAD` → **only** `M docs/runbooks/DESIGN-MCP.md`; no other file, verdict, or hash changed since `ba07664`.
- `grep -n "PY=\|\.venv" docs/runbooks/DESIGN-MCP.md` → no literal `PY=.venv/bin/python` assignment remains in any bash block; both blocks use `${PY:-.venv/bin/python}` with main-repo fallback. Remaining `.venv` mentions are prose (§2), the JSON client fragment (`<repo>/.venv/bin/python3`), and §10 history text.

### 5.2 Literal execution (fresh clone, no `.venv`, `PY` unset)

**§4 block — extracted verbatim from runbook, executed as-is:**

| Result | Exit |
|:--|:--:|
| `ok 6 True` | **0** |

**§3 block — extracted verbatim (only the `cd <repo-root-or-worktree>` placeholder replaced with the clone dir); all lines executed in one shell:**

| Step | Result | Exit |
|:--|:--|:--:|
| `PY` fallback resolves | `/data/projects/Lab-solocorp-os2.4/.venv/bin/python` | — |
| 1) pytest | `36 passed in 1.68s` | **0** |
| 2) `scripts/verify-design.py` | `19/19 checks passed` · `result: PASS` | **0** |
| 3) `d3_design_eval.py --verify-against …/D3-eval.json` | `VERIFY PASSED — 29 cases reproduced … (3 files; harness excluded)` | **0** |
| 4) `d3_design_eval.py` (fresh) | `cases=29 pass=29 fail=0` · `evidence: not written` · `result: PASS` | **0** |
| 5a) `d3_design_eval.py --mutate` | `refusing to overwrite … — use --force` | **1** (by design) |
| 5b) `d3_design_eval.py --mutate --force` | `mutations=7 ok=7 restored=True` · `result: PASS` | **0** |
| 5c) `git checkout -- …/D3-mutation.json` | restored | **0** |

### 5.3 Finding status

| Finding | Status |
|:--|:--:|
| **F2** | **CLOSED** — literal §4 snippet exits 0 (`ok 6 True`) and literal §3 block reproduces all expected results/exit codes in a clone without `.venv` |
| F1, F3, F4, F5, F6 | remain CLOSED (no change since `93df11a`; runbook-only diff) |

### 5.4 Sign-off

| Field | Value |
|:--|:--|
| Verifier | Reality Checker — independent (≠ maker) |
| Commits re-verified | `c968dca`, `9061490` (`feat/design-mcp`) |
| Commands + exit code | §4 literal `ok 6 True` **0** · §3 literal: pytest **0**, D2 19/19 **0**, replay 29/29 **0**, fresh 29/29 **0**, `--mutate` **1**, `--mutate --force` **0**, checkout **0** |
| Verdict | **F2 CLOSED · D1–D4 PASS · 0 findings open** |
