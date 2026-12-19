# SDLC Gate G4 (build → test) — N=2 Runbook

> **Intent:** INT-20261219-01 · **Spec:** v0.1 (approved 2026-12-19, sha256 `6718a0e092bb9700a295c66e6ee92ec71725040b997cee9a86025adb64e44358`) · **Plan:** v0.1 (pinned sha256 `3b481b8327578e495349f154e0ad9f41e4ad1a918dd9917d16a53c1aabb9bf14`)
> **Authority:** `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §2.2 (G4 row) / §4.1 (build row) · `PHASE4-PLAN-v0.2-2026-12-15.md` §2.1/§2.3/§3.4/§4 · `PHASE4-N2-CEO-DECISION-2026-12-19.md` (CEO accepted-risk + compensating controls) · `records/g2-cybersec-review-2026-12-19.md` (F1–F7) · N=1 precedent `docs/runbooks/sdlc-gate-g5.md`
> **Status:** **N=2 ENABLED (2026-12-19)** — COO-SIGNOFF `2026-12-19T12:53:13Z` (review sha256 `a8fd6bd7ea71063ce2ff1b6bf372b0603bb220dbf4b623bd68dd3feb8637317f`) · enabling commit `fa7204038bfb73ae41cdb27157c3011cff080003` · test-alignment `8703a839` · PR #236 merged `b3bb8649bfc27788e3d4e72da21d3185f422a81d` · `gates.G4.enabled=true` + `gates.G5.enabled=true` (re-enabled, CEO decision 2026-12-19) · register `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md`
> **No auto-trigger / daemon / auto-merge / auto-deploy** — called explicitly by operator/QA via CLI (S6)

## 1. Contract — what the G4 gate checks (C1–C9)

| # | Criterion | Gate check (deterministic, no network) |
|:-:|:--|:--|
| **C1** | Entry: G3 passed + cursor `build` | `scripts/sdlc-transition.py validate --intent-dir <intent>` exit 0 (transitions + attempts + cross-links) · `legacy != true` · `cursor == "build"` · last active gate == `G3` pass |
| **C2** | Exit (a)+(b): scope/deviations + self-test | QA acceptance record (§4): `scope.plan_match == true` → `deviations == []`; `plan_match == false` → ≥1 deviation, each with non-empty `id`/`summary`, unique `id`, `recorded_in {path, sha256}` inside intent dir + sha match, `approved_by {id, role}` canonical identity with registry role `cto` · `self_test {command, commit, exit_code, log}`: command non-empty · `exit_code == 0` (int, not bool) · `commit` 40-hex exists in repo (`git cat-file -e <sha>^{commit}`) and is ancestor-or-equal of `--head` · `log {path, sha256}` inside intent dir + sha match |
| **C3** | Exit (c) + I6: PR open + facts binding | facts `automation/g4-facts-*.json` (inside intent dir): required 14 fields (`schema_version`, `intent`, `gate`, `pr`, `head_sha`, `state`, `base_ref`, `labels`, `changed_files`, `checks`, `command`, `timestamp`, `collected_by`, `branch_protection`) · `schema_version == 1` · `intent == intent dir name` · `gate == "G4"` · `head_sha` 40-hex == `--head` · `pr` positive int (== `--pr` when given) · `state == "open"` · `base_ref == "main"` · `command` non-empty · `timestamp` ISO-8601 UTC (`Z`) · `collected_by` **canonical-only** (alias-only → `I6_COLLECTED_BY`) · `labels`/`changed_files` string arrays · `checks` non-empty array `{name, conclusion, app_id}` (app_id positive int, not bool) · `branch_protection.required_checks` array `{context, app_id}` |
| **C4** | Compensating control P4-3 (CEO accepted-risk): `PR Intent / Spec Check` | `facts.checks` has ≥1 entry named `PR Intent / Spec Check` · **every** entry of that name has `conclusion == "success"` · `app_id == 15368` (constant in pinned script) |
| **C5** | Compensating controls P4-2: veto label + build secret scan | `facts.labels` must **not** contain `security-veto` (immediate block — **no waiver path**) · QA record `secret_scan {command, commit, exit_code, log}`: command non-empty · `exit_code == 0` · `commit` 40-hex exists + ancestor-or-equal `--head` · `log {path, sha256}` inside intent dir + sha match |
| **C6** | Evidence bundle | `spec.md` (single `**Spec version:** vX.Y` header) + `plan.md` exist in intent dir · `SHA256SUMS.txt` verifies every line (`^([0-9a-f]{64})\s+\*?(.+)$`): relative paths only, no `..`/absolute, no symlink escape, file exists, sha match · every token in `gates.G4.required_evidence` resolves to a file inside the intent dir and appears in `SHA256SUMS.txt` |
| **C7** | Maker ≠ checker (M4) | QA acceptance record discovery: default `records/g4-qa-accept*.json` — exactly 1 (0 missing, >1 ambiguous; `--qa-record` override must be inside intent dir) · JSON object · writer `validate-record` exit 0 · `verifier.id` canonical + role `qa` ∈ `gate_roles.G4.checker_roles` · `maker.id` canonical + role `engineering` ∈ `gate_roles.G4.maker_roles` · `verifier.id != maker.id` · `verdict == "pass"` · `findings.blocking == 0` · binding `intent`, `gate == "G4"`, `head_sha == --head`, `spec_version == approved spec version` |
| **C8** | Enabled + pinned sha self-check (I2) | `config/sdlc-loop.json`: `gates.G4.enabled is true` · `gates.G4.required_evidence` non-empty array of allowed tokens · `gate_roles.G4` maker/checker lists non-empty · sha256(`scripts/sdlc-gate.py`) and sha256(`scripts/sdlc-transition.py`) == `docs/runbooks/rehearsal-manifest.json` `automation[].sha256` · config/manifest missing/unreadable/bad JSON/bad schema/missing pin/disabled/mismatch → **exit 2** (no evaluation, no attempt, no transition) |
| **C9** | Failure audit (M1) | Every `--apply` that evaluates non-pass → must append schema v1 attempt (`attempt_id <INTENT>-G4-<n>` sequential max+1, `verdict: "blocked"`, findings, `inputs {facts, head_sha, pr}`, `assessment_report`, `automation`, `actor`, `checker`, `artifacts`) via `scripts/sdlc-transition.py append-attempt` · no skip flag · attempt write failure → exit ≠ 0 (exit 2) and no proceed · exit-2 config/pin failures are not evaluations (no attempt written) |

Every criterion is **fail-closed**: missing / unreadable / hash mismatch / insufficient data = **not passed**.
G4 does **not** enforce locked-tests diff or the full CI required-checks list (those are G5 exit criteria). G4 has **no waiver path**.

## 2. CLI

```bash
python3 scripts/sdlc-gate.py g4 \
  --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g4-facts-<ts>.json \
  --head <40-hex head sha> \
  [--pr <number>] \
  [--apply | --dry-run]          # default --dry-run (no state change)
  [--config config/sdlc-loop.json]
  [--invoked-by qa]              # canonical identity → automation.invoked_by
  [--repo-root <repo>]           # git commit existence/ancestry
  [--qa-record <path>]           # override; default exactly one records/g4-qa-accept*.json
  [--now <YYYY-MM-DD|ISO>]       # test/harness only — requires SOLOCORP_SDLC_TEST_ONLY=1
