# SDLC Gate G3 (plan → build) — N=4 Runbook (structural only)

> **Intent:** INT-20261220-01 · **Spec:** v0.1 (approved 2026-12-20, sha256 `4e0970a02e63fd64b90599f4390d48d0eb64679e86d4dcc5265a7912d7540f62`) · **Plan:** v0.1 (pinned sha256 `415012e9ed876d399660839e37939421c6baca86db4a85c3617a573361ffa4b5`)
> **Authority:** `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §2.2 (G3 row) / §3.1 (plan readiness) / §3.2 (deviation) / §4.1 · `PHASE4-PLAN-v0.2-2026-12-15.md` §2.1/§2.3/§3.4/§4 · `PHASE4-N4-CEO-DECISION-2026-12-20.md` · `records/g2-cybersec-review-2026-12-20.md` (F1–F8) · N=1/N=2/N=3 precedents `docs/runbooks/sdlc-gate-g5.md`, `sdlc-gate-g4.md`, `sdlc-gate-g6.md`
> **Status:** **N=4 ENABLED (2026-12-19)** — COO-SIGNOFF `f561a2a3d2c89f387ad2478cecd7397b9a9a5c1c5fd7f06ebca093664830c88f` · enabling commit `7f0fe3bf414a1263a1eb7198bcdfdf92b201a148` · alignment `79c701fbb7086317b13012c8e4fe5c8398a25cfe` · PR #243 merged `feb2b5aa9c7787b6aaa75492eecaa051c615180c` · `gates.G3.enabled=true` + `gates.G4.enabled=true` + `gates.G5.enabled=true` + `gates.G6.enabled=true` · register `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md`
> **Structural only:** gate ตรวจ structure/presence + ปฏิเสธ verdict ที่ไม่ใช่ `pass` จาก checker records เท่านั้น — **ไม่สร้าง/ไม่แก้ record, ไม่ตีความ/ตัดสินคุณภาพ plan/spec, ไม่มี waiver path** · judgment ยังเป็นของ Product/CTO/CyberSec
> **No auto-trigger / daemon / auto-merge / auto-deploy** — called explicitly by operator/QA via CLI (S6)

## 1. Contract — what the G3 gate checks (C1–C9)

| # | Criterion | Gate check (deterministic, no network) |
|:-:|:--|:--|
| **C1** | Entry: G2 passed + cursor `plan` | `scripts/sdlc-transition.py validate --intent-dir <intent>` exit 0 · `legacy != true` · `cursor == "plan"` · last active gate == `G2` pass |
| **C2** | Exit: `plan.md` structural contract + AC coverage + rollback note | `plan.md` exists inside intent dir + UTF-8 · **single** `**Spec version ที่อ้าง:**` line (outside fences/comments) containing intent token == intent dir name, version token == approved spec version, 64-hex token == sha256(`spec.md`) (anchored full tokens) · required H2 sections (2 `ไฟล์ที่ต้องแตะ` · 3 `test plan` · 4 `security impact` · 5 `migration` + `rollback` · 6 `ลำดับงาน` · 8 `deviation log`) each exactly 1 + non-empty body · §2 markdown table row with backticked path token (`.`/`/`) · §3 has `### 3.1` + `### 3.2` each unique + non-empty · §5 rollback keyword (`rollback`/`revert`/`disable switch`/`ย้อนกลับ`) · §6 ≥1 numbered step · §8 non-empty · **AC coverage:** every `\bAC-\d+\b` token in `spec.md` appears in `plan.md` (outside fences + HTML comments; spec AC list must be non-empty; extra plan AC tokens allowed) |
| **C3** | Checker records: Product (traceability) + CTO (feasibility) | `records/g3-product*.json` exactly 1 (override `--product-record` inside intent dir) · `records/g3-cto*.json` exactly 1 (`--cto-record` inside intent dir) · record = review-record v1 (base, **no G3 record extension**) · writer `validate-record` exit 0 · `gate == "G3"` · bindings `intent`, `head_sha == --head`, `spec_version == approved` · verifier canonical + registry role == slot role (`product` / `cto`) ∈ `gate_roles.G3.checker_roles` · maker canonical role `engineering` (author) · `verifier.id != maker.id` · `verdict == "pass"` · `findings.blocking == 0` · Product/CTO verifier ids distinct · **override all-or-nothing:** if `--product-record`/`--cto-record` given, any other discovered `records/g3-product*.json` / `g3-cto*.json` in intent dir not selected → `C3_PRODUCT_RECORD_EXTRA` / `C3_CTO_RECORD_EXTRA` |
| **C4** | Exit: facts I6 + I3 + required checks + compensating P4-3/P4-2 | facts `automation/g3-facts-*.json` (inside intent dir): 14 required fields · `schema_version == 1` · `intent == intent dir name` · `gate == "G3"` · `head_sha` 40-hex == `--head` · `pr` positive int (== `--pr` when given) · `state == "open"` · `base_ref == "main"` · `command` non-empty · `timestamp` ISO-8601 UTC (`Z`) · `collected_by` **canonical-only** · `labels`/`changed_files` string arrays · `checks` non-empty array `{name, conclusion, app_id}` · `branch_protection.required_checks` array `{context, app_id}` · **I3:** set `gates.G3.required_checks` == snapshot contexts (unique) · every required check present + `conclusion == "success"` + `app_id` matches snapshot · **P4-3:** `PR Intent / Spec Check` ≥1, every entry `success` + `app_id == 15368` (constant in pinned script) · **P4-2:** `facts.labels` must **not** contain `security-veto` (immediate block, no waiver) |
| **C5** | Evidence bundle | `spec.md` (single spec-version header) + `plan.md` exist · `SHA256SUMS.txt` verifies every line (relative only, no `..`/absolute/symlink escape, file exists, sha match) · every token in `gates.G3.required_evidence` resolves inside intent dir and appears in `SHA256SUMS.txt` (7 tokens: `spec.md`, `plan.md`, `SHA256SUMS.txt`, `product_record`, `cto_record`, `g3_facts`, `pr_commit_ref`) |
| **C6** | Structural-only output marker + verdict integrity | assessment report + out JSON carry `"structural_only": true` and `"structural_only_statement": "structural only — judgment ยังเป็นของ Product/CTO/CyberSec"` (exact, em dash U+2014 constant in pinned script) · transition pass `note` = `"automated by sdlc-gate-g3 (N=4) · structural only — judgment ยังเป็นของ Product/CTO/CyberSec"` · gate never writes/edits records and has no verdict override flags (`--verdict`/`--force`/`--waiver`/`--security-record`/`--reviewer-record` → argparse unknown → exit 2); verdict comes only from checker records (`== "pass"` literal) · internal marker self-check failure → `C6_MARKER_INVALID` **exit 2** (no evaluation/attempt/transition) |
| **C7** | Maker ≠ checker (M4) + transition contract + audit-log guard | actor canonical `engineering-changful` (role `engineering` ∈ `gate_roles.G3.maker_roles`), `actor.id ∉ checker ids` · `checker = [product, cto]` with non-null records, canonical ids distinct + ≠ actor · record `maker` = author role `engineering` ≠ verifiers · `security_record: null` · `approval: null` · audit-log guard: record `artifacts[]` must not point at mutable audit logs (`transitions.jsonl`, `gate-attempts.jsonl` — raw name/suffix AND normalized resolved path) → `C7_AUDIT_LOG_ARTIFACT` |
| **C8** | Enabled + pinned sha self-check (I2) | `config/sdlc-loop.json`: `gates.G3.enabled is true` · `gates.G3.required_checks` non-empty unique strings · `gates.G3.required_evidence` non-empty allowed-token array (ALLOWED tokens = 18) · `gate_roles.G3` maker/checker lists non-empty · sha256(`scripts/sdlc-gate.py`) + sha256(`scripts/sdlc-transition.py`) == `docs/runbooks/rehearsal-manifest.json` pins · config/manifest/facts missing, unreadable, bad JSON/schema, pin missing, disabled, mismatch → **exit 2** (no evaluation, no attempt, no transition) |
| **C9** | Failure audit (M1) | Every `--apply` that evaluates non-pass → must append schema v1 attempt (`attempt_id <INTENT>-G3-<n>` max+1, `verdict: "blocked"`, findings, `inputs {facts, head_sha, pr}`, `assessment_report`, `automation`, `actor {engineering-changful, engineering, null}`, `checker` product/cto placeholders/ptr, `artifacts [assessment, facts]`) via `scripts/sdlc-transition.py append-attempt` · no skip flag · attempt write failure → exit 2 no proceed · exit-2 config/pin is not an evaluation (no attempt) · **attempt schema unchanged — no `note` field** (marker travels via `assessment_report` pointer) |

