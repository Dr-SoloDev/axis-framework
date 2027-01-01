# SOP-08: Project Isolation — boundary ระหว่าง SoloCorp OS กับ external projects

**Owner:** CEO เทอโบ (synthesis) + CTO เวคเตอร์ (execution) + COO กิจ (gatekeeper)
**Version:** v1.0 (2026-12-28)
**Applies to:** ทุก agent, ทุก session, ทุก commit — ครอบคลุม SoloCorp OS repo และทุก project repo ที่ใช้ OS เป็น tool
**ที่มา:** `docs/plans/PROJECT-ISOLATION-D1.md` (D1 amendments 10 ข้อ) · `decisions/ADR-048-project-isolation.md` (Proposed) · `docs/plans/POOL-AUDIT-D1.md`
**Cross-reference:** `sop/SOP-03-handoff.md` (handoff) · `sop/SOP-07-cross-instance-dispatch.md` (cross-instance) · `rules/01-receive.md` §3/§5 · `rules/04-safety.md`

---

## หลักการ

> **1 repo = 1 project** — SoloCorp OS = platform/tool เท่านั้น; project อื่น = repo แยก
> **ห้าม copy ข้าม repo** — ใช้ `references` (read-only) หรือ worktree แทน
> **MCP location-bound by design** — ห้าม pool ข้าม location; ห้าม spawn MCP ของ project A ให้ session ของ project B
> **Agent รู้ project boundary ก่อนทำงาน** — ผ่าน 4 ชั้น (bootstrap → rules → AGENTS.md → MCP guard)

---

## 1. Purpose & Scope

### Purpose
กำหนด boundary ที่ไม่มีวันปนกันได้เลย สำหรับ project ใดๆ (internal/external, product/tool, client work) ที่ SoloCorp OS ใช้เป็น platform/tool — ครอบคลุม:
- แยก Axis เอง (platform) vs GINVA (product) vs client work vs future products อย่างเด็ดขาด
- ป้องกัน: commit ผิด repo, แก้ไฟล์ผิด project, CI/test path ปน, agent สับสน, MCP location-bound contamination
- Scale ได้สำหรับ project อนาคต (ไม่จำกัดจำนวน) โดยไม่ต้องแก้ architecture ใหม่

### Scope
- **ทุก agent** (CEO, CTO, COO, Department Heads, specialists, Loop Runner, workers)
- **ทุก session** (interactive, automated, cron)
- **ทุก commit** (tracked + untracked)
- **ทุก project** ที่ใช้ SoloCorp OS เป็น tool (GINVA, client work, future products)

---

## 2. Procedure — 6 ขั้นตอน

### ขั้นที่ 1: เปิด session → ตรวจ pwd + git remote + project boundary (preflight)

**ทุก session ต้องรัน preflight ก่อนทำงาน:**

```bash
# 1. ตรวจว่าอยู่ repo ไหน
pwd
git rev-parse --show-toplevel
git remote -v

# 2. ตรวจ project identity (ถ้ามี)
cat .solocorp-project-id 2>/dev/null || echo "(no project id file — default solocorp)"
echo "SOLOCORP_PROJECT_ID=${SOLOCORP_PROJECT_ID:-(unset)}"

# 3. ตรวจ git status
git status --short
```

**Agent awareness Layer 1 (bootstrap):** `preflight_project_boundary()` รันตอน session bootstrap → ตรวจ repo ปัจจุบัน + project boundary ก่อนทำงาน (implement ใน D2).

**ผ่านเมื่อ:**
- `git rev-parse --show-toplevel` ชี้ไปที่ repo ที่ตั้งใจจะทำงาน
- `.solocorp-project-id` (ถ้ามี) ตรงกับ `SOLOCORP_PROJECT_ID` (ถ้า set) — ถ้า mismatch → **fail-closed** (หยุดทันที)
- ไม่มี unexpected dirty files ที่ไม่เกี่ยวกับงานนี้

