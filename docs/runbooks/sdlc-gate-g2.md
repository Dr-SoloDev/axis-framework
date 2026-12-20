# SDLC Gate G2 (spec → plan) — N=5 Runbook (structural only)

> **Intent:** INT-20261220-02 · **Spec:** v0.1 (approved 2026-12-20, sha256 `429af5de83ca1f04af148b817b247ad421e4ab6b3e9373da7ec052055f72b114`) · **Plan:** v0.1 (pinned sha256 `9b58bcd4a3b0be94701e66980b4d05e47898d66dbab354ac298c95336c373d7b`)
> **Authority:** `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §2.2 (G2 row) / §3.1 (spec readiness) / §3.2 / §4.1/§4.3 · `PHASE4-PLAN-v0.2-2026-12-15.md` §2.1/§2.3/§3.4/§4 · `PHASE4-N5-CEO-DECISION-2026-12-20.md` · `INT-20261220-02/records/g2-cybersec-review-2026-12-20.md` (F1–F7) · `g2-cto-spec-review-2026-12-20.md` · `g0-g1-product-readback-2026-12-20.md` (note 1) · N=1–N=4 precedents `sdlc-gate-g5.md`, `sdlc-gate-g4.md`, `sdlc-gate-g6.md`, `sdlc-gate-g3.md`
> **Status:** **N=5 ENABLED (2026-12-19)** — COO-SIGNOFF `5f3fee86888dff825b227e7e2cf4d2552fcacaf71c880e43b8d1a5b842d7ef71` · enabling commit `5ee26d740b0c0ed3445aa801a41a106ab7ac06b6` · alignment `0e8e9ae0dcc7a6abfe6571b7e293f7b6a96278f9` · PR #246 merged `af2b99f39ae7ee2b51f66330de6f04965d3ec586` · `gates.G2.enabled=true` + `gates.G3.enabled=true` + `gates.G4.enabled=true` + `gates.G5.enabled=true` + `gates.G6.enabled=true` · register `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md`
> **Structural only:** gate ตรวจ structure/presence + ปฏิเสธ verdict ที่ไม่ใช่ `pass` จาก checker records เท่านั้น — **ไม่สร้าง/ไม่แก้ record, ไม่ตีความ/ตัดสินคุณภาพ spec/threat model/AC/flags, ไม่มี waiver path** · judgment ยังเป็นของ Product/CTO/CyberSec
> **No auto-trigger / daemon / auto-merge / auto-deploy** — called explicitly by operator/QA via CLI (S6)

## 1. Contract — what the G2 gate checks (C1–C9)

| # | Criterion | Gate check (deterministic, no network) |
|:-:|:--|:--|
| **C1** | Entry: G1 passed + cursor `spec` | `scripts/sdlc-transition.py validate --intent-dir <intent>` exit 0 · `legacy != true` · `cursor == "spec"` · last active gate == `G1` pass |
| **C2** | Exit: `spec.md` structural contract | `spec.md` resolves inside intent dir, UTF-8 · **single** `**Spec version:**` line (outside fences/comments) with anchored intent token == intent dir name + anchored version token == approved spec version (`vX.Y`, single value; malformed → `C2_SPEC_VERSION_INVALID`) · required H2 sections exactly 1 each + non-empty body: 2 `เป้าหมาย` + `ไม่ใช่เป้าหมาย` · 3 `acceptance criteria` · 4 `security` · 5 `ux` or `brand` · 6 `data` + `privacy` · 7 `dependenc` + `ข้อจำกัด` · 8 `ธง` + `flags` · 12 `change log` · §2 markers `**เป้าหมาย:**` + `**ไม่ใช่เป้าหมาย:**` · §3 AC tokens `\bAC-\d+\b` non-empty + AC table rows (not separator, `\|` ≥4, AC token) each with a **test reference token** (F1 tightened: `\btests?\b` / `\btest_[A-Za-z0-9_]+\b` / `\bTest[A-Za-z0-9_]*\b` / `::test_`; `latest`/`contest`/`attest`/`greatest` rejected) · §4 keywords (word-boundary, case-insens: `asset`, `trust boundary`, `abuse`, `data classification`, `secret`) + **data classification declaring line** `data classification` + separator + allowed value `public`/`internal`/`confidential`/`secret` (≥1 line; other mention lines allowed — Product note 1) · §8 flags table (1 header with 5 cells + `สถานะ` + `ผู้อนุมัติ`; separator; ≥1 data row; each row 5 cells, `🚩N` id unique, status leading token after markdown-emphasis strip ∈ `resolved`/`accepted`/`deferred` — trailing text allowed, `open`/`pending`/empty block; approver non-empty + not placeholder `-`/`—`/`TBD`/`?`; **F2:** any `🚩N` row outside the validated block → `C2_FLAG_ROW_UNCHECKED`) · §12 Change Log data row for current version |
| **C3** | Checker records: CTO + CyberSec required · CEO optional | `records/g2-cto*.json` exactly 1 (`--cto-record` inside intent dir) · `records/g2-cybersec*.json` exactly 1 (`--cybersec-record` inside intent dir) · `records/g2-ceo*.json` **0 or 1** optional (`--ceo-record`; >1 → `C3_CEO_RECORD_AMBIGUOUS`) · record = review-record v1 base (`gate: "G2"`, **no record extension**) · writer `validate-record` exit 0 · `gate == "G2"` · bindings `intent`, `head_sha == --head`, `spec_version == approved` · verifier canonical + registry role == slot role (`cto` / `cybersec` / `ceo`) ∈ `gate_roles.G2.checker_roles` · maker canonical role `product` (author) · `verifier.id != maker.id` · `verdict == "pass"` · `findings.blocking == 0` · **CyberSec** `severity_max` valid + `unresolved_high_critical == 0` · verifier ids distinct · **override all-or-nothing:** any other discovered `records/g2-cto*.json` / `g2-cybersec*.json` / `g2-ceo*.json` not selected → `C3_*_RECORD_EXTRA` |
| **C4** | Exit: facts I6 + I3 + required checks + compensating P4-3/P4-2 | facts `automation/g2-facts-*.json` (inside intent dir): 14 required fields · `schema_version == 1` · `intent == intent dir name` · `gate == "G2"` · `head_sha` 40-hex == `--head` · `pr` positive int (== `--pr` when given) · `state == "open"` · `base_ref == "main"` · `command` non-empty · `timestamp` ISO-8601 UTC (`Z`) · `collected_by` **canonical-only** · `labels`/`changed_files` string arrays · `checks` non-empty array `{name, conclusion, app_id}` · `branch_protection.required_checks` array `{context, app_id}` · **I3:** set `gates.G2.required_checks` == snapshot contexts (unique) · every required check present + `conclusion == "success"` + `app_id` matches snapshot · **P4-3:** `PR Intent / Spec Check` ≥1, every entry `success` + `app_id == 15368` (constant in pinned script) · **P4-2:** `facts.labels` must **not** contain `security-veto` (immediate block, no waiver) |
| **C5** | Evidence bundle | `spec.md` exists · `SHA256SUMS.txt` verifies every line (relative only, no `..`/absolute/symlink escape, file exists, sha match) · every token in `gates.G2.required_evidence` resolves inside intent dir and appears in `SHA256SUMS.txt` (**6 tokens**: `spec.md`, `SHA256SUMS.txt`, `cto_record`, `cybersec_record`, `g2_facts`, `pr_commit_ref` — **no `plan.md`**, plan does not exist yet at G2) |
| **C6** | Structural-only output marker + verdict integrity | assessment report + out JSON carry `"structural_only": true` and `"structural_only_statement": "structural only — judgment ยังเป็น Product/CTO/CyberSec"` (exact, em dash U+2014 constant in pinned script) · transition pass `note` = `"automated by sdlc-gate-g2 (N=5) · structural only — judgment ยังเป็น Product/CTO/CyberSec"` · gate never writes/edits records and has no verdict override flags (`--verdict`/`--force`/`--waiver`/`--security-record`/`--reviewer-record`/`--qa-record` → argparse unknown → exit 2); verdict comes only from checker records (`== "pass"` literal — rejects non-pass = structural acceptance, not gate-authored judgment) · internal marker self-check failure → `C6_MARKER_INVALID` **exit 2** (no evaluation/attempt/transition) |
| **C7** | Maker ≠ checker (M4) + transition contract + audit-log guard | actor canonical `product-produck` (role `product` ∈ `gate_roles.G2.maker_roles`), `actor.record` = CTO record pointer, `actor.id ∉ checker ids` · `checker = [cto, cybersec]` (+ `ceo` when CEO record present) non-null, canonical ids distinct + ≠ actor · record `maker` = author role `product` ≠ verifiers · `security_record: null` · `approval: null` · audit-log guard: record `artifacts[]` must not point at mutable audit logs (`transitions.jsonl`, `gate-attempts.jsonl` — raw name/suffix AND normalized resolved path) → `C7_AUDIT_LOG_ARTIFACT` |
| **C8** | Enabled + pinned sha self-check (I2) | `config/sdlc-loop.json`: `gates.G2.enabled is true` · `gates.G2.required_checks` non-empty unique strings · `gates.G2.required_evidence` non-empty allowed-token array (ALLOWED tokens = 20) · `gate_roles.G2` maker/checker lists non-empty · sha256(`scripts/sdlc-gate.py`) + sha256(`scripts/sdlc-transition.py`) == `docs/runbooks/rehearsal-manifest.json` pins · config/manifest/facts missing, unreadable, bad JSON/schema, pin missing, disabled, mismatch → **exit 2** (no evaluation, no attempt, no transition) |
| **C9** | Failure audit (M1) | Every `--apply` that evaluates non-pass → must append schema v1 attempt (`attempt_id <INTENT>-G2-<n>` max+1, `verdict: "blocked"`, findings, `inputs {facts, head_sha, pr}`, `assessment_report`, `automation`, `actor {product-produck, product, null}`, `checker` cto/cybersec placeholders/ptr (+ceo), `artifacts [assessment, facts]`) via `scripts/sdlc-transition.py append-attempt` · no skip flag · attempt write failure → exit 2 no proceed · exit-2 config/pin is not an evaluation (no attempt) · **attempt schema unchanged — no `note` field** (marker travels via `assessment_report` pointer) |

Every criterion is **fail-closed**: missing / unreadable / hash mismatch / insufficient data = **not passed**.

## 2. CLI

```bash
python3 scripts/sdlc-gate.py g2 \
  --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g2-facts-<ts>.json \
  --head <40-hex head sha> \
  [--pr <number>] \
  [--apply | --dry-run]          # default --dry-run (no state change)
  [--config config/sdlc-loop.json]
  [--invoked-by qa]              # canonical identity → automation.invoked_by
  [--repo-root <repo>]           # validated git repo (no extra ancestry requirement)
  [--cto-record <path>]          # override; default exactly one records/g2-cto*.json
  [--cybersec-record <path>]     # override; default exactly one records/g2-cybersec*.json
  [--ceo-record <path>]          # optional CEO checker; default 0 or 1 records/g2-ceo*.json
  [--now <YYYY-MM-DD|ISO>]       # test/harness only — requires SOLOCORP_SDLC_TEST_ONLY=1
