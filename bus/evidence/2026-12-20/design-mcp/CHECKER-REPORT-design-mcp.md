# CHECKER REPORT — Design department MCP (`feat/design-mcp`)

> **Checker:** Reality Checker (independent — maker ≠ checker, `rules/06-certification.md`)
> **Delegation:** CEO, 2026-12-20 · **Report timestamp (UTC):** 2026-12-20T15:31:29Z
> **Branch / commit checked:** `feat/design-mcp` @ `0e3104a` (base `origin/main` `a1a9d19`)
> **Evidence location:** `bus/evidence/2026-12-20/design-mcp/`
> **Constraint respected:** maker files (`axis_mcp/departments/design_mcp.py`, `tests/test_design_mcp.py`, `scripts/*`, `docs/runbooks/DESIGN-MCP.md`, D1–D3 evidence) were **not edited**; no push; main working dir untouched (all runs in a clean clone at `/tmp/opencode/design-mcp-check-XWURp5`).

## 1. Verdict per stage

| Stage | Verdict | Basis (evidence) |
|:--|:--:|:--|
| **D1** — scope + boundary | **PASS** | `D1-design-department.md` has all 5 required items (§1 งานคืออะไร · §2 ทำไมต้อง agent · §3 ตัวไหน+เครื่องมือ · §4 ขอบเขตสิทธิ · §5 เส้นชัย); scope matches code (8 tools, `central_bus/design/`, hard stops). LOW doc notes F1/F4/F5 below. |
| **D2** — real stdio harness | **PASS** | Re-ran `scripts/verify-design.py` from a clean clone: **19/19 checks passed, exit 0**. Harness uses `MCPStdioClient` which spawns a real `subprocess.Popen([python, "-m", "axis_mcp.departments.design_mcp"])` and speaks JSON-RPC over stdin/stdout (no mock, no in-process import of tool functions). 19 check names + ok flags identical to committed `D2-eval.json`. |
| **D3** — evaluation ≥20 cases | **PASS** | 29 cases (15 success paths incl. I1/I2/X1 + 14 refusal paths), every row has expectation / actual / root cause columns; refusal cases assert real error codes (and B3/B4/H3/H4 assert file count unchanged); 12 artifact files on disk, **12/12 sha256 verified**; `--verify-against` reproduced **29/29** with identical hashes, exit 0; fresh run **29/29** exit 0; mutation **7/7 restored=True** exit 0. |
| **D4** — runbook reproducible | **PASS** | Every §3 command reproduced its expected output/exit code in a clean clone (36 passed · 19/19 · 29 reproduced · 29/29 · mutate refusal exit 1 · mutate force 7/7 exit 0); §4 manual stdio gives `ok 6 True` when run with the main-repo venv per §2 (literal snippet exit 127 in worktree — F2). Sign-off recorded in `D4-verification.md`. |
| **Guardrails / safety** | **PASS** | 8 tools only; no code-write/deploy/publish/approve/LLM/network/credential tools; all 9 source return paths carry `review_required: true`; no payload ever has `approved: true`; handoff `published: false` and target restricted to `cto`; writes confined to `central_bus/design/` (incl. symlink-escape refusal); `config/`, `opencode.jsonc`, `profiles/*`, `docs/STATUS.md` untouched vs `origin/main`; branch not pushed. Cosmetic note F6. |

**Overall: PASS (D1–D4, Phase 1 skeleton)** — with 6 LOW documentation/cosmetic findings (none functional or safety).
Registration (`config/departments.json`, `config/module-registry.json`, `opencode.jsonc`) and a design-specific ADR (ADR-046 amending ADR-041 D2) remain **deferred by design** until after the Phase 5 baseline window (2026-12-28) — they are not part of the Phase 1 certification claim (D1 §6, runbook §8).

## 2. Commands executed by the checker (all in clean clone, `PYTHONPATH=.`)

`PY=/data/projects/Lab-solocorp-os2.4/.venv/bin/python` (Python 3.12.3)

