# SDLC Gate G6 (review → deploy) — N=3 Runbook

> **Intent:** INT-20261219-02 · **Spec:** v0.1 (approved 2026-12-19, sha256 `3177251445a1373bf4dcc6227354f12c04fae8fcbf288e8f8fb05a0c40a1a3b4`) · **Plan:** v0.1 (pinned sha256 `730763078f721a410cfa508caac8479c7cc2954041cec84322545c7c549a99d3`)
> **Authority:** `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §2.2 (G6 row) / §2.4 + Q10 (reviewer pool/rotation) / §4.1 · `PHASE4-PLAN-v0.2-2026-12-15.md` §2.1/§2.3/§3.4/§4 · `PHASE4-N3-CEO-DECISION-2026-12-19.md` (N=3 precondition: reviewer flow + veto hook; accepted-risk P4-3 N=3 only) · `records/g2-cybersec-review-2026-12-19.md` (F1–F8) · N=1/N=2 precedents `docs/runbooks/sdlc-gate-g5.md`, `docs/runbooks/sdlc-gate-g4.md`
> **Status:** **N=3 ENABLED (2026-12-19)** — COO-SIGNOFF `ea024ba8d87ff18ad5d917c9a99f382b0be41909f890a6bcafe8e7b4d6bbdd57` · enabling commit `b38ed57ff326765e27e9d5ab1e948ae4956e9338` · alignment `0d13dcb30fcb6a8ca41a9ff822700cd3c0ef186a` · PR #240 merged `b9c859bcbc41dafce7c1f68a90abd7e11b9b34ad` · `gates.G4.enabled=true` + `gates.G5.enabled=true` + `gates.G6.enabled=true` · register `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md`
> **No auto-trigger / daemon / auto-merge / auto-deploy** — called explicitly by operator/QA via CLI (S6)

## 1. Contract — what the G6 gate checks (C1–C9)

| # | Criterion | Gate check (deterministic, no network) |
|:-:|:--|:--|
| **C1** | Entry: G5 passed + cursor `review` | `scripts/sdlc-transition.py validate --intent-dir <intent>` exit 0 (transitions + attempts + cross-links) · `legacy != true` · `cursor == "review"` · last active gate == `G5` pass |
| **C2** | Exit: reviewer flow (≥1 independent reviewer) | Reviewer records `records/g6-review*.json` (default all discovered; `--reviewer-record <path>` repeatable override — **must enumerate every discovered `records/g6-review*.json`**, else `C2_REVIEWER_RECORD_EXTRA`) · each: review-record v1 writer `validate-record` exit 0 · `gate == "G6"` · `intent` == intent dir name · `head_sha == --head` · `spec_version` == approved · `verifier.id` canonical + registry role `reviewer` ∈ `gate_roles.G6.checker_roles` · `maker.id` canonical + role `engineering` (author) · `verifier.id != maker.id` · `verdict == "pass"` · `findings.blocking == 0` · `risk ∈ {"standard","high"}` required · distinct reviewer ids ≥ `max(gates.G6.min_reviewers, 2 if any reviewer risk == "high" else 1)` · all records pass (all-or-nothing) |
| **C3** | Exit + I6 facts binding + I3 required checks | facts `automation/g6-facts-*.json` (inside intent dir): 14 required fields · `schema_version == 1` · `intent == intent dir name` · `gate == "G6"` · `head_sha` 40-hex == `--head` · `pr` positive int (== `--pr` when given) · `state == "open"` · `base_ref == "main"` · `command` non-empty · `timestamp` ISO-8601 UTC (`Z`) · `collected_by` **canonical-only** · `labels`/`changed_files` string arrays · `checks` non-empty array `{name, conclusion, app_id}` · `branch_protection.required_checks` array `{context, app_id}` · **I3:** set `gates.G6.required_checks` == facts.branch_protection contexts (unique, equal length) · every required check present · every entry `conclusion == "success"` · `app_id` matches snapshot expected |
| **C4** | Compensating control P4-3 (CEO accepted-risk N=3) | `facts.checks` has ≥1 `PR Intent / Spec Check` · **every** entry of that name `conclusion == "success"` · `app_id == 15368` (constant in pinned script) |
| **C5** | Veto hook + Owner waiver (M5) | **CyberSec security record mandatory** (`records/g6-security*.json`, exactly 1; `--security-record` override inside intent dir): writer `validate-record` exit 0 · `gate == "G6"` · `intent`/`head_sha == --head`/`spec_version` bindings · `verifier.id` canonical + registry role `cybersec` · `maker` canonical role `engineering` · `severity_max` + `unresolved_high_critical` (writer shape) · clean = `verdict == "pass" && unresolved_high_critical == 0` · not clean → block (`C5_SECURITY_VETO` / `C5_UNRESOLVED_HIGH_CRITICAL` / `C5_SECURITY_NOT_PASS`) **unless** a valid Owner waiver (M5) is supplied → suppresses **only** the clean-predicate findings on a valid bound record (never missing/ambiguous/invalid/role/binding findings; never reviewer/min-reviewers/label/facts/evidence/config) · `facts.labels` containing `security-veto` → `C5_VETO_LABEL_PRESENT` **immediate block, no waiver** |
| **C6** | Evidence bundle | `spec.md` (single spec-version header) + `plan.md` exist · `SHA256SUMS.txt` verifies every line (relative only, no `..`/absolute/symlink escape, file exists, sha match) · every token in `gates.G6.required_evidence` resolves inside intent dir and appears in `SHA256SUMS.txt` (token `reviewer_record` = **every** reviewer record in effect; all must be in sums) |
| **C7** | Maker ≠ checker (M4) + transition contract + audit-log guard | transition actor canonical `qa` (role `qa` ∈ `gate_roles.G6.maker_roles`), `actor.id ∉ checker ids` · `checker[]` = all reviewer records (role `reviewer`) + cybersec record (role `cybersec`), records non-null · reviewer ids distinct among themselves + ≠ cybersec id + ≠ actor `qa` · record `verifier.id != maker.id` · audit-log guard: **no `artifacts[]` / waiver `approval.ref` may point at mutable audit logs** (`transitions.jsonl`, `gate-attempts.jsonl` — raw suffix/name AND normalized resolved path) → `C7_AUDIT_LOG_ARTIFACT` |
| **C8** | Enabled + pinned sha self-check (I2) | `config/sdlc-loop.json`: `gates.G6.enabled is true` · `gates.G6.min_reviewers` absent (=1) or int ≥1 (not bool) · `gates.G6.required_checks` non-empty unique string array · `gates.G6.required_evidence` non-empty allowed-token array · `gate_roles.G6` maker/checker lists non-empty · sha256(`scripts/sdlc-gate.py`) + sha256(`scripts/sdlc-transition.py`) == `docs/runbooks/rehearsal-manifest.json` pins · config/manifest/facts missing, unreadable, bad JSON/schema, pin missing, disabled, mismatch → **exit 2** (no evaluation, no attempt, no transition) |
| **C9** | Failure audit (M1) | Every `--apply` that evaluates non-pass → must append schema v1 attempt (`attempt_id <INTENT>-G6-<n>` sequential max+1, `verdict: "blocked"`, findings, `inputs {facts, head_sha, pr}`, `assessment_report`, `automation`, `actor {qa,qa,null}`, `checker` reviewer+cybersec placeholders/records, `artifacts [assessment, facts]`) via `scripts/sdlc-transition.py append-attempt` · no skip flag · attempt write failure → exit 2 no proceed · config/pin exit 2 is not an evaluation (no attempt) |

Every criterion is **fail-closed**: missing / unreadable / hash mismatch / insufficient data = **not passed**.
G6 does **not** check locked-tests diff (G5 exit criterion). G4 has no waiver; G6 waiver (M5) is Owner-only and security-record-only.

## 2. CLI

```bash
python3 scripts/sdlc-gate.py g6 \
  --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g6-facts-<ts>.json \
  --head <40-hex head sha> \
  [--pr <number>] \
  [--apply | --dry-run]              # default --dry-run (no state change)
  [--config config/sdlc-loop.json]
  [--invoked-by qa]                  # canonical identity → automation.invoked_by
  [--repo-root <repo>]               # git repo check (no extra ancestry requirement)
  [--reviewer-record <path>]...      # repeatable; override default all records/g6-review*.json
  [--security-record <path>]         # override; default exactly one records/g6-security*.json
  [--waiver <path>]                  # valid Owner waiver JSON (or facts.waiver)
  [--now <YYYY-MM-DD|ISO>]           # test/harness only — requires SOLOCORP_SDLC_TEST_ONLY=1