```

- **No `--waiver` / `--security-record` / `--reviewer-record` / `--qa-record` / `--verdict` / `--force`** → unknown option → argparse exit 2. G2 has no waiver path and no security record.
- **Default = dry-run**: prints assessment JSON (with `structural_only` + statement) to stdout; nothing written.
- **`--apply`**: writes `automation/g2-assessment-<ts>.json` (with marker fields) then:
  - pass → `scripts/sdlc-transition.py append` (`gate: "G2"`, `spec → plan`, `verdict: "pass"`, `actor {product-produck, product, <cto ptr>}`, `checker [cto, cybersec]` (+ceo), `security_record: null`, `approval: null`, `refs {pr, head, ci_run}`, `automation {name:"sdlc-gate-g2", version:"0.1.0", script_sha256, invoked_by, attempts_log_sha256}`, `artifacts [assessment, cto, cybersec, (ceo), facts]`, `note` = marker line)
  - blocked → `append-attempt` (`attempt_id <INTENT>-G2-<n>`, `verdict: "blocked"`, no `note` field)
  - writer failure → exit 2 (no partial audit assumption)
- **Exit codes:** `0` pass · `1` blocked · `2` config/pin/usage/unreadable + `C6_MARKER_INVALID`.
- **No network:** facts collected in a separate operator/QA step (S4).

## 3. Step 1 — collect facts (operator/QA, separate from gate — S4)

Collect **immediately before `--apply`** and save inside the intent dir as `automation/g2-facts-<timestamp>.json` (derived fields only — no env/headers/raw PR body, I7).

```bash
gh pr view <n> --json state,baseRefName,headRefOid,labels,files,number,url
gh api repos/Dr-SoloDev/axis-framework/commits/<head_sha>/check-runs \
  --jq '.check_runs[] | {name, conclusion, app_id: .app.id}'
