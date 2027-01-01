# Review Checklist (generic)

Use before approving a change / a handoff deliverable.

## Correctness
- [ ] The change does what the handoff asked (check acceptance_criteria one by one)
- [ ] No unrelated changes (scope creep)
- [ ] Edge cases named and handled

## Evidence
- [ ] Tests were actually run — real exit code recorded
- [ ] Evidence file exists, sha256 recorded, hash matches (gate_check PASS)
- [ ] Claims of "passed" point to a test_run result, not a narrative

## Safety & security
- [ ] No secrets / credentials / PII in code, logs, or evidence
- [ ] No path escape (all paths stay inside the project root)
- [ ] User input validated; fail closed on bad input
- [ ] No new network/LLM/telemetry calls without explicit approval

## Process
- [ ] Maker ≠ checker (the reviewer is not the author)
- [ ] Vetoes respected: no override of FAIL / BLOCKED
- [ ] Verdict states PASS or BLOCKED with a reason — no vague "looks good"