| Command | Result | Exit |
|:--|:--|:--:|
| `$PY -m pytest tests/test_design_mcp.py --no-cov -q -p no:cacheprovider` | `36 passed in 1.72s` | 0 |
| `$PY scripts/verify-design.py` | `19/19 checks passed` · `result: PASS` | 0 |
| `$PY scripts/d3_design_eval.py --verify-against bus/evidence/2026-12-20/design-mcp/D3-eval.json` | `VERIFY PASSED — 29 cases reproduced … (3 files; harness excluded)` | 0 |
| `$PY scripts/d3_design_eval.py` | `cases=29 pass=29 fail=0` · `evidence: not written` · `result: PASS` | 0 |
| `$PY scripts/d3_design_eval.py --mutate` | `refusing to overwrite … — use --force` | 1 |
| `$PY scripts/d3_design_eval.py --mutate --force` | `mutations=7 ok=7 restored=True` · `result: PASS` | 0 |
| §4 snippet literal (`.venv/bin/python3`) | `No such file or directory` | 127 |
| §4 snippet adapted (main-repo venv per §2) | `ok 6 True` | 0 |

## 3. Independent checks beyond the maker's scripts

- **Source hashes** — `sha256sum` of `design_mcp.py` (`c4b681b9…053a`), `d3_design_eval.py` (`912d0b89…7f21a`), `verify-design.py` (`5ffc9320…44a0`), `test_design_mcp.py` (`4657ac94…8f05`) all match `D3-design-mcp.md` §2 and `D3-eval.json` `product_sha256`.
- **Artifact hashes** — all 12 artifact `path`+`sha256` pairs in `D3-eval.json` re-hashed on disk: 12 checked, 0 mismatches.
- **Harness authenticity** — `scripts/verify-design.py` and `scripts/d3_design_eval.py` both use `axis_mcp.departments.mcp_stdio.MCPStdioClient` (verified source: `subprocess.Popen`, newline JSON-RPC, `initialize` + `tools/call`); no monkeypatching, no in-process call of tool functions.
- **Symlink escape (write)** — temp design root with `briefs/` symlinked outside → `design_create_brief` returns `error: invalid_path`, `review_required: true`, 0 files outside.
- **Symlink escape (read)** — artifact `.md` symlinked outside root → `design_handoff_pack` returns `error: missing_artifact`, `review_required: true`.
- **Output flags** — all 13 D2 payloads (8 success + 5 error) have `review_required: true`; none has `approved: true`; handoff has `published: false`.
- **Scope diff vs `origin/main`** — `git diff --name-only origin/main..HEAD` = 25 files; none under `config/`, `opencode.jsonc`, `profiles/`, `docs/STATUS.md`, `config/sdlc-loop.json`, `config/ops-monitor.json`.
- **Not pushed** — `git branch -r --list '*design*'` in main repo shows only `origin/docs/design-spec-v1`; no remote `feat/design-mcp`.

## 4. Findings (all LOW — documentation / cosmetic; none blocks D1–D4)

