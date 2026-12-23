# Release Gate Checklist (generic)

> "No evidence, no deploy."

1. **Evidence exists** — `evidence_record` / `test_run` rows recorded for the task
2. **All green** — no blocking status (`failed` / `blocked`) in evidence
3. **Hashes match** — `gate_check` returns `PASS`
4. **Maker ≠ checker** — verification was done by another session/agent/person
5. **Rollback known** — the path back is written down
6. **Monitoring** — what to watch after release and who is on call
7. **Approval** — named approver + timestamp recorded (never implied)

If any item is unknown → **BLOCKED** (not "probably fine").
A gate verdict of PASS is never an override of a security/legal veto.
