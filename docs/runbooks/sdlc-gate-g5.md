# SDLC Gate G5 (test → review) — N=1 Runbook

> **Intent:** INT-20261215-03 · **Spec:** v0.1 (approved 2026-12-15) · **Plan:** v0.1
> **Authority:** `PHASE4-PLAN-v0.2-2026-12-15.md` §3 (G5 design) + §4 (definition of done) · `PHASE4-COO-REVIEW-2026-12-15.md` M1–M6 / I1–I7 · `docs/runbooks/SDLC-PHASE4-FOUNDATIONS.md` §10
> **Status:** **N=1 ENABLED (2026-12-15)** — COO-SIGNOFF `2026-12-15T09:06:30Z` (review sha256 `c15e696dd185c094975a41dc18dce75f0fe6ca9e8efa797bc889bfa3edc2451a`) · enabling commit `30e4b78ee4443e9a0fab187b912d011d25cf4826` · test-alignment `07a754b` · PR #233 merged `c07e4a71b6261f92d05b5bb39c6a5cf5d2c8768f` · `gates.G5.enabled=true` · register `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md`
> **No auto-trigger / daemon / auto-merge / auto-deploy** — called explicitly by operator/QA via CLI (S6)

## 1. Contract — what the G5 gate checks (C1–C9)

| # | Criterion | Gate check (deterministic, no network) |
|:-:|:--|:--|
| C1 | Entry: G4 passed | `scripts/sdlc-transition.py validate` replay → `cursor == test` + last active gate == G4 |
| C2 | Entry: red→green | QA verdict record has `red {commit, command, log, exit_code≠0}` + `green {commit, log, exit_code=0}` · log files exist + sha256 match · git: red is ancestor of green and head, commits exist in repo |
| C3 | Exit: CI green | facts of head: `pr` matches · `head_sha == --head` · `state == open` · `base_ref == main` · every `gates.G5.required_checks` check has `conclusion == success` + matching `app_id` · facts carry `command` + `timestamp` + `collected_by` (I6) |
| C4 | Locked tests | reuse `scripts/validate-locked-diff.py::evaluate_changes(changed_files, labels)` — changed files + PR labels come from facts |
| C5 | Evidence bundle | `SHA256SUMS.txt` verifies (all lines, containment, sha match) + required files per `gates.G5.required_evidence` are present and listed in `SHA256SUMS.txt` |
| C6 | Security hard-block | structured CyberSec security record: `verdict == pass` + `unresolved_high_critical == 0`; veto / unresolved High-Critical blocks unless a valid Owner waiver (M5) exists |
| C7 | Maker ≠ checker | QA verdict record: verifier role `qa`, maker role `engineering`, `verifier.id != maker.id`, `verdict == pass`, binding `intent` / `gate` / `head_sha` / `spec_version` · entry `actor.role=engineering`, `checker[].role=qa`, records non-null (M4) |
| C8 | Enabled + pinned sha (I2) | `gates.G5.enabled == true` · gate + writer sha256 == `docs/runbooks/rehearsal-manifest.json` automation pins · config/manifest missing/unreadable/invalid → **exit 2** |
| C9 | Failure audit (M1) | every `--apply` that evaluates non-pass → **must** append a schema v1 attempt via `append-attempt` (no skip option; attempt write failure → exit ≠ 0, no proceed) |

Every criterion is fail-closed: missing/unreadable/hash mismatch/insufficient data = **not passed**.
Config/disabled/pinned-mismatch (exit 2) is a runtime precondition failure — it does **not** evaluate and does **not** write an attempt.

## 2. CLI

```bash
python3 scripts/sdlc-gate.py g5 \
  --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g5-facts-<ts>.json \
  --head <40-hex head sha> \
  [--pr <number>] \
  [--apply | --dry-run]          # default --dry-run (no state change)
  [--config config/sdlc-loop.json] \
  [--invoked-by qa]              # canonical identity recorded in automation.invoked_by
  [--repo-root <repo>]           # git ancestry / locked-tests manifest root
  [--qa-record <path>] [--security-record <path>] [--waiver <path>]
  [--now <YYYY-MM-DD|ISO>]       # test/harness only — requires SOLOCORP_SDLC_TEST_ONLY=1
```

- **Default = dry-run**: assessment JSON printed to stdout; no assessment/attempt/transition files written.
- **`--apply`**: writes `automation/g5-assessment-<ts>.json` then:
  - pass → `scripts/sdlc-transition.py append` (schema v1 transition, `recorded_by: writer`, `automation.name=sdlc-gate-g5`, `version=0.1.0`, `script_sha256`, `invoked_by`, `attempts_log_sha256`, `prior_attempts[]`, record pointers)
  - blocked → `scripts/sdlc-transition.py append-attempt` (schema v1 attempt, `verdict: blocked`, findings, inputs, assessment pointer) — **forced, fail-closed**
  - writer failure → exit 2 (no partial audit assumption)