**ถ้าไม่ผ่าน:** หยุด → รายงาน "blocked" + หลักฐาน (pwd, toplevel, remote, project id) → ไม่ทำงานต่อ

### ขั้นที่ 2: ถ้า task อ้าง project อื่น → หยุด แล้วเปิด session ใน repo ของ project นั้น

**Rule:** ห้ามสร้างไฟล์ที่มีชื่อ project อื่น (ginva, client name) ใน repo นี้ — ต้องไปที่ repo ของ project นั้น

**กรณีพบ task ที่อ้าง project อื่นขณะอยู่ใน SoloCorp OS repo:**

1. **หยุดทันที** — ไม่สร้างไฟล์ ไม่แก้ไข ไม่ commit
2. **แจ้ง Owner/CEO** ว่า task นี้เป็นของ project X → ต้องเปิด session ใน `/data/projects/<X>`
3. **เปิด session ใหม่** ใน repo ของ project นั้น (`cd /data/projects/<X>`)
4. รัน preflight (ขั้นที่ 1) ใน repo ใหม่
5. ถ้า project ต้องการใช้ SoloCorp OS เป็น tool → ใช้ `references` (read-only) หรือ worktree (แก้ไข) ตาม decision matrix (D1 §3)

**ห้าม:**
- ❌ copy ไฟล์จาก project หนึ่งไปอีก project
- ❌ spawn MCP ของ project A ให้ session ของ project B
- ❌ สร้างไฟล์ product/PRD/evidence ใน SoloCorp OS repo

### ขั้นที่ 3: สร้างไฟล์ → ตรวจว่าอยู่ใน repo ที่ถูกต้อง

**ก่อนสร้าง/แก้ไขไฟล์ใดๆ:**

```bash
# ตรวจ toplevel ก่อนเขียน
git rev-parse --show-toplevel
```

**หลังสร้างไฟล์:**

```bash
# ตรวจว่าไฟล์อยู่ใน repo ที่ถูกต้อง (ไม่ใช่ path ที่มีชื่อ project อื่น)
git status --short
# ถ้า path มีชื่อ project อื่น (ginva, client slug) → หยุด + ย้ายไป repo ที่ถูกต้อง
```

**OS-owned exception (A7):** SoloCorp OS repo อนุญาตให้เก็บ artifacts ของ OS เอง:
- `docs/prds/PRD-SOLOCORP-*`, `docs/prds/PRD-AXIS-*` — OS-owned → tracked
- GTM artifacts ของ OS เอง → tracked
- External project artifacts (`PRD-<external-slug>-*`, `docs/<external-slug>-go-public/`, `bus/evidence/<external-slug>-*/`) → **ต้องย้าย**ออก

**Agent awareness Layer 2 (rules):** `rules/04-safety.md` ระบุ "ห้ามสร้างไฟล์ที่มีชื่อ project อื่นใน repo นี้" + "ตรวจ `git rev-parse --show-toplevel` ก่อนแก้ไขไฟล์"

### ขั้นที่ 4: Commit → ตรวจ git status หา path ที่มีชื่อ project อื่น

**ก่อน commit ทุกครั้ง:**

```bash
# 1. ตรวจ git status
git status --short

# 2. ตรวจว่าไม่มี path ที่มีชื่อ project อื่น (GINVA, client slug)
git status --short | grep -iE "ginva|client-" || echo "OK: no cross-project paths"

# 3. ตรวจ tracked files ที่มีชื่อ project อื่น
git ls-files | grep -iE "ginva|client-" || echo "OK: no tracked cross-project files"

# 4. รัน local self-check (ถ้ามี)
python scripts/check-project-isolation.py 2>/dev/null || echo "(script not yet implemented — D2)"
```

**ผ่านเมื่อ:**
- `git status --short` ไม่มี path ที่มีชื่อ project อื่น
- `git ls-files | grep -i <project>` ว่าง (0 ไฟล์)
- local self-check (ถ้ามี) PASS

