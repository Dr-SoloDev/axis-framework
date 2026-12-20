# SDLC Phase 4.0 Foundations — Runbook (writer, records, veto, PR checks, rehearsal)

> **Intent:** INT-20261215-02 · **Spec:** v0.2 (approved 2026-12-15) · **Plan:** v0.3 (approved 2026-12-15)
> **Scope:** Phase 4.0 foundations (P4-1, P4-2, P4-3, P4-5, P4-6) — **ไม่ implement N=1 gate** (`scripts/sdlc-gate.py g5` = intent ถัดไป)
> **Status:** active (2026-12-15) · **Owner:** CTO → Engineering · **Policy co-owner:** COO
> **No auto-trigger / daemon / auto-merge / auto-deploy** — ทั้งหมดเรียกผ่าน CLI โดย operator/agent

## 1. Files / config

| Path | หน้าที่ |
|:-----|:--------|
| `config/sdlc-loop.json` | config เดียว (M6): `identities_file` · `rehearsal_manifest` · `security.required_gates` (G5,G6) · `gate_roles` G0–G8 · `gates.<G>.enabled=false` (default) · `gates.G5.required_checks` |
| `config/sdlc-identities.json` | identity registry (M4): canonical id → `{role, aliases[]}` — ครอบทุก role ใน gate map (`engineering-changful`, `qa`, `cybersec-sai`, `architect-songsak`, `product-produck`, `ceo-tebo`, `owner-dr-solodev`, `minimal-change-engineer`, `devops-automator`, `sre`) |
| `scripts/sdlc-transition.py` | **P4-6** writer/validator: `append` · `append-attempt` · `validate` · `validate-attempts` · `validate-record` |
| `scripts/validate-security-veto-label.py` | **P4-2** PR label check `security-veto` |
| `scripts/validate-pr-intent.py` | **P4-3** PR intent id + spec version check |
| `scripts/validate-rehearsal-freshness.py` | **P4-5** rehearsal manifest freshness validator |
| `docs/templates/loop/review-record.md` + `.schema.json` | **P4-1** review-record v1 template/schema |
| `docs/runbooks/rehearsal-manifest.json` | **P4-5** hash-pinned rehearsal manifest |
| `docs/runbooks/sdlc-gate-g4.md` | **N=2** G4 (build → test) gate runbook — **enabled 2026-12-19** (`gates.G4.enabled=true`, `gates.G5.enabled=true` re-enabled; COO-SIGNOFF `2026-12-19T12:53:13Z`; INT-20261219-01) |
| `docs/runbooks/sdlc-gate-g6.md` | **N=3** G6 (review → deploy) gate runbook — **enabled 2026-12-19** (`gates.G4.enabled=true`, `gates.G5.enabled=true`, `gates.G6.enabled=true`; COO-SIGNOFF `2026-12-19T15:42:31Z`, review `ea024ba8…`; INT-20261219-02) |
| `docs/runbooks/sdlc-gate-g3.md` | **N=4** G3 (plan → build) structural-only gate runbook — **enabled 2026-12-19** (`gates.G3.enabled=true`, `gates.G4.enabled=true`, `gates.G5.enabled=true`, `gates.G6.enabled=true`; COO-SIGNOFF `2026-12-19T18:23:47Z`, review `f561a2a3…`; INT-20261220-01) |
| `docs/runbooks/sdlc-gate-g2.md` | **N=5** G2 (spec → plan) structural-only gate runbook — **enabled 2026-12-19** (`gates.G2.enabled=true`, `gates.G3.enabled=true`, `gates.G4.enabled=true`, `gates.G5.enabled=true`, `gates.G6.enabled=true` — order G5→G4→G6→G3→G2 complete; COO-SIGNOFF `2026-12-19T21:10:47Z`, review `5f3fee86…`; INT-20261220-02) |
| `docs/runbooks/ROLLBACK-REHEARSAL-POLICY.md` | **P4-5** re-rehearsal policy |

## 2. Writer/validator usage (`scripts/sdlc-transition.py`)

```bash
python3 scripts/sdlc-transition.py append --intent-dir <dir> --entry -            # JSON entry via stdin (schema v1)
python3 scripts/sdlc-transition.py append-attempt --intent-dir <dir> --entry <f>  # automation/gate-attempts.jsonl
python3 scripts/sdlc-transition.py validate --intent-dir <dir>                    # transitions (+ attempts + cross-links)
python3 scripts/sdlc-transition.py validate-attempts --intent-dir <dir>
python3 scripts/sdlc-transition.py validate-record --file <record.json>           # review-record v1
```