- **Exit codes:** `0` pass · `1` evaluation blocked · `2` config/pin/usage/unreadable (fail-closed).
- **`--now`** is test/harness only: requires env `SOLOCORP_SDLC_TEST_ONLY=1`, otherwise exit 2 (same rule as the writer).
- **Records:** gate discovers `records/g5-qa-verdict*.json` and `records/g5-security*.json` under the intent dir (exactly one each); explicit `--qa-record` / `--security-record` override. Ambiguous/missing files fail closed.
- **Waiver input:** `--waiver <json>` or facts field `"waiver": {…}`.
- **No network:** facts are collected in a separate operator/QA step (S4). The gate itself never calls `gh`/HTTP.

## 3. Step 1 — collect facts (operator/QA, separate from gate — S4)

Collect from GitHub CLI and save **inside the intent dir** as `automation/g5-facts-<timestamp>.json` (record the command + timestamp + collector; do not include env/headers/raw PR body — I7):

```bash
gh pr view <n> --json state,baseRefName,headRefOid,labels,files,number,url
gh api repos/Dr-SoloDev/axis-framework/commits/<head_sha>/check-runs --jq '.check_runs[] | {name, conclusion, app_id: .app.id}'
gh api repos/Dr-SoloDev/axis-framework/branches/main/protection --jq '.required_status_checks.checks'
```

Facts schema v1 (required fields — I6):

```json
{
  "schema_version": 1,
  "intent": "INT-YYYYMMDD-NN",
  "gate": "G5",
  "collected_by": "qa",
  "command": "gh pr view … && gh api …/check-runs",
  "timestamp": "2026-12-15T06:05:00Z",
  "pr": 231,
  "head_sha": "<40-hex>",
  "state": "open",
  "base_ref": "main",
  "labels": [],
  "changed_files": ["scripts/sdlc-gate.py"],
  "ci_run": 49490000001,
  "checks": [
    {"name": "Tests + Coverage Gate", "conclusion": "success", "app_id": 15368}
  ],
  "branch_protection": {
    "base_ref": "main",
    "required_checks": [
      {"context": "Tests + Coverage Gate", "app_id": 15368}
    ]
  }
}
```

- `checks[]` entries must carry `name`, `conclusion`, `app_id` (I6).
- `branch_protection.required_checks[]` carries `{context, app_id}` from the live branch protection snapshot. **I3:** `gates.G5.required_checks` in `config/sdlc-loop.json` must equal the branch protection required-check contexts (set equality); COO verifies equality + stores the snapshot in `PHASE4-REGISTER.md` at sign-off. The gate re-checks equality against the snapshot in facts and blocks on mismatch.
- `facts` must resolve inside the intent dir (required by attempt `inputs.facts` pointer rules).
- PR state must be `open`, `base_ref` must be `main`, `facts.head_sha` must equal `--head`; `facts.pr` must match `--pr` when given.

## 4. Step 2 — evidence bundle + QA verdict record

Required evidence files (`gates.G5.required_evidence` — all listed in `SHA256SUMS.txt` with matching sha256; relative paths only, no `..`, no absolute, no symlink escape):

`spec.md` · `plan.md` · `SHA256SUMS.txt` · `qa_verdict_record` (`records/g5-qa-verdict-*.json`) · `security_record` (`records/g5-security-*.json`) · `red_log` · `green_log` · `ci_facts` (facts file) · `pr_commit_ref` (facts carries `pr` + `head_sha`)

Generate `SHA256SUMS.txt` from the intent dir:

```bash
cd bus/evidence/sdlc-loop/<INTENT>
sha256sum spec.md plan.md logs/g5-red.log logs/g5-green.log \
  records/g5-qa-verdict-<date>.json records/g5-security-<date>.json \
  automation/g5-facts-<ts>.json > SHA256SUMS.txt
```

**QA verdict record** (`records/g5-qa-verdict-<date>.json`) — review-record v1 + G5 red/green (see `docs/templates/loop/review-record.md` / `.schema.json`):