**ถ้าไม่ผ่าน:** หยุด → ย้ายไฟล์ไป repo ที่ถูกต้อง → รัน preflight ใหม่ → ไม่ commit จนกว่า clean

**Agent awareness Layer 4 (MCP guard):** env var `SOLOCORP_PROJECT_ID` + file at data root (`.solocorp-project-id`) = source of truth (ไม่ใช่ heuristic scan); ถ้า env var ไม่ตรงกับ file → fail-closed (A3/A10)

### ขั้นที่ 5: Cross-project handoff → ใช้ GitHub issue/PR หรือ references (read-only)

**ห้าม copy ไฟล์ข้าม repo** — ใช้วิธีเหล่านี้แทน:

| Use case | วิธี | รายละเอียด |
|:--|:--|:--|
| อ่าน docs/rules ของ OS จาก project อื่น | `references` (opencode.jsonc) | read-only, ไม่ copy, refresh auto |
| แก้ไข OS code จาก project อื่น | worktree | isolation, ไม่แตะ main branch |
| ใช้ department MCP (content, sales, ...) ใน project อื่น | standalone MCP + `SOLOCORP_DATA_DIR` | data root แยกต่อ project |
| Pin OS version ใน project ลูก | submodule | version lock (rare) |
| Handoff ข้าม project (control/data) | GitHub issue/PR | Issue = ช่องส่งงาน · PR = ช่องส่งผลกลับ (ตาม SOP-07 pattern) |
| Handoff ข้าม department ใน OS repo | Central Bus + SOP-03 | Head-to-Head ผ่าน Bus (Control/Data two-tier) |

**Cross-project handoff ผ่าน GitHub (ตาม SOP-07 pattern):**
- ผู้ส่ง: สร้าง Issue/PR พร้อม label `dispatch:cross-project` + ระบุ project ต้นทาง/ปลายทาง
- ผู้รับ: clone/pull repo ปลายทาง → ทำงาน → PR กลับ
- หลักฐาน: output + exit code + path/ขนาดไฟล์ อยู่ใน repo ปลายทาง

**Cross-reference:**
- `sop/SOP-03-handoff.md` — handoff payload + confirmation record (within OS repo / cross-dept)
- `sop/SOP-07-cross-instance-dispatch.md` — cross-instance dispatch (GitHub as bus)

### ขั้นที่ 6: New project creation checklist

**เมื่อสร้าง project ใหม่:**

- [ ] สร้าง repo ใหม่: `mkdir /data/projects/<new-project> && cd && git init`
- [ ] สร้าง child project template files (A8):
  - [ ] `opencode.jsonc` (references path relative, cwd ".", pool off, protocol pinned)
  - [ ] `AGENTS.md` (project boundary section — Layer 3 of A3)
  - [ ] `PROJECT.md` (project identity)
  - [ ] `.solocorp-project-id` (file at data root = source of truth for MCP guard, Layer 4 of A3)
- [ ] เพิ่ม OS เป็น references ใน `opencode.jsonc` ของ project ใหม่ (§3.1 of D1) — references path relative, cwd ".", pool off, protocol pinned
- [ ] ตั้ง `SOLOCORP_DATA_DIR` แยกสำหรับ MCP ที่ project ใหม่ใช้
- [ ] ตั้ง `SOLOCORP_PROJECT_ID` env var ตรงกับ `.solocorp-project-id` (fail-closed ถ้าไม่ตรง)
- [ ] เพิ่ม project name ลงใน CI gate pattern list / `config/project-registry.json` (§4.5 of D1) เพื่อป้องกัน cross-contamination
- [ ] รัน preflight (ขั้นที่ 1) ใน repo ใหม่
- [ ] ไม่ต้องแก้ OS code — OS เป็น tool ที่ project ลูกเรียกใช้

**Agent awareness Layer 3 (AGENTS.md template):** สำหรับ project repo ใหม่ ต้องมี AGENTS.md template ที่ระบุ project boundary (§6.2 of D1) — implement ใน D2

---

## 3. Agent Awareness — 4 ชั้น (A3)

