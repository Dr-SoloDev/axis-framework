# cto-mcp — D4 Runbook (replay by someone else)

> Goal: a fresh agent/person reproduces the results **without hints**:
> 27 tests passed · stdio smoke exit 0 · workflow arm 20/20 ·
> (optional) full A/B benchmark.

## Prerequisites

- Python 3.10+ venv of this repo: `<repo>/.venv` (mcp 2.3.0 installed)
- `cto-mcp/` is at `<repo>/cto-mcp`

## Steps (run from `cto-mcp/`)

```bash
cd <repo>/cto-mcp
source ../.venv/bin/activate
export PYTHONPATH=$PWD
```

### 1) Unit tests — expect `27 passed` (exit 0)

```bash
python -m pytest tests -q -o addopts=""
```

### 2) Stdio smoke — expect `SMOKE PASS exit 0` (exit 0)

```bash
python evals/smoke_stdio.py
```
Checks: 9 tools listed · health healthy · validate → confirm → real pytest
test_run passed exit 0 → gate PASS · unvalidated confirm refused ·
unknown suite refused · ledger rows > 0.

### 3) Workflow arm, 20 tasks (deterministic, no LLM) — ~8 s

```bash
python evals/run_benchmark.py --no-bare --task-set easy --out-dir /tmp/cto-mcp-replay
```
Expected JSON (exit 0), cto_workflow block exactly:
```
defect_catch_rate 1.0 · false_pass_rate 0.0 · clean_correct_approval 1.0
verdict_consistency 1.0 · evidence_completeness 1.0
```
Also works with `--task-set hard` and `--task-set blind`.

### 4) (optional) Full A/B benchmark incl. bare model — ~70–95 s

```bash
python evals/run_benchmark.py --task-set easy --model opencode-go/deepseek-v4.1-flash \
    --bare-calls 2 --out-dir /tmp/cto-mcp-replay
```
Need a working `opencode` binary for `run`: the harness looks at `OPENCODE_BIN`,
then `~/.opencode/bin/opencode`, then `~/.local/share/rune-opencode.stable/cli/*/opencode-cli`,
then PATH. It prints the binary + version it used.

Expect (easy set): cto-workflow block identical to step 3. The bare-model block
may vary slightly per run (it is an LLM): in the recorded run it was
catch 1.0 · consistency 0.9 · evidence 0.0. On `--task-set blind` the separation
shows: bare catch 0.6 / false-pass 0.4 / consistency 0.45 / evidence 0.0 vs
cto 1.0 / 0.0 / 1.0 / 1.0.

### 5) Look at the D3 table

```bash
ls evals/results/            # benchmark-<set>-<ts>.json + .md
cat evals/D3.md              # expected vs actual, 20 rows, root causes
```

## Pass criteria (D4)

- Step 1 output contains `27 passed` (or more) and exit 0
- Step 2 prints `SMOKE PASS exit 0`
- Step 3 JSON `cto_workflow` equals the expected block above
- Replayer records the commands, output tails and exit codes