- **Exit codes:** `0` = ผ่าน · `1` = validation/policy findings (ไม่เขียนอะไร) · `2` = usage/config/unreadable (fail-closed)
- Mechanics: `flock` + `O_APPEND` + `fsync` + validate-before-append · **append-only** (ไม่มี edit/delete) · writer stamp `recorded_at` (UTC, non-decreasing, `ts ≤ recorded_at`) · alias → canonical id · validate-before-append ตรวจไฟล์ทั้งไฟล์ก่อนเขียน
- `--config <path>` (default `config/sdlc-loop.json`) · **`--now <YYYY-MM-DD|ISO>` = test/harness only** — ต้องมี env `SOLOCORP_SDLC_TEST_ONLY=1` ไม่งั้น exit 2; production ใช้ UTC ปัจจุบัน
- **Approved spec version:** อ่านจาก `<intent-dir>/spec.md` header `**Spec version:** vX.Y` (strict) — missing/unparseable → exit 2 fail-closed · **future caveat (Q2):** ถ้า spec ถูก amend (header เปลี่ยน) entry เก่าจะ validate ไม่ผ่าน → intent อนาคตต้อง snapshot approved version ณ G2 หรือรองรับ `--spec-version`
- Legacy: `transitions.jsonl` ที่ทุกบรรทัดไม่มี `schema_version` → `validate` รายงาน `legacy: true` + `legacy_findings[]` แยก, exit 0, ไฟล์ไม่ถูกแก้ (ห้าม rewrite `INT-20261215-01`)

### 2.1 Schema v1 (สรุป — ฉบับเต็ม `spec.md` Appendix B)

- **transitions entry:** `schema_version` · `ts` · `recorded_at` (writer stamp) · `intent` · `gate` · `from`/`to` · `verdict ∈ {pass, superseded}` · `actor {id, role, record}` · `checker[] {id, role, record}` (array ≥1 · `actor.id ∉ checker ids`) · `security_record {path, sha256} | null` · `artifacts[]` · `refs {pr, head, ci_run}` · `approval (waiver|null)` · `automation {name, version, script_sha256, invoked_by, attempts_log_sha256?} | null` · `recorded_by ∈ {writer, manual-bootstrap}` · `prior_attempts[]` · `supersedes {sha256} | null` · `note?`
- Replay: `active` = pass entries ที่ line sha ไม่อยู่ใน `superseded_set` · chain `active[i].from == active[i-1].to` · `active[0]` = G0 idea→intent · cursor = `active[-1].to` (ไม่มี active = `idea`) · superseded entry ไม่เลื่อน state · duplicate active gate → reject
- Path rules: relative เท่านั้น (ห้าม absolute/`..`) · resolve ตาม symlink ต้องอยู่ใต้ intent dir หรือ `repo:` (ใต้ repo root) · sha256 ตรงไฟล์จริง
- Gate role map ตาม FOUNDATION §2.2 + `gate_roles` (`config/sdlc-loop.json`)

## 3. Bootstrap rule (M2 — `INT-20261215-02` เท่านั้น)

- **ระหว่างที่ writer ยังไม่ merge (bootstrap permit เปิด — G4/G5):** entries ของ `INT-20261215-02` เขียนมือได้แบบ schema v1: `automation: null` · `recorded_by: "manual-bootstrap"` · `prior_attempts: []` · `actor.record: null` · `refs {pr, head, ci_run}` · `ts ≤ recorded_at` · canonical ids · artifacts sha จริง
- **ก่อน writer merge:** owner Product/CEO ต้อง **normalize** bootstrap entries (`G0–G3`) ให้ครบ schema ก่อน merge (ระหว่าง permit ยังเปิด)
- **หลัง writer merge:** รัน `python3 scripts/sdlc-transition.py validate --intent-dir bus/evidence/sdlc-loop/INT-20261215-02` ทันที → บันทึก findings ใน `PHASE4-REGISTER.md` (CTO) · **ห้าม append/แก้มืออีก (writer-only) — ห้าม rewrite audit trail**

## 4. Attempts (`automation/gate-attempts.jsonl`) — OQ-P4-1

- **Audit trail = `transitions.jsonl` (state transitions) + `automation/gate-attempts.jsonl` (gate evaluation verdicts)** — append-only JSONL ใน intent dir เดียวกัน · retention 90 วัน (Q12) · ไม่ผลัก git (Q4)
- Entry: `attempt_id` `<intent>-<gate>-<n>` (n = max+1 ต่อเนื่อง; duplicate invocation = `n+1` ไม่ dedup) · `verdict ∈ {fail, blocked, error}` · `findings[] {code, severity, blocking, detail, evidence_ref}` · `inputs {facts {path, sha256}, head_sha, pr}` · `assessment_report {path, sha256}` · `automation {name, version, script_sha256, invoked_by}` · `actor` · `checker[]` · `artifacts[]`
- Writer-only (`append-attempt`) · missing/unreadable attempts log ที่ถูกอ้าง → exit 2 fail-closed
- Cross-link: pass entry `automation.attempts_log_sha256` = sha256 ของ attempts log · `prior_attempts[] = [{attempt_id, entry_sha256}]` ต้องชี้ attempt (intent+gate เดียวกัน) และ sha ตรง