```

- **Default = dry-run**: assessment JSON printed to stdout; no assessment/attempt/transition files written.
- **`--apply`**: writes `automation/g4-assessment-<ts>.json` then:
  - pass → `scripts/sdlc-transition.py append` (schema v1 transition: `gate: "G4"`, `from: "build"`, `to: "test"`, `verdict: "pass"`, `actor.record`/`checker[].record` = QA accept record, `security_record: null`, `approval: null`, `refs {pr, head, ci_run}`, `automation {name: "sdlc-gate-g4", version: "0.1.0", script_sha256, invoked_by, attempts_log_sha256}`, `prior_attempts[]`, `supersedes: null`)
  - blocked → `scripts/sdlc-transition.py append-attempt` (`attempt_id <INTENT>-G4-<n>`, `verdict: "blocked"`, findings, inputs, assessment pointer) — **forced, fail-closed**
  - writer failure → exit 2 (no partial audit assumption)
- **Exit codes:** `0` pass · `1` evaluation blocked · `2` config/pin/usage/unreadable (fail-closed).
- **No `--waiver` / `--security-record`** → argparse unknown option → exit 2 (G4 has no waiver path).
- **No network:** facts are collected in a separate operator/QA step (S4).

## 3. Step 1 — collect facts (operator/QA, separate from gate — S4)

Collect from GitHub CLI and save **inside the intent dir** as `automation/g4-facts-<timestamp>.json`. Record command + timestamp + collector. Keep **derived fields only** — no env, headers, or raw PR body (I7).

```bash
gh pr view <n> --json state,baseRefName,headRefOid,labels,files,number,url
gh api repos/Dr-SoloDev/axis-framework/commits/<head_sha>/check-runs \
  --jq '.check_runs[] | {name, conclusion, app_id: .app.id}'