| Id | Severity | Finding | Evidence | Suggested action (maker) |
|:--|:--:|:--|:--|:--|
| **F1** | LOW | `D1-design-department.md` §5/§6 still say D2/D3/D4 "ยังไม่ทำ" / "ไม่มี D2–D4, ไม่มี stdio harness, ไม่มี runbook" although commits `33ec241`/`0e3104a` added them. | D1 lines 69–71, 79 vs `git log`; files exist in worktree. | Snapshot drift only — add a "superseded by 0e3104a" note when convenient; do not rewrite history. |
| **F2** | LOW | Runbook §4 snippet hardcodes `.venv/bin/python3`; in a worktree without `.venv` the literal command exits 127. §2 of the same runbook documents the fix. | literal exit 127; adapted per §2 → `ok 6 True` exit 0. | Replace `.venv/bin/python3` in the §4 snippet with `$PY` (defined in §2). |
| **F3** | LOW | `D3-design-mcp.md` §9 comment says `python scripts/d3_design_eval.py # evaluate; writes nothing` — a plain run writes no *evidence* files but does write 12 new artifact `.md` files under `central_bus/design/`. Runbook §3 note states this correctly. | fresh run created 12 untracked files under `central_bus/design/`. | Clarify comment to "writes no evidence; writes 12 new artifacts". |
| **F4** | LOW | D1 §4 says every output has `review_required: true`, `approved: false`; `design_department_info` and error payloads have `review_required: true` but no `approved` key. Runbook §1 is precise ("success มี `approved: false`"). | D2 payloads: info/errors `approved=<absent>`; no payload `approved: true`. | Align D1 wording with runbook §1. |
| **F5** | LOW | D1 §4 read scope says "อ่านเฉพาะ artifact ของตัวเองใต้ `central_bus/design/`"; `design_department_info` also calls shared `freshness()` (stats `axis_mcp/**/*.py` mtimes + reads `/proc/<pid>/stat`; read-only, no external contract/network). Also `_write_artifact` uses `write_text` (not exclusive create) — "new file" relies on the random 8-hex suffix. | `axis_mcp/runtime_freshness.py`; `design_mcp.py` lines 311–324, 403; fresh run created 12 new files, 0 tracked artifacts modified. | Mention freshness() in D1 read scope; optionally use `open(..., "x")` if strict new-file semantics are wanted. |
| **F6** | COSMETIC | `_findings` evidence/note and token values can contain `|` or backticks which are rendered unescaped into markdown table cells in artifacts (formatting only; newline/control-char injection is blocked with `invalid_text`). | `design_mcp.py` `_findings` (`split("|", 3)`) and table builders. | Escape `|` in table cells (optional hardening). |

## 5. What is NOT covered / known limitations (agreed out of scope for Phase 1)

- **Registration deferred** — `config/departments.json`, `config/module-registry.json`, `opencode.jsonc` untouched; `design_department_info` reports `registration.registered: false`; deferred until after the Phase 5 baseline window (2026-12-28).
- **No design-specific ADR yet** — ADR-046 (amend ADR-041 D2 for design) is pending Owner/CEO after 2026-12-28.
- **No host wiring** — MCP is tested directly over stdio; not wired into `opencode.jsonc` or the app module registry.
- **Accessibility review is advisory** — 18-criterion WCAG 2.2 AA checklist + caller-supplied findings; no automated check runs; `no_findings_recorded` is explicitly not a pass.
- **Concurrency / performance not tested** — cases run sequentially; no load or parallel-write test.
- **Test knobs** — `SOLOCORP_DESIGN_DIR` / `SOLOCORP_DESIGN_NOW` redirect writes/clock; documented as harness-only knobs, must not be set in production (a host that sets them can redirect artifact writes).
- **Replay metadata differs by design** — `generated_at` / `stamp` / `repo_head` / temp workdir differ per run; verdicts, expectations and source hashes are identical (verified).
- **D3 replay excludes `scripts/d3_design_eval.py` from hash comparison** ("harness excluded", documented); checker independently confirmed its sha256 matches the committed `product_sha256` and reviewed its source.
- **Checker runs were done in a clean clone** — fresh D3 artifacts created during verification live only in `/tmp/opencode/design-mcp-check-XWURp5`, not in the branch; the maker's committed evidence and worktree were not overwritten.

## 6. Files added by this checker (commit follows on `feat/design-mcp`, no push)

- `bus/evidence/2026-12-20/design-mcp/D4-verification.md` — filled §10 sign-off table + command results
- `bus/evidence/2026-12-20/design-mcp/CHECKER-REPORT-design-mcp.md` — this report

**Checker:** Reality Checker · **Date:** 2026-12-20T15:31:29Z · **Status:** PASS (D1–D4) with 6 LOW findings

---

## 7. Re-verify addendum — maker commit `93df11a` (F1–F6)