```json
{
  "schema_version": 1,
  "intent": "INT-YYYYMMDD-NN",
  "gate": "G5",
  "verifier": {"id": "qa", "role": "qa"},
  "maker": {"id": "engineering-changful", "role": "engineering"},
  "verdict": "pass",
  "head_sha": "<40-hex>",
  "spec_version": "vX.Y",
  "checked_at": "YYYY-MM-DDTHH:MM:SSZ",
  "findings": {"blocking": 0, "non_blocking": 0, "items": []},
  "artifacts": [{"path": "logs/g5-green.log", "sha256": "<64-hex>"}],
  "red": {
    "commit": "<40-hex>",
    "command": "<command that failed>",
    "log": {"path": "logs/g5-red.log", "sha256": "<64-hex>"},
    "exit_code": 1
  },
  "green": {
    "commit": "<40-hex>",
    "log": {"path": "logs/g5-green.log", "sha256": "<64-hex>"},
    "exit_code": 0
  }
}
```

- `verifier` (checker = qa) and `maker` must be canonical identities from `config/sdlc-identities.json`; role must match registry and `gate_roles.G5`; `verifier.id != maker.id`.
- `verdict` must be exactly `pass` (gate rejects `pass-with-notes` / `needs-fix` / `veto`).
- `red.commit` must be an ancestor of `green.commit` and `--head`; commits must exist in the repo (`--repo-root`).
- Validate standalone: `python3 scripts/sdlc-transition.py validate-record --file records/g5-qa-verdict-<date>.json`.

**CyberSec security record** (`records/g5-security-<date>.json`) — review-record v1, `verifier {id: cybersec-sai, role: cybersec}`, `maker`, `verdict` (`pass` / `veto` / …), `severity_max`, `unresolved_high_critical` (int ≥ 0), binding `intent`/`gate`/`head_sha`/`spec_version`.

- Pass requires `verdict == pass` **and** `unresolved_high_critical == 0`.
- `verdict == veto` or `unresolved_high_critical > 0` blocks unless a valid Owner waiver (M5) is supplied.

**Waiver (M5)** — `approval` object shape; security waiver approver role must be `owner`:

```json
{
  "type": "waiver",
  "approver": "owner-dr-solodev",
  "reason": "accepted risk by Owner",
  "expires_at": "YYYY-MM-DD",
  "scope": "G5 security veto",
  "ref": {"path": "records/waiver-owner-YYYY-MM-DD.md", "sha256": "<64-hex>"}
}
```

Missing `approver`/`reason`/`expires_at`, invalid date, expired (`expires_at < evaluation date UTC`), non-Owner approver, or a `ref` sha mismatch → **blocked, fail-closed**. `ref` must resolve inside the intent dir.

## 5. Step 3 — run the gate

```bash
# dry-run first (default): prints assessment JSON, writes nothing
python3 scripts/sdlc-gate.py g5 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g5-facts-<ts>.json \
  --head <head_sha> --pr <n>

# apply (only after dry-run looks right)
python3 scripts/sdlc-gate.py g5 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g5-facts-<ts>.json \
  --head <head_sha> --pr <n> --apply --invoked-by qa
```

Flow: assessment report `automation/g5-assessment-<ts>.json` → pass: transition appended via writer (includes `prior_attempts[]` + `automation.attempts_log_sha256`; assessment carries the same `prior_attempts[]`) → blocked: attempt appended via `append-attempt` (`attempt_id <INTENT>-G5-<n>`, sequential max+1; repeated invocation gets a new attempt id, never dedup) → check with `python3 scripts/sdlc-transition.py validate --intent-dir <INTENT>` (exit 0).

Cross-link chain: transition pass entry → assessment report hash → `prior_attempts[] {attempt_id, entry_sha256}` → attempt entries in `automation/gate-attempts.jsonl`.

## 6. Audit trail (M1)

- **SDLC audit trail = `transitions.jsonl` (state transitions) + `automation/gate-attempts.jsonl` (gate evaluation verdicts)** — append-only JSONL in the same intent dir, same retention (Q12), not pushed to git (Q4).
- Writer-only: both files written only by `scripts/sdlc-transition.py` (`flock` + `O_APPEND` + `fsync` + validate-before-append, append-only).
- Transitions verdict enum = `{pass, superseded}` · attempts verdict enum = `{fail, blocked, error}`.
- `--apply` non-pass **always** writes an attempt; there is no `--no-attempt`/skip flag. Attempt write failure → exit ≠ 0 and no proceed.
- Missing/unreadable/corrupt attempts log in validate mode → fail-closed.

## 7. Pinned sha self-check (I2 / P4-5)

- Before evaluating anything, the gate loads `config/sdlc-loop.json`, resolves `rehearsal_manifest`, and compares:
  - `scripts/sdlc-gate.py` sha256 vs manifest `automation` entry
  - `scripts/sdlc-transition.py` sha256 vs manifest `automation` entry
