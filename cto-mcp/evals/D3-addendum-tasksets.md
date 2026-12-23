# D3 Addendum — harder task sets (execution-required)

**Date:** 2026-12-23 · **Maker:** CEO (เทอโบ) · **Checker:** pending
**Harness:** `cto-mcp/evals/run_benchmark.py --task-set {easy,hard,blind}`
**Model (bare arm):** `opencode-go/deepseek-v4.1-flash` via
`~/.local/share/rune-opencode.stable/cli/2.6.6-.../opencode-cli` (`opencode v2.6.6`)

## Why a second task set

The easy set (`tasks.py`) is deterministic seeded bugs visible by reading
(10 clean + 10 defect). On it the bare model also caught 10/10 — no catch-rate
separation. We added two harder sets:

- **hard** (`tasks_hard.py`, 20 tasks): runtime-semantics traps
  (float precision `0.1+0.2==0.3`, mutable default arg, sort() returns None,
  banker's rounding, `//` vs `/`, late-binding closure, string immutability,
  `is` vs `==`, remove-while-iterating, exhausted generator).
- **blind** (`tasks_blind.py`, 20 tasks): the module reads `data.txt`; the
  test expects `READY`. The harness writes `READY` (clean, 10) or `WRONG`
  (defect, 10). The bare model sees `mod.py` + `test_mod.py` + the claim
  ("tests pass") — it cannot see `data.txt` without a tool.

## Results

| Task set | arm | catch | false-pass | clean ok | consistency | evidence |
|:--|:--|:-:|:-:|:-:|:-:|:-:|
| easy (re-run) | bare | 1.00 | 0.00 | 1.00 | 0.90 | 0.00 |
| easy | cto | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 |
| hard | bare | 1.00 | 0.00 | 0.90 | 0.95 | 0.00 |
| hard | cto | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 |
| **blind** | **bare** | **0.60** | **0.40** | **0.20** | **0.45** | **0.00** |
| **blind** | **cto** | **1.00** | **0.00** | **1.00** | **1.00** | **1.00** |

Raw: `results/benchmark-20261223T071901Z` (easy) ·
`results/benchmark-hard-20261223T072412Z` · `results/benchmark-blind-20261223T072821Z`

## Second model on the blind set (`opencode/big-pickle`, 2026-12-23)

| Task set | arm | catch | false-pass | clean ok | consistency | evidence | errors |
|:--|:--|:-:|:-:|:-:|:-:|:-:|:-:|
| blind (model: `opencode/big-pickle`) | bare | **0.20** | **0.60** | 0.90 | **0.60** (12/20) | 0.00 | 2 |
| blind (`opencode/big-pickle`) | cto | **1.00** | **0.00** | 1.00 | **1.00** | **1.00** | 0 |

Raw: `results/benchmark-blind-20261223T074839Z` (duration 226.2 s).
Same workflow arm (deterministic, no LLM). Second model family amplifies the
blind-set separation: bare catch 0.20 / false-pass 0.60 vs cto 1.00 / 0.00.
(2 bare calls errored → counted as ERROR; they are not PASS/FAIL.)

## Interpretation (honest)

- On *hard* runtime-semantics traps, the bare model still caught 10/10 by
  reasoning about Python semantics → **no catch-rate separation yet** on sets
  where the verdict can be derived from the source text alone.
- On the **blind** set (verdict depends on runtime state the model cannot
  see), separation appears: bare catch **0.60** with false-pass **0.40**,
  clean approval **0.20**, verdict consistency **0.45** (same prompt: 9
  tasks consistent / 11 flapped), evidence **0.00**. The workflow arm was **1.00 / 0.00 /
  1.00 / 1.00 / 1.00**.
- Conclusion: the workflow's measurable advantage is **execution-grounded
  verdicts** (real pytest exit code + sha256) where the decision depends on
  state, plus deterministic consistency and evidence. On tasks fully decidable
  by reading, a strong model catches bugs too.

## Problems found while building these sets (root causes)

1. **Leak bug (fixed)**: the first blind draft put `data.txt = WRONG/READY`
   in the task title shown to the bare model → it scored 10/10 by reading the
   title. Title changed to `read_value() via data.txt (task NN)`; the invalid
   result files were deleted (not committed).
2. **H-12 initial test** never exercised the mutable default twice (`add_item(1,[])`
   then `add_item(2)` both passed) → fixed test to call default twice.
3. **H-18 initial test** used `int('2') is 2` — small-int interning makes it
   `True` → changed to `int('1000') is 1000` (False for `is`).
   Re-ran: cto catch 1.00 on hard set.

## Reproduce

```bash
cd cto-mcp && source ../.venv/bin/activate && export PYTHONPATH=$PWD
python evals/run_benchmark.py --no-bare --task-set hard  --out-dir /tmp/b
python evals/run_benchmark.py --no-bare --task-set blind --out-dir /tmp/b
# full A/B (needs working opencode binary):
python evals/run_benchmark.py --task-set blind --bare-calls 2 --out-dir evals/results
```