> **Checker:** Reality Checker (independent, ≠ maker) · **Timestamp (UTC):** 2026-12-20T15:36:42Z
> **Commit re-verified:** `93df11a` on `feat/design-mcp` (prior verdict above at `0e3104a` / checker commit `d35bcae` is unchanged)
> **Environment:** fresh clean clone `/tmp/opencode/design-mcp-recheck-*` (HEAD `93df11a`, no `.venv`), `PYTHONPATH=.`, main-repo Python 3.12.3

### 7.1 Verdict after re-verify

**D1–D4 PASS (unchanged) — 1 LOW finding remains open: F2 (partially fixed).**
F1, F3, F4, F5, F6 are closed. No regression: protected files untouched, pytest 36 passed, D3 replay 29/29.

### 7.2 What changed in `93df11a` (verified)

`git show 93df11a --stat` = 4 files only:
`D1-design-department.md`, `D3-design-mcp.md`, `docs/runbooks/DESIGN-MCP.md`, `scripts/d3_design_eval.py`.
- `scripts/d3_design_eval.py` diff is **one comment line** inside the `_doc()` markdown template (`# evaluate; writes nothing` → `# evaluate; writes no evidence files (writes 12 new artifacts …)`); no logic change; `py_compile` OK; sha `912d0b89…7f21a` → `642b066b…2eee` (documented in D3 post-checker note; harness excluded from replay hash compare).
- **Untouched:** `axis_mcp/departments/design_mcp.py` (`c4b681b9…053a`), `tests/test_design_mcp.py` (`4657ac94…8f05`), `scripts/verify-design.py` (`5ffc9320…44a0`), `config/`, `opencode.jsonc`, `profiles/`, `docs/STATUS.md`, `central_bus/design/` (12 artifacts), `D2-eval.*`, `D3-eval.*`, `D3-table.md`, `D3-mutation.json`, and the pre-addendum `D4-verification.md` / `CHECKER-REPORT-design-mcp.md`.
- No verdict, artifact id, sha256 or run result in the docs was changed.

### 7.3 Commands re-run (fresh clone, HEAD `93df11a`)

| Command | Result | Exit |
|:--|:--|:--:|
| §4 snippet **literal** (block extracted verbatim from runbook, clone has no `.venv`) | `.venv/bin/python: No such file or directory` | **127** |
| §4 snippet with `PY` override per inline comment | `ok 6 True` | **0** |
| `$PY -m pytest tests/test_design_mcp.py --no-cov -q -p no:cacheprovider` | `36 passed in 1.71s` | **0** |
| `$PY scripts/d3_design_eval.py --verify-against bus/evidence/2026-12-20/design-mcp/D3-eval.json` | `VERIFY PASSED — 29 cases reproduced … (3 files; harness excluded)` | **0** |
| `$PY -m py_compile scripts/d3_design_eval.py` | OK | **0** |

### 7.4 Finding status

| Finding | Status | Note |
|:--|:--:|:--|
| F1 | **CLOSED** | D1 §5/§6 now show real D1–D4 status + evidence paths |
| **F2** | **OPEN (partially fixed)** | Snippet now uses `$PY` and `sys.executable`, but `PY=.venv/bin/python` is still the literal default → literal copy-paste in a worktree/clone without `.venv` exits **127**. Following the inline comment override gives `ok 6 True`, exit 0. Suggested fix: make the default resolve automatically (e.g. `PY="${PY:-.venv/bin/python}"; [ -x "$PY" ] || PY=/data/projects/Lab-solocorp-os2.4/.venv/bin/python`, or `command -v`/main-venv fallback). |
| F3 | **CLOSED** | D3 §9 + harness `_doc()` comment corrected; post-checker sha note present |
| F4 | **CLOSED** | D1 §4 matches runbook §1 + payloads (info/error no `approved` key; never `approved: true`) |
| F5 | **CLOSED** | D1 §4 documents `freshness()` read scope and `Path.write_text` (not exclusive create; random suffix) — matches code |
| F6 | **CLOSED (documented)** | Runbook §8 explicitly documents cosmetic table escaping as a known limitation; deferred to next code-change round to keep verified hashes — not silently closed |

