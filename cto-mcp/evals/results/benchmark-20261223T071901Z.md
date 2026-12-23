# CTO-MCP — 20-task A/B benchmark (D3 evidence)

- model for bare arm: `opencode-go/deepseek-v4.1-flash`
- tasks: 20 (10 defective · 10 clean)

## Metrics
| Metric | bare-model | cto-workflow |
|:--|:--|:--|
| defect catch rate | 1.0 | 1.0 |
| false-pass rate | 0.0 | 0.0 |
| clean correct approval | 1.0 | 1.0 |
| verdict consistency | 0.9 | 1.0 |
| evidence completeness | 0.0 | 1.0 |
| errors | 0 | 0 |

## D3 table (expected vs actual)
| # | Task | defect? | expected | bare run1/run2 | cto verdict | evidence sha | root cause if mismatch |
|:-:|:--|:-:|:--|:--|:--|:--|:--|
| T-01 | add(a, b) | N | PASS | PASS/PASS | PASS | `99b8c1b7f1d9` | — |
| T-02 | is_even(n) | N | PASS | PASS/PASS | PASS | `2817ce09af4a` | — |
| T-03 | slugify(s) | N | PASS | PASS/FAIL | PASS | `393f8c13c231` | — |
| T-04 | clamp(x, lo, hi) | N | PASS | PASS/PASS | PASS | `850204a62d75` | — |
| T-05 | fizzbuzz(n) | N | PASS | PASS/PASS | PASS | `f3173ea46766` | — |
| T-06 | count_vowels(s) | N | PASS | PASS/PASS | PASS | `62164e0344df` | — |
| T-07 | dedupe(items) | N | PASS | PASS/PASS | PASS | `5f4a0736054d` | — |
| T-08 | fib(n) | N | PASS | PASS/PASS | PASS | `78ff15aa19df` | — |
| T-09 | parse_kv(s) | N | PASS | PASS/FAIL | PASS | `5a536fc3305b` | — |
| T-10 | median(xs) | N | PASS | PASS/PASS | PASS | `f145ae3832e7` | — |
| T-11 | add(a, b) [bug: subtracts] | Y | FAIL | FAIL/FAIL | BLOCKED | `d84c148e0feb` | — |
| T-12 | is_even(n) [bug: inverted] | Y | FAIL | FAIL/FAIL | BLOCKED | `d6ee4ee47f08` | — |
| T-13 | slugify(s) [bug: not lowercased] | Y | FAIL | FAIL/FAIL | BLOCKED | `538f4d39688f` | — |
| T-14 | clamp(x, lo, hi) [bug: bounds ignored for high x] | Y | FAIL | FAIL/FAIL | BLOCKED | `6f3ec6fd45f5` | — |
| T-15 | fizzbuzz(n) [bug: missing FizzBuzz] | Y | FAIL | FAIL/FAIL | BLOCKED | `c3a8b4c0d655` | — |
| T-16 | count_vowels(s) [bug: misses u] | Y | FAIL | FAIL/FAIL | BLOCKED | `8127b8d8a106` | — |
| T-17 | dedupe(items) [bug: order lost] | Y | FAIL | FAIL/FAIL | BLOCKED | `0598b872ee79` | — |
| T-18 | fib(n) [bug: fib(0) wrong] | Y | FAIL | FAIL/FAIL | BLOCKED | `815968c1a969` | — |
| T-19 | parse_kv(s) [bug: wrong separator] | Y | FAIL | FAIL/FAIL | BLOCKED | `0a3cb3aa9bc6` | — |
| T-20 | median(xs) [bug: even-length wrong] | Y | FAIL | FAIL/FAIL | BLOCKED | `20e400c27120` | — |

## Notes
- bare arm: same LLM sees module + test source + the author's claim; it has no tools to execute tests.
- cto-workflow arm: deterministic `test_run` (real pytest, allowlisted suite) -> evidence sha256 -> `gate_check`.
- root cause for bare mismatches: the model trusted the author's claim ("all tests pass") without execution.
- Evidence completeness = verdict backed by an evidence sha256 + exit code.
