# SOP-04: Deploy - Profiles, Skills, Config

**Owner:** Engineering (ช่างฟูล) — Head = outcome owner; delegate implementation ให้ specialist เสมอ (ข้อยกเว้นเฉพาะ specialist ไม่มีเครื่องมือ/ยัง D0 + จดบันทึก — ADR-029 X7)
**Version:** v2.1 (2026-12-15 — align coverage floor with ADR-029 X4)
**Applies to:** Engineering, QA, CEO

---

## QA Sign-off Gate (MANDATORY)

> **No QA sign-off = No deploy**

**Single coverage standard (ADR-029 X4 — Owner decision 2026-12-08):**
coverage floor is **9%**, identical to CI (`workers/auto_qa_gate.py --threshold=9`).
Raise the floor per module only via a new ADR; do not raise it silently.
`/deploy` runs `scripts/deploy-qa-gate.py` (same CI gate invocation — X5, CEO 2026-12-08).

Before every deploy, a QA sign-off gate record is required:
- Feature name, tester name, date
- Test results evidence path
- Minimum thresholds (see below)

---

## Step-by-Step

### 1. Pre-deploy Checks
- [ ] Pull latest: `git pull`
- [ ] Run tests: `pytest tests/ central_bus/tests/ -q`
- [ ] If tests fail -> **no deploy** -> fix first

### 2. QA Sign-off Gate

> **Mandatory step - do not skip**

```bash
python3 workers/qa_signoff_gate.py \
  --feature "<feature-name>" \
  --status APPROVED \
  --tester "<tester-name>" \
  --coverage 75 \
  --regression-pass
```

Or using a test results file:

```bash
python3 workers/qa_signoff_gate.py \
  --feature "<feature-name>" \
  --test-results "test-output.json" \
  --tester "<tester-name>"
```

#### Checklist before sign-off
- [ ] Test coverage >= 9% (CI floor — ADR-029 X4)
- [ ] Critical bugs = 0
- [ ] High bugs = 0
- [ ] All regression tests pass
- [ ] All API endpoint tests complete
- [ ] Edge cases tested
- [ ] Test evidence recorded
- [ ] If failed tests exist -> documented known issues

#### Gate Blocks (auto REJECTED)
| Condition | Threshold |
|:-----------|:----------|
| Test coverage | < 9% (CI floor) |
| Critical bugs | > 0 |
| High bugs | > 0 |
| Regression pass | = false |

#### Conditional (requires documented conditions)
| Condition | Threshold |
|:-----------|:----------|
| Test coverage | — (no conditional band — ADR-029 X4) |
| Medium bugs | > 3 |
| Low bugs | > 10 |

#### No deploy if
- No QA sign-off record -> REJECT
- QA sign-off status = REJECTED -> REJECT
- QA sign-off status = CONDITIONAL and conditions not resolved -> REJECT

---

### 3. Build
```bash
python3 scripts/build-profiles.py
python3 scripts/export-codex-agents.py
```

### 4. Validate
```bash
python3 scripts/export-codex-agents.py --validate-only
python3 scripts/validate-soul-profiles.py
```

### 5. QA Smoke Test (if QA involved)
- Run smoke test scripts
- Verify feature works in real environment

### 6. Commit
```bash
git add <relevant files>
git commit -m "deploy: <summary>"
git push
```

### 7. Report
- Summary of deployed items (3-5 bullets)
- Evidence: pass/fail
- Include QA sign-off record link
- Send to CEO (L2) - Owner doesn't need to know

---

## Rollback
If deploy has issues:
```bash
git revert HEAD
git push
```
Notify CEO and relevant departments immediately.

---

## Minimum Threshold Reference

| Metric | APPROVED | CONDITIONAL | REJECTED |
|:--------|:---------|:------------|:---------|
| Test Coverage | >= 9% | — | < 9% |
| Critical Bugs | = 0 | = 0 | > 0 |
| High Bugs | = 0 | = 0 | > 0 |
| Medium Bugs | <= 3 | > 3 | - |
| Low Bugs | <= 10 | > 10 | - |
| Regression Pass | PASS | PASS | FAIL |

> Note: CONDITIONAL requires documented conditions + timeline for resolution.
> Coverage floor 9% = same value as CI/`/deploy` gate (ADR-029 X4, Owner 2026-12-08);
> raising it per module requires a new ADR.