Agent awareness ทำงาน 4 ชั้น (จาก bootstrap ถึง MCP guard) — ห้ามพึ่ง heuristic scan อย่างเดียว:

| Layer | ชั้น | รายละเอียด | สถานะ |
|:---:|:--|:--|:--:|
| **L1** | Bootstrap (preflight) | `preflight_project_boundary()` รันตอน session bootstrap → ตรวจ repo ปัจจุบัน + project boundary ก่อนทำงาน | D2 (pending) |
| **L2** | Rules | `rules/04-safety.md` (amendment) + `rules/01-receive.md` §5 (pillar) ระบุ "ห้ามสร้างไฟล์ที่มีชื่อ project อื่นใน repo นี้" + "ตรวจ `git rev-parse --show-toplevel` ก่อนแก้ไขไฟล์" | ✅ (implemented 2026-12-28) |
| **L3** | AGENTS.md template | สำหรับ project repo ใหม่ ต้องมี AGENTS.md template ที่ระบุ project boundary (§6.2 of D1) | D2 (pending) |
| **L4** | MCP guard | env var `SOLOCORP_PROJECT_ID` + file at data root (`.solocorp-project-id`) = source of truth (ไม่ใช่ heuristic scan); ถ้า env var ไม่ตรงกับ file → fail-closed (A3/A10); default "solocorp" when unset (phased: warn → fail-closed) | D2 (pending) |

**ห้ามพึ่ง heuristic scan อย่างเดียว** — ต้องมีอย่างน้อย 2 ชั้น (rules + อย่างน้อย 1 ชั้นอื่น) ทำงานร่วมกัน

---

## 4. CI Gates — path-scoped + allowlist + registry-driven + PII/secret scan (A2)

- **Path-scoped scan** (เฉพาะ artifact dirs): `docs/prds/`, `docs/*-go-public/`, `bus/evidence/`, `bus/dispatch/`, `central_bus/*/` — ไม่ scan ทั้ง repo
- **Allowlist for audit/migration docs**: D1 itself (`PROJECT-ISOLATION-D1.md`), `POOL-AUDIT-D1.md`, ADRs, migration manifests — ไม่ fail ถ้าชื่อ project ปรากฏใน docs เหล่านี้
- **Registry-driven**: `config/project-registry.json` หรือ `config/project-denylist.json` = source of truth ของ project slug ที่ต้อง block (GINVA, client slugs) — CI อ่าน registry แทน hardcode
- **PII/secret scan**: ใช้ `privacy_guard.py` + secret scanner ก่อน commit/move (โดยเฉพาะก่อน move ไป ginva-v2 public repo)
- **Local self-check script**: `scripts/check-project-isolation.py` — รัน local ก่อน push (path-scoped + registry-driven + allowlist)
- **Test**: `tests/test_project_isolation.py` — scan artifact dirs หา pattern จาก registry → fail ถ้าพบ (ยกเว้น allowlist)
- **Test**: ตรวจว่า `git ls-files` ไม่มี path ที่มีชื่อ project ที่ไม่ใช่ OS (ยกเว้น allowlist)
- ต้องผ่านก่อน merge ทุก PR (D-4: ทุก PR, ไม่ใช่ main only)

---

## 5. Migration Plan — ย้าย GINVA artifacts (A4)

**ห้ามแตะโค้ด GINVA** — ย้ายเฉพาะ artifacts ที่ถูกสร้างใน SoloCorp OS repo ไปที่ `ginva-v2` repo (หรือ Owner กำหนด)

### 5.1 Inventory (ตรวจจริง 2026-12-28)