Every criterion is **fail-closed**: missing / unreadable / hash mismatch / insufficient data = **not passed**.

## 2. CLI

```bash
python3 scripts/sdlc-gate.py g3 \
  --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g3-facts-<ts>.json \
  --head <40-hex head sha> \
  [--pr <number>] \
  [--apply | --dry-run]          # default --dry-run (no state change)
  [--config config/sdlc-loop.json]
  [--invoked-by qa]              # canonical identity → automation.invoked_by
  [--repo-root <repo>]           # validated git repo (no extra ancestry requirement)
  [--product-record <path>]      # override; default exactly one records/g3-product*.json
  [--cto-record <path>]          # override; default exactly one records/g3-cto*.json
  [--now <YYYY-MM-DD|ISO>]       # test/harness only — requires SOLOCORP_SDLC_TEST_ONLY=1
```

- **No `--waiver` / `--security-record` / `--reviewer-record` / `--qa-record` / `--verdict` / `--force`** → unknown option → argparse exit 2. G3 has no waiver path and no security record.
- **Default = dry-run**: prints assessment JSON (with `structural_only` + statement) to stdout; nothing written.
- **`--apply`**: writes `automation/g3-assessment-<ts>.json` (with marker fields) then:
  - pass → `scripts/sdlc-transition.py append` (`gate: "G3"`, `plan → build`, `verdict: "pass"`, `actor {engineering-changful, engineering, <product ptr>}`, `checker [product, cto]`, `security_record: null`, `approval: null`, `refs {pr, head, ci_run}`, `automation {name:"sdlc-gate-g3", version:"0.1.0", script_sha256, invoked_by, attempts_log_sha256}`, `artifacts [assessment, product, cto, facts]`, `note` = marker line)
  - blocked → `append-attempt` (`attempt_id <INTENT>-G3-<n>`, `verdict: "blocked"`, no `note` field)
  - writer failure → exit 2 (no partial audit assumption)