### 7.5 Observations (not findings)

- D1 sign-off / runbook §10 / D3 §10 were filled by the maker citing the checker's own report commit `d35bcae` (immutable); this is transcription of the checker's verdict, not maker self-approval. Checker confirms the content matches the report at `d35bcae`.
- `D3-eval.json` `product_sha256` still records harness sha `912d0b89…` from the `1f52192` run; after the comment-only edit the current harness sha is `642b066b…`. Replay still passes because the harness is excluded from hash comparison; the drift is documented in `D3-design-mcp.md`. No re-record is required for a comment-only change.
- Branch still not pushed.

**Checker:** Reality Checker · **Re-verify timestamp:** 2026-12-20T15:36:42Z · **Status:** D1–D4 PASS unchanged · F1/F3/F4/F5/F6 CLOSED · **F2 OPEN (LOW, doc)**

---

## 8. Re-verify addendum #2 — F2 fix (`c968dca` + `9061490`)

> **Checker:** Reality Checker (independent, ≠ maker) · **Timestamp (UTC):** 2026-12-20T15:41:12Z
> **Commits re-verified:** `c968dca` (runbook §4 `$PY` fallback) + `9061490` (runbook §3 same pattern)
> **Environment:** fresh clean clone `/tmp/opencode/design-mcp-f2-*` (HEAD `9061490`, no `.venv`, `PY` unset)

### 8.1 Verdict

**F2 = CLOSED · D1–D4 PASS (unchanged) · 0 findings open.**
All six LOW findings F1–F6 are now closed (F6 as documented limitation in runbook §8).

### 8.2 Change review

- `c968dca`: `docs/runbooks/DESIGN-MCP.md` only — §4 `PY` line now `PY="${PY:-.venv/bin/python}"; [ -x "$PY" ] || PY=/data/projects/Lab-solocorp-os2.4/.venv/bin/python`.
- `9061490`: `docs/runbooks/DESIGN-MCP.md` only — same fallback line in §3.
- `git diff --name-status ba07664 HEAD` = `M docs/runbooks/DESIGN-MCP.md` only → no code, tests, config, artifacts, verdicts, or hashes touched since `ba07664`.
- `grep -n "PY=\|\.venv" docs/runbooks/DESIGN-MCP.md` → no literal `PY=.venv/bin/python` assignment in any bash block; remaining `.venv` strings are prose (§2), the JSON client fragment, and §10 history.

### 8.3 Commands re-run (literal extraction from runbook)

| Block | Command | Result | Exit |
|:--|:--|:--|:--:|
| §4 literal | block copied verbatim | `ok 6 True` | **0** |
| §3 literal (cd placeholder → clone dir) | pytest | `36 passed in 1.68s` | **0** |
| §3 | `scripts/verify-design.py` | `19/19 checks passed` · PASS | **0** |
| §3 | `d3_design_eval.py --verify-against …/D3-eval.json` | `VERIFY PASSED — 29 cases reproduced …` | **0** |
| §3 | `d3_design_eval.py` (fresh) | `cases=29 pass=29 fail=0` · evidence not written | **0** |
| §3 | `d3_design_eval.py --mutate` | refusal (by design) | **1** |
| §3 | `d3_design_eval.py --mutate --force` | `mutations=7 ok=7 restored=True` | **0** |
| §3 | `git checkout -- …/D3-mutation.json` | restored | **0** |

### 8.4 Finding status

| Finding | Status |
|:--|:--:|
| F1 | CLOSED (93df11a) |
| **F2** | **CLOSED (c968dca + 9061490)** — literal §3 and §4 blocks work in a clone without `.venv` |
| F3 | CLOSED (93df11a) |
| F4 | CLOSED (93df11a) |
| F5 | CLOSED (93df11a) |
| F6 | CLOSED as documented limitation (93df11a, runbook §8) |

**Checker:** Reality Checker · **Timestamp:** 2026-12-20T15:41:12Z · **Status:** D1–D4 PASS · **0 findings open**