## 5. Review record (P4-1) + CyberSec veto/waiver (P4-2)

- **`engineering_code_review` (CTO MCP) = declared not used** (OQ-P4-4 B) — คง `not_implemented`; structured **review-record v1** (`docs/templates/loop/review-record.md`) เป็นเส้นทางหลัก
- Automated G5/G6 pass (`automation != null`) ต้องมี `actor.record` + `checker[].record` non-null; `checker[].record` เป็น review-record JSON valid · `verifier.role ∈ checker_roles[gate]` + ตรง checker role/id · `verifier.id != maker.id` · `verdict == "pass"` · freshness binding `intent`/`gate`/`head_sha == refs.head`/`spec_version == approved` · sha ตรง
- Manual-bootstrap (`automation == null`): record = md path+sha หรือ `null` ได้
- **Security gates (G5, G6) — `verdict: pass` เท่านั้น:** `security_record {path, sha256}` non-null required · record ต้องเป็น review-record v1 ที่ `verifier.role == "cybersec"` + `severity_max ∈ {none,low,medium,high,critical}` + `unresolved_high_critical` (int ≥ 0) · binding ชุดเดียวกับข้างบน · **`verdict: veto` หรือ `unresolved_high_critical > 0` → block** เว้นแต่มี `approval` waiver ของ Owner
- **Waiver (`approval` object):** `{type:"waiver", approver, reason, expires_at:"YYYY-MM-DD", scope, ref:{path,sha256}}` ครบทุกฟิลด์ · security waiver approver role ต้องเป็น `owner` · หมดอายุ (`expires_at < วันที่ประเมิน UTC`) / ไม่มี expiry / ref sha ไม่ตรง → reject (fail-closed)
- **Audit-log artifact rule (G5 recovery lesson — `bus/evidence/sdlc-loop/INT-20261219-01/logs/g5-recovery-incident-2026-12-19.md`):** review-record `artifacts[]` (และ waiver `ref`) **ห้าม** ชี้ mutable audit logs (`transitions.jsonl`, `gate-attempts.jsonl`) — record ถูก hash-pin โดย transition entry / SHA256SUMS แต่ log เปลี่ยนทุกครั้งที่ append → content-addressed pointer เก่าทันที (self-invalidating) · G6 gate บังคับด้วย `C7_AUDIT_LOG_ARTIFACT` (normalized resolved path + suffix + waiver ref) · runbook/template มี checklist rule สำหรับ record ใหม่ทุกชนิด
- `superseded` entry ไม่ต้องมี `security_record` / ไม่ re-bind (บังคับเฉพาะ pass)
- Gates นอก `security.required_gates` (เช่น G4) ไม่บังคับ security record

## 6. PR template + checks (P4-3 / P4-2)

- `.github/pull_request_template.md`: Intent id · Spec version (+sha256) · Plan version · Evidence dir · Rollback
- **"PR Intent / Spec Check"** (`pull_request` only — job-level `if:`): title/body ต้องมี `INT-\d{8}-\d{2}` + `v\d+\.\d+` · exemptions: head ref `dependabot/**` หรือ label `no-intent` (CEO/Owner สั่งเท่านั้น) · fail-closed exit 2 บน input error
- **"Security Veto Label Check"** (`pull_request` only): มี label `security-veto` → exit 1 · ไม่มี → 0
- CI jobs ใช้ `permissions:` ขั้นต่ำ (`contents: read`, `pull-requests: read`, `issues: read` สำหรับ labels API) + token เฉพาะ step env + `fetch-depth: 0` · **base-first** (ใช้ validator จาก `$BASE_SHA` ถ้ามี; fallback head copy เฉพาะ bootstrap PR) — residual F3 🚩20/🚩8: checks ยังไม่ required จนกว่า Owner/CEO เปิด + CODEOWNERS
- labels `security-veto` / `no-intent` ยังไม่ถูกสร้างใน repo (🚩8 deferred — Owner/CEO)

## 7. Rehearsal policy (P4-5)

- Policy: `docs/runbooks/ROLLBACK-REHEARSAL-POLICY.md` · Manifest: `docs/runbooks/rehearsal-manifest.json` · Validator: `python3 scripts/validate-rehearsal-freshness.py` (0 fresh · 1 stale · 2 error)
- แก้ runbook/script/config/gate/writer ที่ pin → stale ทันที → re-rehearse + อัปเดต manifest (hash, date, evidence, RTO) + COO sign-off ใหม่ถ้าแตะ automation
- `app :8766` real-process restart — **CLOSED 2026-12-20** (PASS, RTO **1044 ms**, evidence `bus/evidence/2026-12-20/rollback-rehearsal/path-c-app/`; removed from manifest `unrehearsed[]` + route `rollback-app-busd-restart.md`)