- Missing/unreadable/invalid manifest, missing pin, or sha mismatch → **exit 2** (no attempt, no transition). Same for missing/unreadable config or `gates.G5.enabled != true` (exit 2).
- Changing `scripts/sdlc-gate.py` / `scripts/sdlc-transition.py` / config → flag back to `false` + re-rehearse + update manifest sha + hook tests red→green + COO sign-off ใหม่ before re-enable (P4-5 policy: `docs/runbooks/ROLLBACK-REHEARSAL-POLICY.md`).

## 8. Disable / rollback / correction

| Level | Action | Evidence |
|:--|:--|:--|
| Disable (immediate) | set `gates.G5.enabled: false` in `config/sdlc-loop.json` (commit) → gate refuses `--apply` exit 2 | commit hash + run confirming exit 2; append register note (no sign-off needed — safe direction) |
| Revert | `git revert <automation commit>` (additive files, no migration; transitions untouched) | revert commit + CI green |
| Correct wrong entry | append `verdict: "superseded"` + `supersedes {sha256}` pointing at the same-gate pass line via writer → replay restores `cursor = test`; then re-run gate manually | writer validate + replay check + notify COO (S2) + register note |
| Rehearsal | dry-run fixture (no append) → enable → pass → append → disable → exit 2 → pinned mismatch → exit 2 → supersede replay → state restored → re-enable | `bus/evidence/sdlc-loop/phase4/G5/hook-tests/` exit codes |

## 9. Roles / identity (M4)

- `config/sdlc-identities.json` canonical ids + aliases + roles. Writer resolves alias → canonical; entry must use canonical ids.
- `gate_roles.G5` in `config/sdlc-loop.json`: maker `engineering`, checker `qa`.
- Gate enforces on the QA verdict record: `maker.role ∈ maker_roles`, `verifier.role ∈ checker_roles`, `verifier.id != maker.id`; roles must match the registry. Semantic drift (e.g. `actor.role=qa` at G5) is rejected.
- Gate does **not** create a verdict: QA writes the QA verdict record; CyberSec writes the security record; the gate only verifies + records. What remains judgment (not automated): QA verdict content, locked-test `test-change` approval, security High/Critical judgment + Owner waiver, plan deviations, G6 review/CyberSec sign-off, G7 human approval.

## 10. Reviewer checklist — evidence hygiene (I7)

- [ ] No secrets/tokens/PII in records, attempts, assessment reports, facts or findings (FOUNDATION §4.2; `docs/API-KEY-PROTECTION.md`)
- [ ] Facts store only derived fields (head/pr/state/labels/changed_files/checks + app_id); no env/headers/raw PR body
- [ ] `actor.id ∉ checker ids` · canonical ids · roles match `gate_roles.G5`
- [ ] Automated G5 pass has non-null `actor.record` / `checker[].record` + structured QA record + valid security record
- [ ] Artifact/facts/record sha256 match · paths stay inside the intent dir (no `..`/absolute/symlink escape)
- [ ] Waiver (if any) has `approver` (Owner) + `reason` + `expires_at` (not expired) + valid `ref`
- [ ] `gates.G5.enabled` remains `false` in the implementation PR; enabling is a separate commit/PR after COO sign-off (I4)

## 11. Status / evidence

- **Status: N=1 / G5 ENABLED (2026-12-15).** COO-SIGNOFF `2026-12-15T09:06:30Z` · independent review `bus/evidence/sdlc-loop/phase4/G5/coo-review-2026-12-15.md` sha256 `c15e696dd185c094975a41dc18dce75f0fe6ca9e8efa797bc889bfa3edc2451a`.
- Implementation: commits `773ad74` (red) → `e809d99` (green) → `a60e9e7` (docs/config) · enabling commit `30e4b78ee4443e9a0fab187b912d011d25cf4826` (`gates.G5.enabled: false → true`, only `config/sdlc-loop.json`) · test-alignment `07a754b6038b6f675bd4e6b290b872ea275b582c` · PR #233 merged as `c07e4a71b6261f92d05b5bb39c6a5cf5d2c8768f`.
- **`gates.G5.enabled = true`** in `config/sdlc-loop.json` (G6/G7/G8 remain `false`).
- Register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=1 row + COO-SIGNOFF + ENABLED entry (append-only).
- Hook tests: `tests/test_sdlc_gate_g5.py` (hermetic tmp fixtures, no network, no skips/xfails) — red→green logs + commit-order proof in `bus/evidence/sdlc-loop/phase4/G5/hook-tests/`.

*INT-20261215-03 · spec v0.1 (approved 2026-12-15) · plan v0.1*