| # | Path (ใน SoloCorp OS) | ประเภท | จำนวน | ปลายทาง |
|:-:|:--|:--|:--:|:--|
| 1 | `docs/prds/PRD-GINVA-DeFi-Frontend-Redesign-v1.0*.md` | PRD (untracked) | 4 ไฟล์ | `ginva-v2/docs/prds/` |
| 2 | `docs/ginva-go-public/` | go-public plan (untracked) | 5 ไฟล์ | `ginva-v2/docs/go-public/` |
| 3 | `bus/evidence/ginva-deploy-2026-12-25/` | deploy evidence (gitignored runtime) | 1 ไฟล์ | `ginva-v2/bus/evidence/` หรือ archive |
| 4 | `bus/evidence/ginva-qa-2026-12-25/` | QA evidence (gitignored runtime) | 10 ไฟล์ | `ginva-v2/bus/evidence/` หรือ archive |
| 5 | `bus/dispatch/2026-12-23/CMD-007-ginva-legacy-critical-fixes.json` | dispatch (tracked!) | 1 ไฟล์ | `ginva-v2/bus/dispatch/` หรือ archive + `git rm` |
| 6 | `central_bus/cto/CMD-007_20261223T060241046637Z.md` | CTO payload (runtime) | 1 ไฟล์ | `ginva-v2/` หรือ archive |
| 7 | `central_bus/web3/CMD-007_20261223T060241044369Z.md` | Web3 payload (runtime) | 1 ไฟล์ | `ginva-v2/` หรือ archive |

### 5.2 ขั้นตอน (ต้อง CEO อนุมัติก่อนทำ)

**Migration Audit Record (ต้องบันทึกทุกครั้ง):**
- Approver, executor, timestamp, SHA-256 before/after, evidence path, receiving-side PR, rollback procedure
- Copy-verify-delete แทน `mv` (copy → verify hash → delete source)
- Backup retention 7 วัน, chmod 600
- Migration manifest + tombstone (tracked dispatch record traceability)
- Secret scan ก่อน move to ginva-v2 (public repo)
- Verify ginva-v2 structure (สร้าง `central_bus/` ถ้าไม่มี)

ขั้นตอน:
1. **Backup** — copy ทั้งหมดไป `/tmp/opencode/ginva-migration-backup/` (chmod 600, retention 7 วัน; ไม่แตะ GINVA code)
2. **Verify target** — ตรวจว่า `ginva-v2` repo พร้อมรับ (มี `docs/`, `bus/`, `central_bus/` structure; สร้าง `central_bus/` ถ้าไม่มี)
3. **Secret scan** — รัน secret scanner + `privacy_guard.py` บน artifacts ก่อน move (โดยเฉพาะก่อน move ไป ginva-v2 public repo)
4. **Copy-verify-delete** — copy ไป ginva-v2 → verify SHA-256 before/after → delete source (แทน `mv`)
5. **Migration manifest + tombstone** — สร้าง manifest (approver, executor, timestamp, SHA-256 before/after, evidence path, receiving-side PR) + tombstone ใน SoloCorp OS (tracked dispatch record traceability)
6. **Remove tracked** — `git rm` ไฟล์ที่ tracked (CMD-007 dispatch) + `rm` untracked
7. **Verify clean** — `git status` ต้อง clean; `git ls-files | grep -i ginva` ต้องว่าง
8. **CI gate** — รัน `tests/test_project_isolation.py` (ใหม่) + `scripts/check-project-isolation.py` → ต้อง pass
9. **Commit** — commit แยก: `chore(isolation): move GINVA artifacts to ginva-v2 repo` (เฉพาะ SoloCorp OS side) + receiving-side PR ใน ginva-v2
10. **Rollback procedure** — ถ้า fail: restore จาก backup (`/tmp/opencode/ginva-migration-backup/`) ภายใน 7 วัน; manifest + tombstone ใช้ trace

### 5.3 ข้อควรระวัง

- **ห้ามแก้ไข GINVA code** — ย้ายเฉพาะ artifacts ที่สร้างใน SoloCorp OS
- **ห้ามลบ GINVA repo** — `ginva-v2` เป็น project ที่มีอยู่แล้ว ต้องเก็บไว้
- **Evidence ต้องเก็บ** — deploy/QA evidence ต้องเก็บไว้ (archive หรือย้าย) ไม่ลบ
- **Tracked file ต้อง `git rm`** — `bus/dispatch/.../CMD-007-ginva-*.json` ถูก track → ต้อง `git rm` + commit
- **D-5 split (A10):** urgent scrub now (secret scan + .gitignore), full migration after E1 (outsider test), dedicated PR, safeguards ready, independent checker