## 8. Disable / rollback

- `git revert <commit>` ต่อ component (หรือ revert PR) — additive tracked files, ไม่มี migration
- `gates.<G>.enabled` default `false` ทุก gate — N=1 gate จะปฏิเสธ `--apply` (exit 2) จนกว่า COO sign-off + enabling commit แยก
- Entry ผิด → append `verdict: "superseded"` + `supersedes {sha256}` (gate เดียวกัน) → replay คืนสถานะ (แจ้ง COO + note register) · ห้ามลบ/แก้ entry
- ไม่มี auto-trigger / daemon / auto-merge / auto-deploy — เรียกโดย operator/agent ผ่าน CLI

## 9. Reviewer checklist — evidence hygiene (I7)

- [ ] ไม่มี secret/token/PII ใน records/attempts/facts/assessment/findings (FOUNDATION §4.2; `docs/API-KEY-PROTECTION.md`)
- [ ] ไม่เก็บ env/headers/raw PR body ทั้งก้อนใน evidence
- [ ] `actor.id ∉ checker ids` (maker ≠ checker) · canonical ids · role ตรง gate
- [ ] automated G5/G6 pass มี record non-null + binding ครบ · security_record (G5/G6 pass) valid
- [ ] artifacts/facts/refs sha ตรง · path ไม่หลุด intent dir/repo root
- [ ] waiver (ถ้ามี) มี expires_at ยังไม่หมดอายุ + approver Owner (security) + ref sha ตรง
- [ ] review-record `artifacts[]` / waiver `ref` ไม่ชี้ mutable audit logs (`transitions.jsonl`, `gate-attempts.jsonl`) — G6 gate `C7_AUDIT_LOG_ARTIFACT` (G5 recovery lesson: `INT-20261219-01/logs/g5-recovery-incident-2026-12-19.md`)

## 10. Deferred contracts → N=1 intent (explicit — CTO C2)

N=1 gate (`scripts/sdlc-gate.py g5` — implement แล้วใน intent `INT-20261215-03` · runbook `docs/runbooks/sdlc-gate-g5.md` · **`gates.G5.enabled = true` since 2026-12-15** — COO-SIGNOFF `2026-12-15T09:06:30Z` review sha256 `c15e696dd185c094975a41dc18dce75f0fe6ca9e8efa797bc889bfa3edc2451a` · enabling commit `30e4b78ee4443e9a0fab187b912d011d25cf4826` · test-alignment `07a754b6038b6f675bd4e6b290b872ea275b582c` · PR #233 merged `c07e4a71b6261f92d05b5bb39c6a5cf5d2c8768f` · register `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md`) **ต้อง** ทำตาม contract:

1. **I2 — pinned sha self-check:** gate ตรวจ pinned sha ของ `scripts/sdlc-gate.py` + `scripts/sdlc-transition.py` เทียบ `docs/runbooks/rehearsal-manifest.json` ก่อนทำงาน — ไม่ตรง/หาย → exit 2 (config missing/disabled/pinned mismatch = runtime precondition failure · ไม่ถือเป็น evaluation · ไม่เขียน attempt)
2. **I6 — facts binding:** facts ต้องผูก `head_sha` · `pr` · `state` (open) · `base_ref` (main) · `app_id` ของ check · `command` · `timestamp` · `collected_by`; gate ตรวจ PR ยัง open / base main / head == `--head`
3. **M1 gate-side — forced attempt:** ทุก `--apply` ที่ evaluate แล้วไม่ pass → ต้อง append attempt (`append-attempt`) fail-closed (ไม่มี option ข้าม; เขียน attempt ไม่สำเร็จ → exit ≠ 0 ไม่ proceeds)
4. **I3 — required_checks equality:** `gates.G5.required_checks` ใน config ต้องเท่ากับ branch protection จริง ณ COO sign-off (+ snapshot ใน register)
5. **I4 — register + COO sign-off:** `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` fields ครบ + COO-SIGNOFF block + **enabling commit แยกหลัง sign-off**

## 11. Register / governance pointer

- `PHASE4-REGISTER.md` (CTO owner · append-only) · COO independent verification ก่อนเปิด N ทุกครั้ง (OQ-P4-7) · N นิยาม S6: "จำนวน transition ที่ deterministic gate เป็นผู้ตัดสิน+เขียน entry (เรียกโดย QA/operator ผ่าน CLI; ไม่มี auto-trigger)"
- Bootstrap validate ของ `INT-20261215-02` หลัง writer merge → บันทึก findings ใน register (ห้ามแก้ entry หลัง merge)

*Phase 4.0 — INT-20261215-02 · spec v0.2 (approved 2026-12-15) · plan v0.3*