```

- **Default = dry-run**: assessment JSON printed to stdout; no assessment/attempt/transition written.
- **`--apply`**: writes `automation/g6-assessment-<ts>.json` then:
  - pass → `scripts/sdlc-transition.py append` (schema v1 transition `gate: "G6"`, `review → deploy`, `verdict: "pass"`, `actor {qa, qa, <first reviewer record ptr>}`, `checker [reviewers…, cybersec]`, `security_record` ptr, `approval` = valid Owner waiver or null, `refs {pr, head, ci_run}`, `automation {name:"sdlc-gate-g6", version:"0.1.0", script_sha256, invoked_by, attempts_log_sha256}`, `artifacts [assessment, reviewers…, security, facts]`)
  - blocked → `scripts/sdlc-transition.py append-attempt` (`attempt_id <INTENT>-G6-<n>`, `verdict: "blocked"`, findings, inputs, assessment pointer)
  - writer failure → exit 2 (no partial audit assumption)
- **Exit codes:** `0` pass · `1` blocked · `2` config/pin/usage/unreadable (fail-closed).
- **No network:** facts are collected in a separate operator/QA step (S4). `--now` is test/harness only (env-guarded).
- **No `--qa-record`** for G6 (argparse unknown option → exit 2).

## 3. Step 1 — collect facts (operator/QA, separate from gate — S4)

Collect **immediately before `--apply`** (fresh snapshot) and save inside the intent dir as `automation/g6-facts-<timestamp>.json`. Derived fields only — no env, headers, or raw PR body (I7). Reviewer live-checks PR state/labels/head at apply time (no TTL window in gate v0.1 — documented limitation).

```bash
gh pr view <n> --json state,baseRefName,headRefOid,labels,files,number,url
gh api repos/Dr-SoloDev/axis-framework/commits/<head_sha>/check-runs \
  --jq '.check_runs[] | {name, conclusion, app_id: .app.id}'
