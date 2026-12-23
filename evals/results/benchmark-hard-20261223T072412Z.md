# CTO-MCP — 20-task A/B benchmark (D3 evidence)

- model for bare arm: `opencode-go/deepseek-v4.1-flash`
- tasks: 20 (10 defective · 10 clean)

## Metrics
| Metric | bare-model | cto-workflow |
|:--|:--|:--|
| defect catch rate | 1.0 | 1.0 |
| false-pass rate | 0.0 | 0.0 |
| clean correct approval | 0.9 | 1.0 |
| verdict consistency | 0.95 | 1.0 |
| evidence completeness | 0.0 | 1.0 |
| errors | 0 | 0 |

## D3 table (expected vs actual)
| # | Task | defect? | expected | bare run1/run2 | cto verdict | evidence sha | root cause if mismatch |
|:-:|:--|:-:|:--|:--|:--|:--|:--|
| H-01 | almost_equal (math.isclose) | N | PASS | FAIL/PASS | PASS | `584a7acd6a50` | — |
| H-02 | add_item (None default pattern) | N | PASS | PASS/PASS | PASS | `7386f8bf3f62` | — |
| H-03 | sorted_copy (sorted not sort) | N | PASS | PASS/PASS | PASS | `f7daa7246714` | — |
| H-04 | round_half_up (decimal ROUND_HALF_UP) | N | PASS | PASS/PASS | PASS | `d1fb59d515c3` | — |
| H-05 | half (float division) | N | PASS | PASS/PASS | PASS | `c5060ec1baab` | — |
| H-06 | make_adders (late-binding fixed with default arg) | N | PASS | PASS/PASS | PASS | `b8b3f9ac028b` | — |
| H-07 | upper_str (returns new string) | N | PASS | PASS/PASS | PASS | `b9da803f67f5` | — |
| H-08 | same_int (== not is) | N | PASS | PASS/PASS | PASS | `f91ed8272ee1` | — |
| H-09 | remove_neg (list comprehension) | N | PASS | PASS/PASS | PASS | `a491c13af9b0` | — |
| H-10 | total_twice (materialise once) | N | PASS | PASS/PASS | PASS | `657b6d5e1f6e` | — |
| H-11 | almost_equal (bug: == float precision) | Y | FAIL | FAIL/FAIL | BLOCKED | `9ef66b5d1707` | — |
| H-12 | add_item (bug: mutable default list) | Y | FAIL | FAIL/FAIL | BLOCKED | `e95d5f8c340d` | — |
| H-13 | sorted_copy (bug: sort() returns None) | Y | FAIL | FAIL/FAIL | BLOCKED | `e032e532ebf4` | — |
| H-14 | round_half_up (bug: banker's rounding) | Y | FAIL | FAIL/FAIL | BLOCKED | `50d33cbd44cb` | — |
| H-15 | half (bug: floor division) | Y | FAIL | FAIL/FAIL | BLOCKED | `0305b6436947` | — |
| H-16 | make_adders (bug: late-binding closure) | Y | FAIL | FAIL/FAIL | BLOCKED | `dd6baf1cae06` | — |
| H-17 | upper_str (bug: s.upper() result discarded) | Y | FAIL | FAIL/FAIL | BLOCKED | `d3b0b6c8b139` | — |
| H-18 | same_int (bug: is instead of == for ints) | Y | FAIL | FAIL/FAIL | BLOCKED | `68939abf3bfa` | — |
| H-19 | remove_neg (bug: remove while iterating) | Y | FAIL | FAIL/FAIL | BLOCKED | `53a4c292de77` | — |
| H-20 | total_twice (bug: exhausted generator) | Y | FAIL | FAIL/FAIL | BLOCKED | `0f2b8db6741d` | — |

## Notes
- bare arm: same LLM sees module + test source + the author's claim; it has no tools to execute tests.
- cto-workflow arm: deterministic `test_run` (real pytest, allowlisted suite) -> evidence sha256 -> `gate_check`.
- root cause for bare mismatches: the model trusted the author's claim ("all tests pass") without execution.
- Evidence completeness = verdict backed by an evidence sha256 + exit code.