gh api repos/Dr-SoloDev/axis-framework/branches/main/protection \
  --jq '.required_status_checks.checks'
```

Facts schema v1 (required fields — I6):

```json
{
  "schema_version": 1,
  "intent": "INT-20261219-01",
  "gate": "G4",
  "collected_by": "qa",
  "command": "gh pr view <n> --json state,baseRefName,headRefOid,labels,files,number,url; gh api repos/Dr-SoloDev/axis-framework/commits/<head>/check-runs --jq '.check_runs[] | {name, conclusion, app_id: .app.id}'; gh api repos/Dr-SoloDev/axis-framework/branches/main/protection --jq '.required_status_checks.checks'",
  "timestamp": "2026-12-19T06:05:00Z",
  "pr": 240,
  "head_sha": "<40-hex lowercase>",
  "state": "open",
  "base_ref": "main",
  "labels": [],
  "changed_files": ["scripts/sdlc-gate.py", "scripts/sdlc-transition.py", "tests/test_sdlc_gate_g4.py"],
  "ci_run": 49515155529,
  "checks": [
    {"name": "PR Intent / Spec Check", "conclusion": "success", "app_id": 15368},
    {"name": "Security Veto Label Check", "conclusion": "success", "app_id": 15368},
    {"name": "Tests + Coverage Gate", "conclusion": "success", "app_id": 15368}
  ],
  "branch_protection": {
    "base_ref": "main",
    "required_checks": [
      {"context": "Tests + Coverage Gate", "app_id": 15368},
      {"context": "Config Lint (skills / agents / permissions)", "app_id": 15368},
      {"context": "App smoke (ubuntu-latest)", "app_id": 15368},
      {"context": "CodeQL", "app_id": 57789}
    ]
  }
}
```

**Rules (CyberSec F3/F4/F6 + CEO accepted-risk 2026-12-19):**

- **Collect facts immediately before `--apply`** (fresh snapshot) and reviewer live-checks PR state/labels/head at apply time. The gate enforces format/binding only — no TTL window in v0.1 (F4 documented limitation → future spec).
- `collected_by` must be a **canonical** identity from `config/sdlc-identities.json` (alias-only rejected → `I6_COLLECTED_BY`).
- `PR Intent / Spec Check` (C4) must be present with `conclusion == "success"` and `app_id == 15368`; `facts.checks` `app_id` values come from check-runs.
- **Never** include `security-veto` in labels (C5 block, no waiver). If a label is a false positive → remove the label and **re-collect facts** (that is not a waiver; F6).
- `facts` must resolve inside the intent dir (`automation/g4-facts-*.json`).
- **Residual (F3, carry-over N=1):** `PR Intent / Spec Check` is a workflow check-name that a PR editing `.github/workflows/**` could spoof. Reviewer checklist flags `.github/workflows/**` in `facts.changed_files` and verifies live; tracked with OQ-P4-3 (Owner required-check tightening). Not a gate block in N=2.

## 4. Step 2 — evidence bundle + QA acceptance record

`gates.G4.required_evidence` (8 tokens — all listed in `SHA256SUMS.txt` with matching sha256; relative paths only, no `..`, no absolute, no symlink escape):

| token | resolves to (inside intent dir) | source |
|:------|:--------------------------------|:-------|
| `spec.md` | `spec.md` | literal |
| `plan.md` | `plan.md` | literal |
| `SHA256SUMS.txt` | `SHA256SUMS.txt` | literal (exists + every line verified) |
| `qa_accept_record` | `records/g4-qa-accept*.json` (discovered record) | QA acceptance record |
| `self_test_log` | `qa_record.self_test.log.path` | QA record |
| `secret_scan_log` | `qa_record.secret_scan.log.path` | QA record |
| `g4_facts` | `automation/g4-facts-*.json` | facts |
| `pr_commit_ref` | facts rel path (facts carries `pr` + `head_sha`) | facts |

Generate `SHA256SUMS.txt` from the intent dir:

```bash
cd bus/evidence/sdlc-loop/<INTENT>
sha256sum spec.md plan.md logs/g4-self-test.log logs/g4-secret-scan.log \
  records/g4-qa-accept-<date>.json automation/g4-facts-<ts>.json > SHA256SUMS.txt
```

**QA acceptance record** (`records/g4-qa-accept-<date>.json`) — review-record v1 + G4 optional blocks (see `docs/templates/loop/review-record.md` / `.schema.json`):

```json
{
  "schema_version": 1,
  "intent": "INT-20261219-01",
  "gate": "G4",
  "verifier": {"id": "qa", "role": "qa"},
  "maker": {"id": "engineering-changful", "role": "engineering"},
  "verdict": "pass",
  "head_sha": "<40-hex lowercase>",
  "spec_version": "v0.1",
  "checked_at": "2026-12-19T10:20:00Z",
  "findings": {"blocking": 0, "non_blocking": 0, "items": []},
  "artifacts": [
    {"path": "logs/g4-self-test.log", "sha256": "<64-hex>"},
    {"path": "logs/g4-secret-scan.log", "sha256": "<64-hex>"}
  ],
  "scope": {"plan_match": true, "deviations": []},
  "self_test": {
    "command": ".venv/bin/python3 -m pytest tests/test_sdlc_gate_g4.py -q",
    "commit": "<40-hex lowercase>",
    "exit_code": 0,
    "log": {"path": "logs/g4-self-test.log", "sha256": "<64-hex>"}
  },
  "secret_scan": {
    "command": "bash scripts/secret-history-scan.sh --current  # masked file:line only (KNOWN_FAKE allowlist)",
    "commit": "<40-hex lowercase>",
    "exit_code": 0,
    "log": {"path": "logs/g4-secret-scan.log", "sha256": "<64-hex>"}
  }
}
```

- `verifier` (checker = `qa`) and `maker` must be **canonical** identities from `config/sdlc-identities.json`; roles must match the registry and `gate_roles.G4` (`engineering` / `qa`); `verifier.id != maker.id`; `verdict == "pass"`; `findings.blocking == 0`.
- Binding: `intent` = intent dir name, `gate == "G4"`, `head_sha == --head`, `spec_version == approved spec version`.
- `self_test.commit` / `secret_scan.commit`: 40-hex commit that exists in the repo and is **ancestor-or-equal** of `--head` (by default: run at `--head` and record `commit == --head`; see §5).

**Scope deviations (`plan_match: false`):**

```json
{
  "scope": {
    "plan_match": false,
    "deviations": [
      {
        "id": "D1",
        "summary": "<non-empty string>",
        "recorded_in": {"path": "plan.md", "sha256": "<64-hex>"},
        "approved_by": {"id": "architect-songsak", "role": "cto"}
      }
    ]
  }
}
```

- Each deviation needs non-empty unique `id` + `summary`, `recorded_in {path, sha256}` resolving inside the intent dir (evidence of where the deviation + approval are recorded), and `approved_by {id, role}` where `id` is canonical and registry role == `cto`.
- `plan_match: true` requires `deviations == []`; `plan_match: false` requires ≥1 deviation.

Validate standalone:

```bash
python3 scripts/sdlc-transition.py validate-record --file records/g4-qa-accept-<date>.json
```

## 5. Self-test + secret-scan evidence rules (CyberSec F1/F2)

- **Run self-test and secret scan at `--head`** and record `commit == --head` as the normal case (F1). If a docs/config-only commit lands after scan/test, the gate's ancestor-or-equal rule still admits it, so the QA acceptance record must explicitly attest the post-scan delta and the reviewer verifies the delta files are outside scan/test scope; `head_sha` binding in C7 is the safety net. Re-run at `--head` is always preferred.
- **Pinned secret-scan command/scanner/scope (F2):** the `secret_scan.command` must state scanner name + version + scope (tracked files at that commit) — use the repo scanner `bash scripts/secret-history-scan.sh --current` (tracked files at HEAD; prints only the first 12 chars, masked). The operator pins the command in the QA record; the reviewer verifies it matches the intended scanner before hashing.
- **KNOWN_FAKE allowlist (false positives):** test fixtures / placeholders / vendored-venv false positives are allowlisted in `KNOWN_FAKE` inside `scripts/secret-history-scan.sh` (reported as ℹ️, never exit 1). Never add a real secret value to `KNOWN_FAKE`; a real finding must stop the loop + rotate (above).
- **Masked output only (F2 / §4.2):** the scan log must contain **file:line references only — never the secret value**. If the scanner finds a secret: **stop the loop**, do not attach the raw log, notify CyberSec + CEO, rotate per `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §4.2, then re-run.
- Logs store only command + (masked) output + exit code (I7).

## 6. Step 3 — run the gate

```bash
# dry-run first (default): prints assessment JSON, writes nothing
python3 scripts/sdlc-gate.py g4 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g4-facts-<ts>.json \
  --head <head_sha> --pr <n>

# apply (only after dry-run looks right)
python3 scripts/sdlc-gate.py g4 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g4-facts-<ts>.json \
  --head <head_sha> --pr <n> --apply --invoked-by qa
```

Flow: assessment report `automation/g4-assessment-<ts>.json` → pass: transition appended via writer (includes `prior_attempts[]` + `automation.attempts_log_sha256`; assessment carries the same `prior_attempts[]`) → blocked: attempt appended via `append-attempt` (`attempt_id <INTENT>-G4-<n>`, sequential max+1; repeated invocation gets a new attempt id, never dedup) → check with `python3 scripts/sdlc-transition.py validate --intent-dir <INTENT>` (exit 0).

Cross-link chain: transition pass entry → assessment report hash → `prior_attempts[] {attempt_id, entry_sha256}` → attempt entries in `automation/gate-attempts.jsonl`.

## 7. Audit trail (M1)

- **SDLC audit trail = `transitions.jsonl` (state transitions) + `automation/gate-attempts.jsonl` (gate evaluation verdicts)** — append-only JSONL in the same intent dir, same retention (Q12), not pushed to git (Q4).
- Writer-only: both files written only by `scripts/sdlc-transition.py` (`flock` + `O_APPEND` + `fsync` + validate-before-append).
- Transitions verdict enum = `{pass, superseded}` · attempts verdict enum = `{fail, blocked, error}`.
- `--apply` non-pass **always** writes an attempt; no `--no-attempt`/skip flag. Attempt write failure → exit ≠ 0 and no proceed.
- Missing/unreadable/corrupt attempts log in validate mode → fail-closed.

## 8. Pinned sha self-check + re-pin procedure (I2 / P4-5 / F5)

- Before evaluating anything, the gate loads `config/sdlc-loop.json`, resolves `rehearsal_manifest`, and compares:
  - `scripts/sdlc-gate.py` sha256 vs manifest `automation` entry
  - `scripts/sdlc-transition.py` sha256 vs manifest `automation` entry
- Missing/unreadable/invalid manifest, missing pin, or sha mismatch → **exit 2** (no attempt, no transition). Same for missing/unreadable config or `gates.G4.enabled != true` (exit 2).
- **Constants live in the pinned gate script (not config):** `PR Intent / Spec Check`, `app_id 15368`, `security-veto` (`G4_PR_INTENT_CHECK`, `G4_PR_INTENT_APP_ID`, `G4_FORBIDDEN_LABEL`).
- **If check name / `app_id` changes at GitHub (F5):** verify live → edit constant in `scripts/sdlc-gate.py` → update `rehearsal-manifest.json` pin → re-run hook tests + rollout rehearsal → **new COO sign-off** before re-enable. Until then the gate blocks (fail-closed, not bypass).
- **Change control:** changing `scripts/sdlc-gate.py` / `scripts/sdlc-transition.py` / config → `gates.G5.enabled` and `gates.G4.enabled` back to `false` + re-rehearse + re-pin + new COO sign-off before re-enable (P4-5; `docs/runbooks/ROLLBACK-REHEARSAL-POLICY.md`).

## 9. Disable / rollback / correction

| Level | Action | Evidence |
|:--|:--|:--|
| Disable (immediate) | set `gates.G4.enabled: false` in `config/sdlc-loop.json` (commit) → gate refuses `--apply` exit 2 | commit hash + run confirming exit 2; append register note (no sign-off needed — safe direction) |
| Revert | `git revert <automation commit>` — additive files, no migration; transitions/attempts untouched | revert commit + CI green |
| Correct wrong entry | append `verdict: "superseded"` + `supersedes {sha256}` pointing at the same-gate pass line via writer → replay restores `cursor = build`; then re-run gate manually | writer validate + replay check + notify COO (S2) + register note |
| Rehearsal | dry-run fixture (no append) → enable → pass → append (cursor test) → disable → exit 2 → pinned mismatch gate/writer → exit 2 → supersede replay → `build` → re-enable apply → `test` → blocked `--apply` → exit 1 + attempt written (`validate-attempts` 0) | `bus/evidence/sdlc-loop/phase4/G4/hook-tests/` exit codes |

## 10. Roles / identity (M4)

- `config/sdlc-identities.json` canonical ids + aliases + roles. Writer/gate enforce canonical ids.
- `gate_roles.G4`: maker `engineering`, checker `qa`.
- Gate enforces on the QA acceptance record: `maker.role ∈ maker_roles`, `verifier.role ∈ checker_roles`, roles match registry, `verifier.id != maker.id`; deviation `approved_by` must be canonical with registry role `cto`.
- **Residual (F7):** identity is role-level (single GitHub account — EX-1 §1.8); the gate verifies canonical ids/roles and evidence hashes, not human authorship. Reviewer checklist + audit trail are the compensating controls.
- Gate does **not** create a verdict: QA writes the acceptance record; the gate only verifies + records. What remains human judgment: scope/plan-match adequacy, test adequacy, deviation approval (`cto`), security High/Critical handling and Owner waiver (at G5/G6 — not G4), G6 review/CyberSec sign-off, G7 human approval.

## 11. Reviewer checklist — evidence hygiene (I7)

- [ ] No secrets/tokens/PII in records, attempts, assessment reports, facts, logs or findings (`docs/API-KEY-PROTECTION.md`; FOUNDATION §4.2)
- [ ] Secret-scan log contains **masked output only** (scanner prints first 12 chars; file:line refs — no secret values); on real find → stop loop + rotate (F2)
- [ ] False positives are test fixtures/placeholders allowlisted in `KNOWN_FAKE` (`scripts/secret-history-scan.sh`) — never a real secret value; command uses `bash scripts/secret-history-scan.sh --current`
- [ ] Self-test/secret-scan ran at `--head` (or post-scan delta is docs/config-only + QA attestation recorded) (F1)
- [ ] Facts collected immediately before `--apply`; reviewer live-checks PR state/labels/head; `collected_by` canonical (F4/F7)
- [ ] Facts store only derived fields (`head/pr/state/base/labels/changed_files/checks+app_id/branch_protection`); no env/headers/raw PR body
- [ ] `PR Intent / Spec Check` success with `app_id 15368`; `security-veto` absent (F5/F6)
- [ ] `facts.changed_files` touching `.github/workflows/**` reviewed for check-name spoofing (F3 residual)
- [ ] `actor.id ∉ checker ids` · canonical ids · roles match `gate_roles.G4`
- [ ] Automated G4 pass has non-null `actor.record` / `checker[].record` = QA acceptance record; `verdict: pass`; `findings.blocking == 0`
- [ ] Deviations have `recorded_in {path, sha256}` + `approved_by` canonical `cto`; reviewer verifies the recorded document (F7)
- [ ] Artifact/facts/record sha256 match · paths stay inside the intent dir (no `..`/absolute/symlink escape)
- [ ] `gates.G4.enabled` remains `false` in the implementation PR; enabling is a separate commit after COO sign-off (I4); `gates.G5.enabled` also `false` until re-enable
- [ ] `SHA256SUMS.txt` verified after all edits (hash every file before hashing into `SHA256SUMS.txt`)

## 12. Boundaries (accepted-risk — N=2 only)

- **CEO accepted-risk 2026-12-19 (N=2 only):** `PR Intent / Spec Check` + `Security Veto Label Check` are not branch-protection required checks; compensating controls C4/C5 enforce them in the gate. **N=3 (G6) must be assessed again** — not inherited.
- **G4 vs G5:** G4 does not enforce locked-tests diff or full CI required-check equality (G5 exit criteria). G4 has no structured CyberSec security record / waiver by design; the `security-veto` label is a tripwire (block, no waiver).
- **F6 optional defense-in-depth (follow-up, not required N=2):** C5 could also require `Security Veto Label Check` check-run success; currently label absence only.
- No auto-trigger/daemon/auto-merge/auto-deploy. Called explicitly by operator/QA via CLI.

## 13. Status / evidence

- **Status: N=2 / G4 ENABLED (2026-12-19).** COO-SIGNOFF `2026-12-19T12:53:13Z` · independent review `bus/evidence/sdlc-loop/phase4/G4/coo-review-2026-12-19.md` sha256 `a8fd6bd7ea71063ce2ff1b6bf372b0603bb220dbf4b623bd68dd3feb8637317f`.
- Implementation: commits `a079c43` (red) → `c984033` (green) → `90eba2d` (docs/config) · enabling commit `fa7204038bfb73ae41cdb27157c3011cff080003` (`gates.G4.enabled: false → true` + `gates.G5.enabled: false → true`, only `config/sdlc-loop.json`) · test-alignment `8703a839db1f5f88221cbd565dd91d41153f1d5d` · PR #236 merged `b3bb8649bfc27788e3d4e72da21d3185f422a81d`.
- **`gates.G4.enabled = true`** and **`gates.G5.enabled = true`** in `config/sdlc-loop.json` (G6/G7/G8 remain `false`).
- Intent: `INT-20261219-01` · spec v0.1 (`6718a0e0…`) · plan v0.1 (`3b481b83…`) · evidence: `bus/evidence/sdlc-loop/phase4/G4/hook-tests/` (hook-red/green, commit-order-proof, rollout-rehearsal, SHA256SUMS) + `bus/evidence/sdlc-loop/INT-20261219-01/logs/`.
- Hook tests: `tests/test_sdlc_gate_g4.py` (hermetic tmp fixtures + tmp git repo, no network, no skips/xfails) · G5 re-rehearsal: `tests/test_sdlc_gate_g5.py` stays green.
- Register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=2 row + COO-SIGNOFF + ENABLED/MERGED entries (N=2 enabled 2026-12-19).

*INT-20261219-01 · spec v0.1 (approved 2026-12-19) · plan v0.1*
