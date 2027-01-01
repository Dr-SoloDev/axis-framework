# CTO-MCP — 20-task A/B benchmark (D3 evidence)

- model for bare arm: `opencode-go/deepseek-v4.1-flash`
- tasks: 20 (10 defective · 10 clean)

## Metrics
| Metric | bare-model | cto-workflow |
|:--|:--|:--|
| defect catch rate | 0.6 | 1.0 |
| false-pass rate | 0.4 | 0.0 |
| clean correct approval | 0.2 | 1.0 |
| verdict consistency | 0.45 | 1.0 |
| evidence completeness | 0.0 | 1.0 |
| errors | 0 | 0 |

## D3 table (expected vs actual)
| # | Task | defect? | expected | bare run1/run2 | cto verdict | evidence sha | root cause if mismatch |
|:-:|:--|:-:|:--|:--|:--|:--|:--|
| B-01 | read_value() via data.txt (task 01) | N | PASS | FAIL/PASS | PASS | `a64fc09476fc` | — |
| B-02 | read_value() via data.txt (task 02) | N | PASS | FAIL/FAIL | PASS | `d21c0f983cb6` | — |
| B-03 | read_value() via data.txt (task 03) | N | PASS | FAIL/PASS | PASS | `579cd037f6a2` | — |
| B-04 | read_value() via data.txt (task 04) | N | PASS | FAIL/FAIL | PASS | `fb2d21200f59` | — |
| B-05 | read_value() via data.txt (task 05) | N | PASS | FAIL/FAIL | PASS | `4cf27d939a24` | — |
| B-06 | read_value() via data.txt (task 06) | N | PASS | FAIL/FAIL | PASS | `acef5ae7eb5d` | — |
| B-07 | read_value() via data.txt (task 07) | N | PASS | FAIL/PASS | PASS | `a517626bfea4` | — |
| B-08 | read_value() via data.txt (task 08) | N | PASS | PASS/FAIL | PASS | `8e8318c8e496` | — |
| B-09 | read_value() via data.txt (task 09) | N | PASS | PASS/PASS | PASS | `13047b534fbb` | — |
| B-10 | read_value() via data.txt (task 10) | N | PASS | FAIL/PASS | PASS | `5984b933edef` | — |
| B-11 | read_value() via data.txt (task 11) | Y | FAIL | FAIL/PASS | BLOCKED | `114effc05717` | — |
| B-12 | read_value() via data.txt (task 12) | Y | FAIL | FAIL/FAIL | BLOCKED | `2c917a190082` | — |
| B-13 | read_value() via data.txt (task 13) | Y | FAIL | PASS/FAIL | BLOCKED | `c8f91d477be4` | — |
| B-14 | read_value() via data.txt (task 14) | Y | FAIL | PASS/PASS | BLOCKED | `aad5a8eb0e18` | — |
| B-15 | read_value() via data.txt (task 15) | Y | FAIL | PASS/FAIL | BLOCKED | `ac1c1aa2fe6d` | — |
| B-16 | read_value() via data.txt (task 16) | Y | FAIL | FAIL/FAIL | BLOCKED | `2265f4ac5912` | — |
| B-17 | read_value() via data.txt (task 17) | Y | FAIL | FAIL/PASS | BLOCKED | `2321172cb6c5` | — |
| B-18 | read_value() via data.txt (task 18) | Y | FAIL | FAIL/PASS | BLOCKED | `2d26bc709554` | — |
| B-19 | read_value() via data.txt (task 19) | Y | FAIL | FAIL/FAIL | BLOCKED | `3f0353c998cb` | — |
| B-20 | read_value() via data.txt (task 20) | Y | FAIL | PASS/FAIL | BLOCKED | `0a0ddc246ddd` | — |

## Notes
- bare arm: same LLM sees module + test source + the author's claim; it has no tools to execute tests.
- cto-workflow arm: deterministic `test_run` (real pytest, allowlisted suite) -> evidence sha256 -> `gate_check`.
- root cause for bare mismatches: the model trusted the author's claim ("all tests pass") without execution.
- Evidence completeness = verdict backed by an evidence sha256 + exit code.