- **Exit codes:** `0` pass · `1` blocked · `2` config/pin/usage/unreadable + `C6_MARKER_INVALID`.
- **No network:** facts collected in a separate operator/QA step (S4).

## 3. Step 1 — collect facts (operator/QA, separate from gate — S4)

Collect **immediately before `--apply`** and save inside the intent dir as `automation/g3-facts-<timestamp>.json` (derived fields only — no env/headers/raw PR body, I7).

```bash
gh pr view <n> --json state,baseRefName,headRefOid,labels,files,number,url
gh api repos/Dr-SoloDev/axis-framework/commits/<head_sha>/check-runs \
  --jq '.check_runs[] | {name, conclusion, app_id: .app.id}'
gh api repos/Dr-SoloDev/axis-framework/branches/main/protection \
  --jq '.required_status_checks.checks'
```

Required fields (14): `schema_version`, `intent`, `gate` (`"G3"`), `pr`, `head_sha`, `state` (`"open"`), `base_ref` (`"main"`), `labels`, `changed_files`, `checks`, `command`, `timestamp`, `collected_by`, `branch_protection` (+ optional `ci_run`).

**Rules (F5 carry-over):**
- `collected_by` must be a **canonical** identity (alias-only rejected).
- **I3 equality:** `gates.G3.required_checks` (4 contexts) == `facts.branch_protection.required_checks` contexts; every required check present, `conclusion == "success"`, `app_id` matches snapshot (`Tests + Coverage Gate` 15368 · `Config Lint (skills / agents / permissions)` 15368 · `App smoke (ubuntu-latest)` 15368 · `CodeQL` 57789). COO verifies equality + stores snapshot at sign-off.
- **P4-3:** `PR Intent / Spec Check` present, every entry `success`, `app_id == 15368` (constant in pinned script — not config).
- **P4-2:** `security-veto` label → immediate block, **no waiver**; false positive → remove label + re-collect facts.
- **Residuals:** no facts TTL in gate v0.1 (collect immediately + reviewer live-checks PR state/labels/head at apply time); check names are workflow-controlled → flag `facts.changed_files` touching `.github/workflows/**` and verify live (OQ-P4-3 Owner tightening still open); `app_id 15368` hardcoded fail-closed — if GitHub changes it: verify live → edit pinned constant → re-pin manifest → re-rehearse → new COO sign-off.