---

## 6. Data Lifecycle (Project End) (A5)

เมื่อ project สิ้นสุด (client work เสร็จ, product sunset):
- **Retention period:** กำหนดระยะเวลาเก็บ (default 90 วันหลัง project end) ก่อน deletion
- **Export format:** export artifacts เป็น archive (zip/tar) + manifest (SHA-256) ก่อน deletion
- **Deletion vs archive:** sensitive data (PII, client deliverable) → delete (secure wipe); OS-relevant evidence → archive (immutable)
- **Data subject rights (PDPA/GDPR):** รองรับสิทธิ์ลบ/เข้าถึงข้อมูลของ data subject (client/end-user) ภายใน 30 วัน
- **Tombstone:** หลัง delete → สร้าง tombstone record (traceability) ใน OS repo (tracked dispatch record)

---

## 7. Compliance Mapping (A6)

- **PDPA/GDPR:** data residency, consent, right to erasure, data subject rights (§6)
- **Data residency:** data root ต่อ project (location-bound) → ไม่ cross-contaminate ข้าม location
- **SOC 2 / ISO 27001 controls:** access control (MCP location guard), audit trail (pipeline auditor), encryption at rest (backup chmod 600), change management (CI gate)
- **Evidence:** `bus/evidence/` + `bus/certs/` (runtime, gitignored) สำหรับ audit

---

## 8. Scale — รองรับ project อนาคต (ไม่จำกัด)

### 8.1 โครงสร้างที่ scale ได้

```
/data/projects/
├── Lab-solocorp-os2.4/          # SoloCorp OS (platform/tool) — repo นี้
├── ginva-v2/                    # GINVA DeFi — repo แยก
├── <client-a>/                  # client work — repo แยก
├── <future-product>/            # future product — repo แยก
└── ...
```

- ไม่จำกัดจำนวน project — แต่ละ project = 1 repo = 1 directory
- SoloCorp OS ไม่เก็บ code/evidence/PRD ของ project อื่น
- ใช้ `references` หรือ standalone MCP เพื่อให้ project ลูกใช้ OS เป็น tool

### 8.2 Decision Matrix (วิธีใช้ OS เป็น tool)

| Use case | วิธี | เหตุผล |
|:--|:--|:--|
| อ่าน docs/rules ของ OS จาก project อื่น | references | read-only, ไม่ copy, refresh auto |
| แก้ไข OS code จาก project อื่น | worktree | isolation, ไม่แตะ main |
| ใช้ department MCP (content, sales, ...) ใน project อื่น | standalone MCP + `SOLOCORP_DATA_DIR` | data root แยกต่อ project |
| Pin OS version ใน project ลูก | submodule | version lock (rare) |

---

## 9. Acceptance Criteria (ตรวจวัดได้)

| # | เกณฑ์ | วิธีตรวจ | ผ่านเมื่อ |
|:-:|:--|:--|:--|
| AC-1 | ไม่มี GINVA artifact ใน SoloCorp OS repo | `git ls-files \| grep -i ginva` | ว่าง (0 ไฟล์) |
| AC-2 | ไม่มี untracked GINVA file | `git status --short \| grep -i ginva` | ว่าง (0 ไฟล์) |
| AC-3 | CI gate ตรวจ cross-contamination | `python -m pytest tests/test_project_isolation.py` | PASS (exit 0) |
| AC-4 | MCP location guard ทำงาน | spawn MCP ใน project A → ตรวจ `data_root()` = A | ตรงกัน |
| AC-5 | Agent รู้ project boundary | อ่าน `AGENTS.md` → มี "Project boundary" section | มี |
| AC-6 | `.gitignore` ป้องกัน GINVA path | สร้าง `docs/prds/PRD-GINVA-test.md` → `git status` ไม่แสดง (ignored) | ignored |
| AC-7 | references ทำงาน | project อื่น reference OS → agent อ่าน docs ได้ | ได้ |
| AC-8 | Migration backup ครบ | `/tmp/opencode/ginva-migration-backup/` มีครบทุกไฟล์ | ครบทุกไฟล์ |