gh api repos/Dr-SoloDev/axis-framework/branches/main/protection \
  --jq '.required_status_checks.checks'
```

Facts schema v1 (required fields — I6; full example in spec §1.3): 14 fields `schema_version`, `intent`, `gate` (`"G6"`), `pr`, `head_sha`, `state` (`"open"`), `base_ref` (`"main"`), `labels`, `changed_files`, `checks`, `command`, `timestamp`, `collected_by`, `branch_protection` (+ optional `ci_run`, `waiver`).

**Rules (CyberSec F6 carry-over + CEO accepted-risk N=3):**

- `collected_by` must be a **canonical** identity (alias-only → `I6_COLLECTED_BY`).
- **I3 equality:** `gates.G6.required_checks` (4 contexts) must equal `facts.branch_protection.required_checks` contexts; every required check must be present, `conclusion == "success"`, and `app_id` equal the snapshot expected (`Tests + Coverage Gate` 15368 · `Config Lint (skills / agents / permissions)` 15368 · `App smoke (ubuntu-latest)` 15368 · `CodeQL` 57789). COO verifies equality + stores snapshot at sign-off.
- **C4:** `PR Intent / Spec Check` must be present, every entry of that name `success`, `app_id == 15368` (constant in pinned script — not config).
- `security-veto` label → immediate block, **no waiver**; false positive → remove label + re-collect facts (not a waiver).
- **Carry-over residual:** check names are workflow-controlled; checklist flags `facts.changed_files` touching `.github/workflows/**` and verifies live. `app_id 15368` is hardcoded in the pinned script — if GitHub changes it, gate blocks (fail-closed) until: verify live → edit constant → re-pin manifest → re-rehearse → new COO sign-off.
- `facts` must resolve inside the intent dir (`automation/g6-facts-*.json`).

## 4. Step 2 — records + evidence bundle

`gates.G6.required_evidence` (7 tokens — all listed in `SHA256SUMS.txt` with matching sha256; relative paths only, no `..`, no absolute, no symlink escape):

| token | resolves to (inside intent dir) | source |
|:------|:--------------------------------|:-------|
| `spec.md` | `spec.md` | literal |
| `plan.md` | `plan.md` | literal |
| `SHA256SUMS.txt` | `SHA256SUMS.txt` | literal (exists + every line verified) |
| `reviewer_record` | **every** reviewer record path (default discovered `records/g6-review*.json` or override set) | reviewer record(s) — all must be in sums |
| `security_record` | `records/g6-security*.json` (single discovered/override) | CyberSec security record |
| `g6_facts` | `automation/g6-facts-*.json` | facts |
| `pr_commit_ref` | facts rel path (facts carries `pr` + `head_sha`) | facts |

Generate `SHA256SUMS.txt` from the intent dir after all record edits:

```bash
cd bus/evidence/sdlc-loop/<INTENT>
sha256sum spec.md plan.md records/g6-review-*.json records/g6-security-*.json \
  automation/g6-facts-<ts>.json > SHA256SUMS.txt
```

**Reviewer record** (`records/g6-review-<date>.json`) — review-record v1 + `risk` (see `docs/templates/loop/review-record.{md,schema.json}`):

```json
{
  "schema_version": 1,
  "intent": "INT-20261219-02",
  "gate": "G6",
  "verifier": {"id": "minimal-change-engineer", "role": "reviewer"},
  "maker": {"id": "engineering-changful", "role": "engineering"},
  "verdict": "pass",
  "head_sha": "<40-hex lowercase>",
  "spec_version": "v0.1",
  "checked_at": "2026-12-19T18:00:00Z",
  "findings": {"blocking": 0, "non_blocking": 2, "items": []},
  "artifacts": [{"path": "spec.md", "sha256": "<64-hex>"}],
  "risk": "standard"
}
```

**CyberSec security record** (`records/g6-security-<date>.json`) — review-record v1 + security fields:

```json
{
  "schema_version": 1,
  "intent": "INT-20261219-02",
  "gate": "G6",
  "verifier": {"id": "cybersec-sai", "role": "cybersec"},
  "maker": {"id": "engineering-changful", "role": "engineering"},
  "verdict": "pass",
  "head_sha": "<40-hex lowercase>",
  "spec_version": "v0.1",
  "checked_at": "2026-12-19T18:05:00Z",
  "severity_max": "low",
  "unresolved_high_critical": 0,
  "findings": {"blocking": 0, "non_blocking": 3, "items": []},
  "artifacts": [{"path": "spec.md", "sha256": "<64-hex>"}]
}
```

- `verifier`/`maker` must be **canonical** identities from `config/sdlc-identities.json`; roles match registry; reviewer records role `reviewer`, security record role `cybersec`; both author `maker` role `engineering`; `verifier.id != maker.id`; reviewer records `verdict == "pass"` + `findings.blocking == 0`; `risk ∈ {"standard","high"}` required on reviewer records (optional on security record per writer shape; gate ignores security `risk`).
- `checker[]`/`actor.record` semantics (F7): transition `actor = {qa, qa, record: <first reviewer record ptr>}` — `actor.record` pointing at a reviewer record is a **writer-contract artifact only** (mirror G5/G4), not QA authorship of the review. Review authorship = each reviewer record's `maker` (author, engineering) + `verifier` (reviewer). `actor.id ∉ checker ids`.
- **Audit-log rule (F4 / G5 recovery lesson):** **never** put `transitions.jsonl` or `gate-attempts.jsonl` (or a symlink/alias resolving to them) in record `artifacts[]` or waiver `approval.ref` — append-only logs mutate on every append, making content-addressed pointers self-invalidating. Gate blocks with `C7_AUDIT_LOG_ARTIFACT` (checks raw suffix/name AND normalized resolved path).
- Validate standalone: `python3 scripts/sdlc-transition.py validate-record --file <record.json>`.

**Reviewer flow policy (Q10 — R1–R7):**

| # | Rule | Gate-enforced? | Owner |
|:-:|:----|:-------------:|:------|
| R1 | **Reviewer ≠ author:** reviewer/cybersec `verifier.id != maker.id` (record maker = author role `engineering`), `actor (qa) id ∉ checker ids`, reviewer ids ≠ cybersec id | ✅ C2/C5/C7 + writer | CTO |
| R2 | **Structured reviewer flow:** every reviewer record review-record v1 role `reviewer` canonical, `verdict == "pass"`, `findings.blocking == 0`, `risk ∈ {standard,high}`, bindings; ≥ `gates.G6.min_reviewers` (default 1) distinct reviewer ids; all discovered records pass | ✅ C2 | CTO |
| R3 | **CyberSec security review mandatory:** structured security record role `cybersec`; clean = `pass` + `unresolved_high_critical == 0`; veto/unresolved/non-pass blocks unless valid Owner waiver (M5); `security-veto` label blocks immediately (no waiver) | ✅ C5 | CTO/CyberSec/Owner (waiver) |
| R4 | **High-risk work needs ≥2 reviewers:** if any reviewer record `risk == "high"` → effective minimum = max(`min_reviewers`, 2) distinct reviewer ids | ✅ C2 (`C2_MIN_REVIEWERS`) | CTO |
| R5 | **Rotation/pool:** reviewer pool = identities whose registry role is `reviewer` (today only `minimal-change-engineer`); policy = rotate reviewer assignment across intents (CTO+QA+CyberSec functions per Q10); record assignment/rotation in register note | ❌ human policy | CTO + COO |
| R6 | **Declared risk:** reviewer/QA declares `risk: "high"` when the work touches sensitive surfaces (`scripts/sdlc-gate.py`, `scripts/sdlc-transition.py`, `scripts/validate-*.py`, `config/sdlc-*.json`, `docs/runbooks/rehearsal-manifest.json`, `.github/workflows/**`, `.env*`, auth/permission/signing code); otherwise `"standard"` | ❌ human judgment (gate uses declared value) | Reviewer + QA |
| R7 | **Rotation metadata:** no extra record field (not deterministic) — register/runbook note only | ❌ human policy | CTO/COO |

**Capacity caveat (🚩5) + F1 resolution:** the registry today has **one** role-`reviewer` identity (`minimal-change-engineer`) → declaring `risk: "high"` (or `min_reviewers ≥ 2`) fails closed with `C2_MIN_REVIEWERS` until a second canonical role-`reviewer` identity is added to `config/sdlc-identities.json` (Owner/CTO decision, outside N=3 implementation scope). **N=3 work itself touches sensitive surfaces listed in R6; to avoid silent under-declaration, allow only the explicit recorded CTO/COO/CEO scope exception for N=3 as `risk: "standard"`** (rationale: 1 independent reviewer + mandatory CyberSec security record = 2 independent checkers; gate remains fail-closed for `high`). Never silently under-declare — the exception is recorded in the register/COO sign-off.

**Waiver M5 (Owner-only, security-record block only):**

```json
{
  "type": "waiver",
  "approver": "owner-dr-solodev",
  "reason": "<non-empty>",
  "expires_at": "YYYY-MM-DD",
  "scope": "G6 security veto — INT-...",
  "ref": {"path": "records/waiver-owner-<date>.md", "sha256": "<64-hex>"}
}
```

- `approver` must be a **canonical** Owner identity (role `owner`; alias-only `"owner"` rejected `M5_WAIVER_APPROVER`); `reason`/`scope` non-empty; `expires_at` `YYYY-MM-DD` ≥ evaluation date (missing/expired → block); `ref` pointer inside intent dir, file exists + sha match, and **must not point at mutable audit logs** (`C7_AUDIT_LOG_ARTIFACT`).
- Supplied via `--waiver <path>` or `facts.waiver`.
- **Scope (F2):** a valid waiver suppresses **only** the C5 clean-predicate findings (`C5_SECURITY_VETO` / `C5_UNRESOLVED_HIGH_CRITICAL` / `C5_SECURITY_NOT_PASS`) on a **valid, bound** security record. It **never** suppresses missing/ambiguous/invalid security record, role drift, binding mismatch, `security-veto` label (`C5_VETO_LABEL_PRESENT`), reviewer record blocks, `C2_MIN_REVIEWERS`, facts/I3/C4, evidence bundle, config/pin errors. Recorded in transition `approval`.
- `scope` text is not machine-bound: reviewer checklist verifies it names G6 + this intent.
- Security record clean predicate uses `verdict` + `unresolved_high_critical` only (consistent with G5); `findings.blocking` on the security record is not part of the clean predicate — reviewer judges content (F5 note).

## 5. Step 3 — run the gate

```bash
# dry-run first (default): prints assessment JSON, writes nothing
python3 scripts/sdlc-gate.py g6 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g6-facts-<ts>.json \
  --head <head_sha> --pr <n>

# apply (only after dry-run looks right)
python3 scripts/sdlc-gate.py g6 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g6-facts-<ts>.json \
  --head <head_sha> --pr <n> --apply --invoked-by qa
```

Flow: assessment report `automation/g6-assessment-<ts>.json` → pass: transition appended via writer (`prior_attempts[]` + `automation.attempts_log_sha256`; `checker` = reviewers sorted by path then cybersec) → blocked: attempt appended via `append-attempt` (`attempt_id <INTENT>-G6-<n>`, max+1; repeated invocation gets a new attempt id) → check with `python3 scripts/sdlc-transition.py validate --intent-dir <INTENT>` (exit 0). Cross-link chain: pass entry → assessment hash → `prior_attempts[]` → attempt entries.

**`--reviewer-record` override rule (F3):** override is repeatable and replaces the default glob. It is **all-or-nothing**: every override path must resolve inside the intent dir and pass; and **if any other `records/g6-review*.json` exists in the intent dir not listed in the override, the gate blocks with `C2_REVIEWER_RECORD_EXTRA`**. Never omit an unfavourable reviewer record — list every record or use the default glob.

## 6. Audit trail (M1)

- **SDLC audit trail = `transitions.jsonl` (state transitions) + `automation/gate-attempts.jsonl` (gate evaluation verdicts)** — append-only JSONL in the same intent dir, same retention (Q12), not pushed to git (Q4).
- Writer-only (`scripts/sdlc-transition.py`: `flock` + `O_APPEND` + `fsync` + validate-before-append). No skip flag; attempt write failure → exit 2 and no proceed; missing/unreadable/corrupt attempts log in validate mode → fail-closed.
- Transition verdict enum `{pass, superseded}`; attempt verdict enum `{fail, blocked, error}`.
- Writer automated-record check (G6): `actor.record` + every `checker[].record` non-null and valid; checker record roles ∈ `gate_roles.G6.checker_roles`, `verifier.role == checker.role`, `verifier.id == checker.id`, bindings `intent`/`gate`/`head_sha == refs.head`/`spec_version`; reviewer records must `verdict == "pass"`; cybersec record non-pass is accepted **only** when `entry.approval` is present (G6 waiver exception skips only `RECORD_VERDICT_NOT_PASS`; role/id/record/binding checks and `_validate_approval`/`_check_security_record` still enforced — F2).

## 7. Pinned sha self-check + re-pin (I2 / P4-5)

- Before evaluating, the gate loads `config/sdlc-loop.json`, resolves `rehearsal_manifest`, and compares sha256 of `scripts/sdlc-gate.py` and `scripts/sdlc-transition.py` against `docs/runbooks/rehearsal-manifest.json` `automation[].sha256`.
- Missing/unreadable/invalid manifest or config, missing pin, disabled gate (`gates.G6.enabled != true`), or sha mismatch → **exit 2** (no attempt, no transition).
- Constants live in the pinned gate script (not config): `PR Intent / Spec Check`, `app_id 15368`, `security-veto`, gate name `sdlc-gate-g6`.
- **Change control (P4-5/I2):** changing gate/writer/config → `gates.G4.enabled=false`, `gates.G5.enabled=false`, `gates.G6.enabled=false` + re-rehearse (G4/G5 hook tests + probes + G6 rollout) + manifest re-pin (`evidence_ref` → `phase4/G6/hook-tests/`) + **new COO sign-off** before enabling. `--now` is test/harness only (`SOLOCORP_SDLC_TEST_ONLY=1`).

## 8. Disable / rollback / correction

| Level | Action | Evidence |
|:--|:--|:--|
| Disable (immediate) | set `gates.G6.enabled: false` in `config/sdlc-loop.json` (commit) → gate refuses `--apply` exit 2 | commit hash + run confirming exit 2; append register note |
| Revert | `git revert <automation commit>` — additive files, no migration; transitions/attempts untouched | revert commit + CI green |
| Correct wrong entry | append `verdict: "superseded"` + `supersedes {sha256}` pointing at the same-gate pass line via writer → replay restores `cursor = review`; re-run gate | writer validate + replay check + notify COO (S2) + register note |
| Waiver misuse | invalid/expired/non-owner/non-canonical → block; waiver never overrides reviewer/min-reviewers/label/facts/evidence/config; wrong waiver → supersede + re-run with new/no waiver | findings + audit trail |
| Rehearsal | dry-run fixture (no append) → apply pass (cursor `deploy`) → disable 2 → pin mismatch gate 2 / writer 2 → supersede replay (cursor `review`) → re-enable apply (cursor `deploy`) → blocked apply 1 (attempt written, `validate-attempts` 0) | `bus/evidence/sdlc-loop/phase4/G6/hook-tests/rollout-rehearsal.log` |

## 9. Roles / identity (M4)

- `config/sdlc-identities.json` canonical ids + aliases + roles; writer/gate enforce canonical ids.
- `gate_roles.G6`: `maker_roles: ["qa"]`, `checker_roles: ["reviewer","cybersec"]`; transition actor canonical `qa` (role `qa`); record `maker` = work author (`engineering-changful`, role `engineering`).
- Gate enforces canonical/role/≠ author/≠ actor and checker id distinctness; **role-level trust residual (F8):** single GitHub account (EX-1 §1.8) — the gate verifies metadata/hashes, not human authorship. Rotation/pool (R5/R7) and declared risk (R6) are human policy; G7 human production gate remains the final control.

## 10. Reviewer checklist — evidence hygiene (I7)

- [ ] No secrets/tokens/PII in records, attempts, assessment reports, facts, logs or findings (`docs/API-KEY-PROTECTION.md`; FOUNDATION §4.2)
- [ ] Facts collected immediately before `--apply`; reviewer live-checks PR state/labels/head; `collected_by` canonical; `PR Intent / Spec Check` success app_id 15368; no `security-veto` label (F6)
- [ ] `facts.changed_files` touching `.github/workflows/**` flagged + verified live (F6 residual)
- [ ] `gates.G6.required_checks` (4) == facts branch-protection snapshot; all required checks success + app_id matches (I3)
- [ ] Reviewer records: all discovered `records/g6-review*.json` valid/pass (no omissions with `--reviewer-record`), `risk` declared honestly (R6/F1 — no silent under-declare; N=3 exception recorded), reviewer ≠ author ≠ actor, distinct reviewer ids (≥ max(min_reviewers, 2 if high)), `verdict: pass`, `findings.blocking == 0`, bindings match intent/gate/head/spec
- [ ] Security record: single valid record role `cybersec`, canonical, binding; clean = `verdict: pass` + `unresolved_high_critical == 0`; if not clean → valid Owner waiver (canonical approver, expiry, reason/scope naming G6+intent, ref sha) or block; `security-veto` label never waived
- [ ] Waiver (if any): canonical Owner approver, `expires_at` not expired, `scope` names G6/this intent, `ref` inside intent dir + sha + not a mutable audit log; waiver only suppresses C5 clean-predicate findings
- [ ] **No mutable audit logs** (`transitions.jsonl` / `gate-attempts.jsonl`) in any record `artifacts[]` or waiver `ref` (F4)
- [ ] `SHA256SUMS.txt` covers spec.md, plan.md, **every** reviewer record, security record, facts — hash after all edits; verified OK
- [ ] `gates.G4.enabled`, `gates.G5.enabled`, `gates.G6.enabled` remain `false` in the implementation PR; enabling commit (flip G4+G5+G6=true) separate after COO sign-off (I4)
- [ ] `actor.record` semantics understood (first reviewer ptr = writer-contract artifact; not QA authorship — F7)

## 11. Boundaries (accepted-risk — N=3 only)

- **CEO accepted-risk 2026-12-19 (N=3 only):** `PR Intent / Spec Check` + `Security Veto Label Check` are not branch-protection required checks; compensating controls C4 + C5 + C3 required-check success/I3 enforce them in the gate. **N=4 (G3) must be assessed again** — not inherited; Owner OQ-P4-3 tightening tracker still open.
- **N=3 scope:** G6 only; G7/G8 never automated; G7 human deploy gate remains final human control.
- **Registry expansion** (2nd role-`reviewer` identity) is Owner/CTO decision outside N=3 implementation scope (🚩5 / F1).
- No auto-trigger/daemon/auto-merge/auto-deploy. Called explicitly by operator/QA via CLI.

## 12. Status / evidence

- **Status: N=3 / G6 ENABLED (2026-12-19).** COO-SIGNOFF `2026-12-19T15:42:31Z` · independent review `bus/evidence/sdlc-loop/phase4/G6/coo-review-2026-12-19.md` sha256 `ea024ba8d87ff18ad5d917c9a99f382b0be41909f890a6bcafe8e7b4d6bbdd57`.
- Implementation: commits `85ccb07` (red) → `3f264b6` (green) → `f31fd1e` (docs/config) · enabling commit `b38ed57ff326765e27e9d5ab1e948ae4956e9338` (`gates.G4.enabled: false → true` + `gates.G5.enabled: false → true` + `gates.G6.enabled: false → true`, only `config/sdlc-loop.json`) · test-alignment `0d13dcb30fcb6a8ca41a9ff822700cd3c0ef186a` · PR #240 merged `b9c859bcbc41dafce7c1f68a90abd7e11b9b34ad`.
- **`gates.G4.enabled = true`** and **`gates.G5.enabled = true`** and **`gates.G6.enabled = true`** in `config/sdlc-loop.json` (G0–G3/G7/G8 remain `false`).
- Intent: `INT-20261219-02` · spec v0.1 (`31772514…`) · plan v0.1 (`73076307…`) · evidence: `bus/evidence/sdlc-loop/phase4/G6/hook-tests/` (hook-red/green, commit-order-proof, rollout-rehearsal, SHA256SUMS) + `bus/evidence/sdlc-loop/INT-20261219-02/logs/`.
- Hook tests: `tests/test_sdlc_gate_g6.py` (hermetic tmp fixtures + tmp git repo, no network, no skips/xfails) · re-rehearsal: `tests/test_sdlc_gate_g4.py` + `tests/test_sdlc_gate_g5.py` stay green.
- Register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=3 row + COO-SIGNOFF + ENABLED/MERGED entries (N=3 enabled 2026-12-19).

*INT-20261219-02 · spec v0.1 (approved 2026-12-19) · plan v0.1*