## 4. Step 2 — plan contract + checker records + evidence bundle

**Plan structural rules (C2 — exact, conservative/fail-closed):**

- `plan.md` must exist inside the intent dir, UTF-8. Fenced code blocks (```` ``` ```` lines) and **HTML comment regions are ignored** for all structural checks and AC extraction (F1 hardening).
- **Spec-ref line:** exactly one line (outside fences/comments) containing `**Spec version ที่อ้าง:**`; on that line must appear intent token `INT-YYYYMMDD-NN` == intent dir name, version `vX.Y` == approved spec version (from `spec.md` `**Spec version:**` header), and 64-hex sha256 == sha256(`spec.md`) — anchored full-token matching (e.g. `v0.1.2`, 65-hex, `INT-…-011` do not count — F3). A spec bump (version/sha change) blocks the old plan until the plan is updated (fail-closed "spec version ล่าสุด"; spec amendment → back to G2 per FOUNDATION §3.2).
- **Required H2 headings** (each exactly 1, body non-empty): `## 2. ไฟล์ที่ต้องแตะ` · `## 3. ... test plan ...` (with `### 3.1` and `### 3.2` each unique + non-empty) · `## 4. ... security impact ...` · `## 5. ... migration ... rollback ...` + rollback keyword in body (`rollback`/`revert`/`disable switch`/`ย้อนกลับ`) · `## 6. ... ลำดับงาน ...` + ≥1 numbered line (`1. ...`) · `## 8. ... deviation log ...`.
- **Files table:** §2 body must contain a markdown table row (`|` ≥4, not separator) with a backticked token containing `.` or `/`.
- **AC coverage:** every `\bAC-\d+\b` token in `spec.md` must appear in `plan.md` **outside fences/comments**; spec with zero AC tokens blocks; extra plan AC tokens are allowed (`AC-1` never matches `AC-10`). Presence-only — semantic mapping quality is human judgment.
- Historical plans (N=1/N=2) predate spec-ref sha/AC coverage and are **not** re-validated; G3 applies to new intents from N=4 onward.

**Checker records (C3):** Product traceability + CTO feasibility, review-record v1 base (`gate: "G3"`, no optional G3 fields — schema/template unchanged):

```json
{
  "schema_version": 1,
  "intent": "INT-20261220-01",
  "gate": "G3",
  "verifier": {"id": "product-produck", "role": "product"},
  "maker": {"id": "engineering-changful", "role": "engineering"},
  "verdict": "pass",
  "head_sha": "<40-hex lowercase>",
  "spec_version": "v0.1",
  "checked_at": "2026-12-20T06:00:00Z",
  "findings": {"blocking": 0, "non_blocking": 2, "items": []},
  "artifacts": [
    {"path": "spec.md", "sha256": "<64-hex>"},
    {"path": "plan.md", "sha256": "<64-hex>"}
  ]
}
```

- CTO record identical with `"verifier": {"id": "architect-songsak", "role": "cto"}`.
- **Override semantics (F2):** `--product-record` / `--cto-record` replace default discovery but must resolve inside the intent dir and must **enumerate every discovered `records/g3-product*.json` / `g3-cto*.json`** — any omitted sibling record blocks (`C3_PRODUCT_RECORD_EXTRA` / `C3_CTO_RECORD_EXTRA`). Never omit an unfavourable record.
- **Audit-log rule (G5 lesson):** never put `transitions.jsonl` or `gate-attempts.jsonl` (or a symlink/alias resolving to them) in record `artifacts[]` — mutable append-only logs self-invalidate content-addressed pointers. G6/G3 gates block `C7_AUDIT_LOG_ARTIFACT`.

**Evidence bundle** (`gates.G3.required_evidence` — all in `SHA256SUMS.txt`, relative paths only, inside intent dir):

| token | resolves to | source |
|:------|:------------|:-------|
| `spec.md` | `spec.md` | literal |
| `plan.md` | `plan.md` | literal |
| `SHA256SUMS.txt` | `SHA256SUMS.txt` | literal (exists + every line verified) |
| `product_record` | `records/g3-product*.json` (selected record) | Product traceability record |
| `cto_record` | `records/g3-cto*.json` (selected record) | CTO feasibility record |
| `g3_facts` | `automation/g3-facts-*.json` | facts |
| `pr_commit_ref` | facts rel path (facts carries `pr` + `head_sha`) | facts |

Generate `SHA256SUMS.txt` after all edits: `sha256sum spec.md plan.md records/g3-product-*.json records/g3-cto-*.json automation/g3-facts-*.json > SHA256SUMS.txt`.

## 5. Step 3 — run the gate

```bash
# dry-run first (default)
python3 scripts/sdlc-gate.py g3 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g3-facts-<ts>.json \
  --head <head_sha> --pr <n>

# apply (after dry-run looks right)
python3 scripts/sdlc-gate.py g3 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g3-facts-<ts>.json \
  --head <head_sha> --pr <n> --apply --invoked-by qa
```

Flow: assessment report `automation/g3-assessment-<ts>.json` → pass: transition appended via writer (`prior_attempts[]`, `automation.attempts_log_sha256`, marker `note`) → blocked: attempt appended via `append-attempt` (`attempt_id <INTENT>-G3-<n>`, max+1) → verify `python3 scripts/sdlc-transition.py validate --intent-dir <INTENT>` exit 0.

## 6. Structural-only scope & limits (COO condition N=4 — F4/F6/F7)

| Gate DOES | Gate DOES NOT |
|:----------|:--------------|
| Check existence/structure/presence of `plan.md` (headings, table row, subsections, numbered steps, rollback keyword, Deviation Log, spec-ref line, AC token presence) | Judge plan/spec quality, adequacy of AC mapping, correctness of file list, or whether rollback is workable (Product/CTO/CyberSec judgment) |
| Verify Product + CTO checker records are valid, role-correct, bound, and `verdict == "pass"` (rejects any non-pass verdict) | Create, edit, or infer a verdict; write/edit checker records; supply a default verdict when records are missing |
| Require `structural_only: true` + exact statement in out/assessment + transition `note`; reject with `C6_MARKER_INVALID` exit 2 if marker contract is broken | Override verdict (`--verdict`/`--force` → exit 2); waive security/veto (no `--waiver`; `security_record: null`, `approval: null`) |
| Enforce presence-only checks for §2 table / §4 non-empty / §5 rollback keyword | Claim that plan's §4 Security impact was security-approved — **plan-stage CyberSec security-impact review remains a human process per FOUNDATION §4.1** (G3 checkers are Product + CTO only) |

- **Marker exact string (em dash U+2014):** `structural only — judgment ยังเป็นของ Product/CTO/CyberSec` — in out JSON, assessment report (`structural_only: true` + `structural_only_statement`), and pass transition `note` `automated by sdlc-gate-g3 (N=4) · structural only — judgment ยังเป็นของ Product/CTO/CyberSec`.
- **Attempt entry has no `note` field** (schema unchanged): marker is reachable via `assessment_report` pointer (F6).
- **No waiver / no security record:** G3 is not in `security.required_gates` (`["G5","G6"]`); `security-veto` label still blocks at C4; full structured veto hook lives at G5/G6.

## 7. Audit trail (M1) + writer automated-record rules

- **SDLC audit trail = `transitions.jsonl` + `automation/gate-attempts.jsonl`** — append-only JSONL via `scripts/sdlc-transition.py` only (`flock` + `O_APPEND` + `fsync` + validate-before-append).
- Writer changes for G3 are additive: `refs.head` required for **automated** G3 pass and `_check_automated_records` covers G3 (`("G3","G4","G5","G6")`). Legacy/pre-gate manual G3 passes (`automation: null`, e.g. historical intents and the current intent's G3 transition) remain valid without `refs.head` for backward compatibility (AC-20 validate exit 0). `_check_security_record` remains G5/G6 only. review-record v1 schema/template/`RECORD_OPTIONAL` untouched.
- Every `--apply` non-pass writes an attempt; no skip flag; attempt write failure → exit 2; corrupt/missing attempts log in validate → fail-closed.
- Pass entry `prior_attempts[]` + `automation.attempts_log_sha256` cross-link to attempt lines.

## 8. Pinned sha self-check + re-pin (I2 / P4-5)

- Before evaluating, gate compares sha256 of `scripts/sdlc-gate.py` and `scripts/sdlc-transition.py` against `rehearsal-manifest.json` `automation[].sha256`.
- Missing/unreadable/invalid manifest/config/facts, missing pin, disabled gate (`gates.G3.enabled != true`), or sha mismatch → **exit 2** (no attempt, no transition).
- Constants in pinned script (not config): `PR Intent / Spec Check`, `app_id 15368`, `security-veto`, gate name `sdlc-gate-g3`, structural-only statement, actor `engineering-changful`, slot roles `product`/`cto`.
- **Change control (P4-5/I2):** editing gate/writer/config → `gates.G3.enabled=false` + `gates.G4.enabled=false` + `gates.G5.enabled=false` + `gates.G6.enabled=false` + re-rehearse G4/G5/G6 + G3 rollout + manifest re-pin (`evidence_ref` → `phase4/G3/hook-tests/`) + new COO sign-off before enabling. `--now` test-only env guard.

## 9. Disable / rollback / correction

| Level | Action | Evidence |
|:--|:--|:--|
| Disable (immediate) | set `gates.G3.enabled: false` (commit) → gate refuses `--apply` exit 2 | commit hash + exit-2 run; append register note |
| Revert | `git revert <commit>` — additive files, no migration; transitions/attempts untouched | revert commit + CI green |
| Correction | append `verdict: "superseded"` + `supersedes {sha256}` pointing at the G3 pass line via writer → replay restores `cursor = plan` → re-run gate | writer validate + replay + notify COO + register note |
| Plan/spec amended after G3 | spec bump changes version/sha → gate blocks old plan (`C2_SPEC_*`); follow FOUNDATION §3.2 (spec amendment back to G2) or supersede entry and re-run with updated plan | findings + audit trail |
| Rehearsal | dry-run fixture (no append) → apply pass (cursor `build`) → disable 2 → pin mismatch gate 2 / writer 2 → supersede replay (cursor `plan`) → re-enable apply (cursor `build`) → blocked apply 1 (attempt written, `validate-attempts` 0) | `bus/evidence/sdlc-loop/phase4/G3/hook-tests/rollout-rehearsal.log` |

## 10. Roles / identity (M4)

- `config/sdlc-identities.json` canonical ids; writer/gate enforce canonical ids + registry roles.
- `gate_roles.G3`: `maker_roles: ["engineering"]`, `checker_roles: ["product","cto"]`; transition actor canonical `engineering-changful` (role engineering); record `maker` = author (`engineering-changful`) ≠ verifiers; checker ids distinct + ≠ actor; no self-approval.
- Identity trust is role-level (single GitHub account — EX-1 §1.8 residual); reviewer/checker records are human-written verdicts — gate only validates structure/role/binding/hashes.

## 11. Reviewer checklist — evidence hygiene (I7)

- [ ] No secrets/tokens/PII in records, attempts, assessment reports, facts or findings (`docs/API-KEY-PROTECTION.md`)
- [ ] Facts collected immediately before `--apply`; reviewer live-checks PR state/labels/head; `collected_by` canonical; `PR Intent / Spec Check` success app_id 15368; no `security-veto` label; `changed_files` touching `.github/workflows/**` flagged/verified
- [ ] `gates.G3.required_checks` (4) == branch-protection snapshot; all required checks success + app_id match (I3)
- [ ] Plan structure truly maps every AC (gate checks token presence only — Product/CTO/CyberSec verify semantic adequacy); no required heading/AC hidden in fences or HTML comments (gate ignores those)
- [ ] Product + CTO records: canonical role `product`/`cto`, author `engineering` ≠ verifier, `verdict: pass`, `findings.blocking: 0`, bindings intent/gate/head/spec version; overrides enumerate all sibling records (no omitted record)
- [ ] **No mutable audit logs** (`transitions.jsonl` / `gate-attempts.jsonl`) in any record `artifacts[]` (`C7_AUDIT_LOG_ARTIFACT`)
- [ ] `SHA256SUMS.txt` covers spec.md, plan.md, Product record, CTO record, facts — hash after all edits, verified OK
- [ ] Marker fields present (`structural_only: true` + exact statement in assessment/out; transition `note`; attempt has no `note` but its assessment_report carries marker)
- [ ] `gates.G3.enabled`, `gates.G4.enabled`, `gates.G5.enabled`, `gates.G6.enabled` remain `false` in the implementation PR; enabling commit separate after COO sign-off (I4)
- [ ] Plan-stage CyberSec security-impact review completed as a human process (FOUNDATION §4.1) — not a gate claim

## 12. Boundaries (accepted-risk — N=4 only)

- **CEO accepted-risk 2026-12-20 (N=4 only):** `PR Intent / Spec Check` + `Security Veto Label Check` are not branch-protection required checks; compensating controls C4 (`PR Intent / Spec Check` success app_id 15368; no `security-veto` label; required checks + I3) enforce fail-closed. **N=5 (G2) must be reassessed** — not inherited; OQ-P4-3 Owner tightening tracker open.
- **Scope:** G3 only (`g3`) · no G2 automation · G7/G8 never automated · no auto-trigger/daemon/auto-merge/deploy · no `.github/workflows/**` / registry changes · locked tests 7 untouched · historical plans not re-validated.

## 13. Status / evidence

- **Status: N=4 / G3 ENABLED (2026-12-19).** COO-SIGNOFF `2026-12-19T18:23:47Z` · independent review `bus/evidence/sdlc-loop/phase4/G3/coo-review-2026-12-20.md` sha256 `f561a2a3d2c89f387ad2478cecd7397b9a9a5c1c5fd7f06ebca093664830c88f`.
- Implementation: commits `cd3a833` (red) → `c4f7e42` (green) → `2f35570` (docs/config) → `618f167` (fix: legacy manual G3 pass `refs.head` tolerance + writer re-pin) · enabling commit `7f0fe3bf414a1263a1eb7198bcdfdf92b201a148` (`gates.G3.enabled: false → true` + `gates.G4.enabled: false → true` + `gates.G5.enabled: false → true` + `gates.G6.enabled: false → true`, only `config/sdlc-loop.json`) · test-alignment `79c701fbb7086317b13012c8e4fe5c8398a25cfe` · PR #243 merged `feb2b5aa9c7787b6aaa75492eecaa051c615180c`.
- **`gates.G3.enabled = true`**, **`gates.G4.enabled = true`**, **`gates.G5.enabled = true`**, **`gates.G6.enabled = true`** in `config/sdlc-loop.json` (G0–G2/G7/G8 remain `false`).
- Intent: `INT-20261220-01` · spec v0.1 (`4e0970a0…`) · plan v0.1 (`415012e9…`) · evidence: `bus/evidence/sdlc-loop/phase4/G3/hook-tests/` (hook-red/green, commit-order-proof, rollout-rehearsal, SHA256SUMS) + `bus/evidence/sdlc-loop/INT-20261220-01/logs/`.
- Hook tests: `tests/test_sdlc_gate_g3.py` (hermetic, no network, no skips/xfails) · re-rehearsal: `tests/test_sdlc_gate_g4.py` + `g5` + `g6` stay green.
- Register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=4 row + COO-SIGNOFF + ENABLED/MERGED entries (N=4 enabled 2026-12-19).

*INT-20261220-01 · spec v0.1 (approved 2026-12-20) · plan v0.1*