---

## 10. Checklist (ผู้ทำงาน)

### Preflight (ทุก session)
- [ ] `pwd` + `git rev-parse --show-toplevel` + `git remote -v` ตรงกับ repo ที่ตั้งใจ
- [ ] `.solocorp-project-id` (ถ้ามี) ตรงกับ `SOLOCORP_PROJECT_ID` (ถ้า set) — mismatch → fail-closed
- [ ] `git status --short` ไม่มี unexpected dirty files

### ก่อนสร้าง/แก้ไขไฟล์
- [ ] ตรวจ `git rev-parse --show-toplevel` ว่าอยู่ repo ที่ถูกต้อง
- [ ] ไฟล์ที่จะสร้างไม่มีชื่อ project อื่น (ginva, client slug) — ยกเว้น OS-owned artifacts (PRD-SOLOCORP-*, PRD-AXIS-*)
- [ ] ถ้า task อ้าง project อื่น → หยุด + เปิด session ใน repo ของ project นั้น

### ก่อน commit
- [ ] `git status --short` ไม่มี path ที่มีชื่อ project อื่น
- [ ] `git ls-files | grep -i <project>` ว่าง (0 ไฟล์)
- [ ] รัน `scripts/check-project-isolation.py` (ถ้ามี) → PASS
- [ ] ไม่มี secret/PII ใน artifacts ที่จะ commit

### Cross-project handoff
- [ ] ใช้ `references` (read-only) หรือ worktree (แก้ไข) หรือ standalone MCP + `SOLOCORP_DATA_DIR`
- [ ] ห้าม copy ไฟล์ข้าม repo
- [ ] ห้าม spawn MCP ของ project A ให้ session ของ project B
- [ ] ใช้ GitHub issue/PR สำหรับ control handoff ข้าม project

### New project creation
- [ ] สร้าง repo ใหม่ + child project template (opencode.jsonc, AGENTS.md, PROJECT.md, `.solocorp-project-id`)
- [ ] เพิ่ม OS เป็น references ใน opencode.jsonc ของ project ใหม่
- [ ] ตั้ง `SOLOCORP_DATA_DIR` + `SOLOCORP_PROJECT_ID` แยก
- [ ] เพิ่ม project name ลงใน `config/project-registry.json`
- [ ] ไม่ต้องแก้ OS code

---

## 11. References

- `docs/plans/PROJECT-ISOLATION-D1.md` — D1 design doc (10 amendments + decision gate D-1..D-5)
- `docs/plans/POOL-AUDIT-D1.md` — location-bound MCP audit (10/10 RISKY)
- `docs/plans/SOLOCORP-FILE-BRIDGE-D1.md` — file bridge design
- `decisions/ADR-048-project-isolation.md` — ADR (Proposed)
- `decisions/ADR-002-two-tier-control-vs-data.md` — Two-Tier separation
- `decisions/ADR-030-content-mcp-open-core-boundary.md` — open-core boundary
- `decisions/ADR-041-one-mcp-one-department.md` — 1 MCP = 1 แผนก
- `decisions/ADR-043-open-core-moat-2026-12-07.md` — Open-Core + Portable by design
- `sop/SOP-03-handoff.md` — handoff payload + confirmation record
- `sop/SOP-07-cross-instance-dispatch.md` — cross-instance dispatch
- `rules/01-receive.md` §3, §5 — routing + pillars (project boundary)
- `rules/04-safety.md` — safety rules (project boundary amendment)
- `rules/06-certification.md` — certification ladder (D1–D4)
- `.gitignore` — project isolation patterns (implemented 2026-12-28)

---

*SoloCorp OS — System First, Everything Follows*