gh api repos/Dr-SoloDev/axis-framework/branches/main/protection \
  --jq '.required_status_checks.checks'
```

Required fields (14): `schema_version`, `intent`, `gate` (`"G2"`), `pr`, `head_sha`, `state` (`"open"`), `base_ref` (`"main"`), `labels`, `changed_files`, `checks`, `command`, `timestamp`, `collected_by`, `branch_protection` (+ optional `ci_run`). Facts are collected against the **spec PR head**.

**Rules (F4 carry-over):**
- `collected_by` must be a **canonical** identity (alias-only rejected).
- **I3 equality:** `gates.G2.required_checks` (4 contexts) == `facts.branch_protection.required_checks` contexts; every required check present, `conclusion == "success"`, `app_id` matches snapshot (`Tests + Coverage Gate` 15368 · `Config Lint (skills / agents / permissions)` 15368 · `App smoke (ubuntu-latest)` 15368 · `CodeQL` 57789). COO verifies equality + stores snapshot at sign-off.
- **P4-3:** `PR Intent / Spec Check` present, every entry `success`, `app_id == 15368` (constant in pinned script — not config).
- **P4-2:** `security-veto` label → immediate block, **no waiver**; false positive → remove label + re-collect facts.
- **Residuals:** no facts TTL in gate v0.1 (collect immediately + reviewer live-checks PR state/labels/head at apply time); check names are workflow-controlled → flag `facts.changed_files` touching `.github/workflows/**` and verify live (OQ-P4-3 Owner tightening still open); `app_id 15368` hardcoded fail-closed — if GitHub changes it: verify live → edit pinned constant → re-pin manifest → re-rehearse → new COO sign-off; accepted-risk P4-3/P4-2 applies **N=5 only/final** (no N=6; G0/G1/G7/G8 stay manual/human).

## 4. Step 2 — spec contract + checker records + evidence bundle

**Spec structural rules (C2 — exact, conservative/fail-closed):**

- `spec.md` must resolve inside the intent dir, UTF-8. Fenced code blocks (```` ``` ```` lines) and **HTML comment regions are ignored** for all structural checks and AC extraction (F1 hardening).
- **Spec-version line:** exactly one line (outside fences/comments) containing `**Spec version:**`; on that line must appear anchored intent token `INT-YYYYMMDD-NN` == intent dir name and anchored version token `vX.Y` (`(?<![\w.])v\d+\.\d+(?![\w.])`) == approved spec version (`read_approved_spec_version`); all version tokens on the line must be identical (`v0.1.2` / multiple distinct values → `C2_SPEC_VERSION_INVALID`); mismatch vs approved → `C2_SPEC_VERSION_MISMATCH`.
- **Required H2 headings** (each exactly 1, body non-empty): `## 2. ... เป้าหมาย ... ไม่ใช่เป้าหมาย ...` · `## 3. ... acceptance criteria ...` · `## 4. ... security ...` · `## 5. ... ux ... أو brand ...` (either `ux` or `brand`) · `## 6. ... data ... privacy ...` · `## 7. ... dependenc ... ข้อจำกัด ...` · `## 8. ... ธง ... flags ...` · `## 12. ... change log ...`.
- **§2:** body must contain `**เป้าหมาย:**` and `**ไม่ใช่เป้าหมาย:**`.
- **§3 AC presence + testability (F1):** spec AC token list `\bAC-\d+\b` must be non-empty; AC table rows = non-separator `|` lines containing an AC token and pipe count ≥4 — at least 1 required; **every** AC row must contain a test reference token matching `(?i)(\btests?\b|\btest_[A-Za-z0-9_]+\b|\bTest[A-Za-z0-9_]*\b|::test_)` word-boundary anchored (plain substring `latest`/`contest`/`attest`/`greatest` no longer passes). Presence-only — semantic test adequacy is human judgment.
- **§4 security/threat-model (F3):** body must contain word-boundary keywords (ASCII case-insens) `asset`, `trust boundary`, `abuse`, `data classification`, `secret`; plus **≥1 declaring line** matching `(?i)data\s+classification[*_`:\s]*\b(public|internal|confidential|secret)\b` — `data classification: internal` / `**Data classification:** internal` passes; a mention line without value (e.g. abuse case) does not fail the whole check (Product read-back note 1 interpretation); `not internal` / missing value → `C2_DATA_CLASSIFICATION_MISSING`.
- **§8 flags table + statuses (F2):** header = exactly one line starting `|` containing both `สถานะ` and `ผู้อนุมัติ`, 5 cells; next line separator `^\|[\s:\-|]+\|$`; data rows = consecutive `|` lines after separator, ≥1, each 5 cells; cell 1 contains `🚩\s*\d+` id (duplicates block); status cell (after stripping `*`/`_`/backtick + whitespace) leading ASCII word token case-insens ∈ `resolved`/`accepted`/`deferred` — trailing text allowed (e.g. `resolved (tracker Owner open non-blocking)` passes); `open`/`pending`/placeholder/empty → `C2_FLAG_STATUS_INVALID`; approver cell non-empty and not placeholder `-`/`—`/`TBD`/`?`; **any `🚩\s*\d+` row in §8 outside the validated contiguous block → `C2_FLAG_ROW_UNCHECKED`**.
- **§12 Change Log:** body must contain a non-separator `|` data row containing the current version token.
- Historical specs (N=1–N=4) have flags with status `open` and are **not** re-validated; G2 applies to new specs (from N=5 onward).

**Checker records (C3):** CTO + CyberSec required (review-record v1 base, `gate: "G2"`, no record extension); CEO optional:

```json
{
  "schema_version": 1,
  "intent": "INT-20261220-02",
  "gate": "G2",
  "verifier": {"id": "architect-songsak", "role": "cto"},
  "maker": {"id": "product-produck", "role": "product"},
  "verdict": "pass",
  "head_sha": "<40-hex lowercase>",
  "spec_version": "v0.1",
  "checked_at": "2026-12-20T08:00:00Z",
  "findings": {"blocking": 0, "non_blocking": 2, "items": []},
  "artifacts": [
    {"path": "spec.md", "sha256": "<64-hex>"}
  ]
}
```

- **CyberSec record** identical with `"verifier": {"id": "cybersec-sai", "role": "cybersec"}` + `"severity_max": "low"` + `"unresolved_high_critical": 0` (writer/schema enforces these for role `cybersec`; gate requires `unresolved_high_critical == 0`).
- **CEO record (optional, 0 or 1):** `"verifier": {"id": "ceo-tebo", "role": "ceo"}` — included in `checker[]` + `records.ceo` when present; invalid/non-pass/ambiguous blocks; override must enumerate siblings.
- **`maker`** = spec author role `product` (`product-produck`) ≠ verifier ids; transition `actor` = `product-produck` (role `product`) with `actor.record` = CTO record pointer.
- **Override semantics (F2 pattern):** `--cto-record` / `--cybersec-record` / `--ceo-record` replace default discovery but must resolve inside the intent dir and must **enumerate every discovered sibling** — any omitted file blocks (`C3_CTO_RECORD_EXTRA` / `C3_CYBERSEC_RECORD_EXTRA` / `C3_CEO_RECORD_EXTRA`). Never omit an unfavourable record.
- **Audit-log rule (G5 lesson):** never put `transitions.jsonl` or `gate-attempts.jsonl` (or a symlink/alias resolving to them) in record `artifacts[]` — mutable append-only logs self-invalidate content-addressed pointers. Gate blocks `C7_AUDIT_LOG_ARTIFACT`.
- **Spec sha binding (F3, accepted boundary):** C3 binds records to `spec_version` only (follows spec as written; no extra C3 sha rule / schema change). Controls: reviewer checklist requires record `artifacts[]` to include `spec.md` pointer with sha256 == current `spec.md`; C5 fail-closed verifies `spec.md` in `SHA256SUMS.txt`; the G3 plan spec-ref sha256 is the hard later safety net.

**Evidence bundle** (`gates.G2.required_evidence` — all in `SHA256SUMS.txt`, relative paths only, inside intent dir):

| token | resolves to | source |
|:------|:------------|:-------|
| `spec.md` | `spec.md` | literal |
| `SHA256SUMS.txt` | `SHA256SUMS.txt` | literal (exists + every line verified) |
| `cto_record` | `records/g2-cto*.json` (selected record) | CTO feasibility record |
| `cybersec_record` | `records/g2-cybersec*.json` (selected record) | CyberSec security-section record |
| `g2_facts` | `automation/g2-facts-*.json` | facts |
| `pr_commit_ref` | facts rel path (facts carries `pr` + `head_sha`) | facts |

- **No `plan.md` token** — plan does not exist yet at G2. Optional CEO record is not a required token (operator should still include it in `SHA256SUMS.txt` for hygiene).
- Generate `SHA256SUMS.txt` after all edits: `sha256sum spec.md records/g2-cto-*.json records/g2-cybersec-*.json [records/g2-ceo-*.json] automation/g2-facts-*.json > SHA256SUMS.txt`.

## 5. Step 3 — run the gate

```bash
# dry-run first (default)
python3 scripts/sdlc-gate.py g2 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g2-facts-<ts>.json \
  --head <head_sha> --pr <n>

# apply (after dry-run looks right)
python3 scripts/sdlc-gate.py g2 --intent-dir bus/evidence/sdlc-loop/<INTENT> \
  --facts bus/evidence/sdlc-loop/<INTENT>/automation/g2-facts-<ts>.json \
  --head <head_sha> --pr <n> --apply --invoked-by qa
```

Flow: assessment report `automation/g2-assessment-<ts>.json` → pass: transition appended via writer (`spec → plan`, `prior_attempts[]`, `automation.attempts_log_sha256`, marker `note`) → blocked: attempt appended via `append-attempt` (`attempt_id <INTENT>-G2-<n>`, max+1) → verify `python3 scripts/sdlc-transition.py validate --intent-dir <INTENT>` exit 0 (cursor `plan`).

## 6. Structural-only scope & limits (COO condition N=5 — F5/F6)

| Gate DOES | Gate DOES NOT |
|:----------|:--------------|
| Check existence/structure/presence of `spec.md` (headings, header binding, goals markers, AC table + test token, §4 keywords + declaring data-classification line, §8 flags table statuses/approver + remainder scan, Change Log row) | Judge spec/threat-model quality, adequacy of AC testability, correctness of flags resolution or data classification value (Product/CTO/CyberSec judgment) |
| Verify CTO + CyberSec checker records (CEO optional) are valid, role-correct, bound, and `verdict == "pass"` (rejects any non-pass verdict, blocking > 0, CyberSec unresolved > 0) | Create, edit, or infer a verdict; write/edit checker records; supply a default verdict when records are missing |
| Require `structural_only: true` + exact statement in out/assessment + transition `note`; reject with `C6_MARKER_INVALID` exit 2 if marker contract is broken | Override verdict (`--verdict`/`--force` → exit 2); waive security/veto (no `--waiver`; `security_record: null`, `approval: null`) |
| Treat CyberSec security-section review as the CyberSec checker record (role `cybersec`, verdict pass, unresolved 0) — G2 is not in `security.required_gates` | Claim `security_record` exists at G2; full structured veto hook + Owner waiver remain at G5/G6 |

- **Marker exact string (em dash U+2014):** `structural only — judgment ยังเป็น Product/CTO/CyberSec` — in out JSON, assessment report (`structural_only: true` + `structural_only_statement`), and pass transition `note` `automated by sdlc-gate-g2 (N=5) · structural only — judgment ยังเป็น Product/CTO/CyberSec`.
- **Attempt entry has no `note` field** (schema unchanged): marker is reachable via `assessment_report` pointer.
- **No waiver / no security record:** G2 is not in `security.required_gates` (`["G5","G6"]`); `security_record: null`, `approval: null`; CyberSec veto / non-pass / `unresolved_high_critical > 0` → block; `security-veto` label → block at C4; full veto hook lives at G5/G6.
- **Doc nit:** 16 hook test classes cover AC-1..AC-19; AC-20..AC-22 are evidence/process ACs (red→green, change control/rollout, dogfood + self-application).

## 7. Audit trail (M1) + writer automated-record rules

- **SDLC audit trail = `transitions.jsonl` + `automation/gate-attempts.jsonl`** — append-only JSONL via `scripts/sdlc-transition.py` only (`flock` + `O_APPEND` + `fsync` + validate-before-append).
- Writer changes for G2 are additive, **exactly 2 edits**: `refs.head` required for **automated** G2 pass (`needs_head = gate in ("G4","G5","G6") or (gate in ("G3","G2") and automation is not None)`) and `_check_automated_records` covers G2 (`("G2","G3","G4","G5","G6")`). **Legacy/pre-gate manual G2 passes (`automation: null`, `refs.head: null` — closed intents and the real `INT-20261220-02` G2 transition) remain valid** without `refs.head` for backward compatibility. `_check_security_record` remains G5/G6 only. review-record v1 schema/template/`RECORD_OPTIONAL` untouched.
- Every `--apply` non-pass writes an attempt; no skip flag; attempt write failure → exit 2; corrupt/missing attempts log in validate → fail-closed.
- Pass entry `prior_attempts[]` + `automation.attempts_log_sha256` cross-link to attempt lines.

## 8. Pinned sha self-check + re-pin (I2 / P4-5)

- Before evaluating, gate compares sha256 of `scripts/sdlc-gate.py` and `scripts/sdlc-transition.py` against `rehearsal-manifest.json` `automation[].sha256`.
- Missing/unreadable/invalid manifest/config/facts, missing pin, disabled gate (`gates.G2.enabled != true`), or sha mismatch → **exit 2** (no attempt, no transition).
- Constants in pinned script (not config): `PR Intent / Spec Check`, `app_id 15368`, `security-veto`, gate name `sdlc-gate-g2`, structural-only statement, actor `product-produck` (role `product`), slot roles `cto`/`cybersec`/`ceo`, `C3_*_RECORD_EXTRA`, `C2_FLAG_ROW_UNCHECKED`.
- **Change control (P4-5/I2):** editing gate/writer/config → `gates.G2.enabled=false` + `gates.G3.enabled=false` + `gates.G4.enabled=false` + `gates.G5.enabled=false` + `gates.G6.enabled=false` + re-rehearse G3/G4/G5/G6 + G2 rollout + manifest re-pin (`evidence_ref` → `phase4/G2/hook-tests/`) + new COO sign-off before enabling. `--now` test-only env guard.

## 9. Disable / rollback / correction

| Level | Action | Evidence |
|:--|:--|:--|
| Disable (immediate) | set `gates.G2.enabled: false` (commit) → gate refuses `--apply` exit 2 | commit hash + exit-2 run; append register note |
| Revert | `git revert <commit>` — additive files, no migration; transitions/attempts untouched | revert commit + CI green |
| Correction | append `verdict: "superseded"` + `supersedes {sha256}` pointing at the G2 pass line via writer → replay restores `cursor = spec` → re-run gate | writer validate + replay + notify COO + register note |
| Spec amended after G2 | spec bump changes version/sha → old G2 entry/records binding mismatch → supersede + re-run gate after new review (fail-closed) | findings + audit trail |
| Rehearsal | dry-run fixture (no append) → apply pass (cursor `plan`) → disable 2 → pin mismatch gate 2 / writer 2 → supersede replay (cursor `spec`) → re-enable apply (cursor `plan`) → blocked apply 1 (attempt written, `validate-attempts` 0, transition unchanged) | `bus/evidence/sdlc-loop/phase4/G2/hook-tests/rollout-rehearsal.log` |

## 10. Roles / identity (M4)

- `config/sdlc-identities.json` canonical ids; writer/gate enforce canonical ids + registry roles.
- `gate_roles.G2`: `maker_roles: ["product"]`, `checker_roles: ["cto","cybersec","ceo"]`; transition actor canonical `product-produck` (role product); record `maker` = author role product (`product-produck`) ≠ verifiers; checker ids distinct + ≠ actor; no self-approval; `actor.record` = CTO record pointer.
- Identity trust is role-level (single GitHub account — EX-1 §1.8 residual); checker records are human-written verdicts — gate only validates structure/role/binding/hashes.

## 11. Reviewer checklist — evidence hygiene (I7)

- [ ] No secrets/tokens/PII in records, attempts, assessment reports, facts or findings (`docs/API-KEY-PROTECTION.md`)
- [ ] Facts collected immediately before `--apply`; reviewer live-checks PR state/labels/head; `collected_by` canonical; `PR Intent / Spec Check` success app_id 15368; no `security-veto` label; `changed_files` touching `.github/workflows/**` flagged/verified
- [ ] `gates.G2.required_checks` (4) == branch-protection snapshot; all required checks success + app_id match (I3)
- [ ] Spec structure truly maps every AC (gate checks token presence only — Product/CTO/CyberSec verify semantic adequacy); no required heading/AC/flags hidden in fences or HTML comments (gate ignores those); flags table has no `🚩N` rows outside the validated block (F2)
- [ ] CTO + CyberSec records: canonical role `cto`/`cybersec`, **maker role `product`** ≠ verifier, `verdict: pass`, `findings.blocking: 0`, CyberSec `severity_max` valid + `unresolved_high_critical: 0`, bindings intent/gate/head/spec version; CEO record (optional 0/1) valid+pass+included; overrides enumerate all sibling records (no omitted record)
- [ ] Record `artifacts[]` include `spec.md` pointer matching current sha256 (F3 control — gate C3 itself binds spec_version only); no mutable audit logs (`transitions.jsonl` / `gate-attempts.jsonl`) in any record `artifacts[]` (`C7_AUDIT_LOG_ARTIFACT`)
- [ ] `SHA256SUMS.txt` covers spec.md, CTO record, CyberSec record, facts (+ CEO record if present) — hash after all edits, verified OK
- [ ] Marker fields present (`structural_only: true` + exact statement in assessment/out; transition `note`; attempt has no `note` but its assessment_report carries marker)
- [ ] `gates.G2.enabled`, `gates.G3.enabled`, `gates.G4.enabled`, `gates.G5.enabled`, `gates.G6.enabled` remain `false` in the implementation PR; enabling commit separate after COO sign-off (I4)
- [ ] Spec-stage CyberSec security-section review captured in CyberSec checker record (not `security_record`); content judgment stays human

## 12. Boundaries (accepted-risk — N=5 only / final)

- **CEO accepted-risk 2026-12-20 (N=5 only):** `PR Intent / Spec Check` + `Security Veto Label Check` are not branch-protection required checks; compensating controls C4 (`PR Intent / Spec Check` success app_id 15368; no `security-veto` label; required checks + I3) enforce fail-closed. **N=5 is the final N** (no N=6; G0/G1/G7/G8 stay manual/human); OQ-P4-3 Owner tightening tracker open, non-blocking.
- **Scope:** G2 only (`g2`) · no G0/G1 automation · G7/G8 never automated · no auto-trigger/daemon/auto-merge/deploy · no `.github/workflows/**` / registry / review-record schema/template changes · locked tests 7 untouched · historical specs not re-validated.

## 13. Status / evidence

- **Status: N=5 / G2 ENABLED (2026-12-19).** COO-SIGNOFF `2026-12-19T21:10:47Z` · independent review `bus/evidence/sdlc-loop/phase4/G2/coo-review-2026-12-20.md` sha256 `5f3fee86888dff825b227e7e2cf4d2552fcacaf71c880e43b8d1a5b842d7ef71`.
- Implementation: commits `70a83c292742361c0b697837816c791c5dbd7768` (red) → `113d797f3c9612ca1baeb5cbbcd9a756716b1327` (green) → `ef80d3404a2cea8bff34d38c12d16f55aa2dfc3b` (docs/config) · enabling commit `5ee26d740b0c0ed3445aa801a41a106ab7ac06b6` (`gates.G2.enabled: false → true` + `gates.G3.enabled: false → true` + `gates.G4.enabled: false → true` + `gates.G5.enabled: false → true` + `gates.G6.enabled: false → true`, only `config/sdlc-loop.json`) · test-alignment `0e8e9ae0dcc7a6abfe6571b7e293f7b6a96278f9` · PR #246 merged `af2b99f39ae7ee2b51f66330de6f04965d3ec586`.
- **`gates.G2.enabled = true`**, **`gates.G3.enabled = true`**, **`gates.G4.enabled = true`**, **`gates.G5.enabled = true`**, **`gates.G6.enabled = true`** in `config/sdlc-loop.json` (G0–G1/G7/G8 remain `false`; order G5 → G4 → G6 → G3 → G2 complete — N=5 final gate).
- Intent: `INT-20261220-02` · spec v0.1 (`429af5de…`) · plan v0.1 (`9b58bcd4…`) · evidence: `bus/evidence/sdlc-loop/phase4/G2/hook-tests/` (hook-red/green, commit-order-proof, rollout-rehearsal, SHA256SUMS) + `bus/evidence/sdlc-loop/INT-20261220-02/logs/` (re-rehearsal, CI exact invocation, validate, notes-addendum).
- Hook tests: `tests/test_sdlc_gate_g2.py` (hermetic, no network, no skips/xfails; 232 passed) · re-rehearsal: `tests/test_sdlc_gate_g3.py` (207 passed) + `g4` (193) + `g5` (102) + `g6` (209) stay green; writer 94 passed.
- Register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=5 row + COO-SIGNOFF + ENABLED/MERGED entries (N=5 enabled 2026-12-19).

*INT-20261220-02 · spec v0.1 (approved 2026-12-20) · plan v0.1*
