# ADR-048: Project Isolation & Workspace Separation — 1 repo = 1 project

**วันที่:** 2026-12-28
**สถานะ:** **Accepted** (2027-01-01) — D1 review เสร็จ และ D2 build/move ดำเนินการแล้ว: ไฟล์ GINVA ย้ายออกจาก SoloCorp OS repo ครบ (ginva-v2 commits `b86a943`, `ec4e680`, `e9fca75`) · `scripts/check-project-isolation.py` + CI step + `tests/test_project_isolation.py` (11 passed) · ยืนยันด้วยการรันจริงใน repo (PASS) · CI จะยืนยันซ้ำใน PR ถัดไป (workflow trigger เฉพาะ main/PR)
**Maker:** CEO เทอโบ (synthesis จาก PROJECT-ISOLATION-D1 review) · **Checker:** Owner (L5) — ผู้อนุมัติ architecture
**เกี่ยวกับ:** ADR-002 (Two-Tier Control vs Data) · ADR-030 (open-core boundary ของ Content) · ADR-041 (1 MCP = 1 แผนก) · ADR-043 (Open-Core + Portable by design) · `docs/plans/PROJECT-ISOLATION-D1.md` · `docs/plans/POOL-AUDIT-D1.md` · `docs/plans/SOLOCORP-FILE-BRIDGE-D1.md`

---

## บริบท

SoloCorp OS (Axis) ไม่ใช่ "ที่เก็บงาน" — มันคือ **platform/tool** ที่ใช้พัฒนา project อื่น (GINVA DeFi, client work, future products). แต่ปัจจุบัน GINVA artifacts (PRD, go-public plan, deploy/QA evidence, dispatch) ถูกสร้าง/วางใน repo นี้ ทำให้ boundary ปน:

- `git status` แสดง 6+ untracked GINVA paths ภายใน SoloCorp OS repo
- `bus/dispatch/2026-12-23/CMD-007-ginva-legacy-critical-fixes.json` ถูก track ใน repo (cross-project contamination)
- MCP ทุกตัว location-bound by design (POOL-AUDIT: 10/10 RISKY) — ถ้าเปิด pool หรือย้าย session ข้าม location จะปนข้อมูลข้าม project
- Agent ไม่มี awareness ว่า "ฉันอยู่ repo ไหน" → ความเสี่ยง commit ผิด repo, แก้ไฟล์ผิด project, CI/test path ปน

Owner ตระหนัก (2026-12-28) ว่าปัญหานี้จะ scale ไม่ได้หากไม่ล็อก boundary ตอนนี้ — ยิ่ง project อนาคตมากขึ้น ยิ่งปนมากขึ้น

**ข้อเท็จจริงที่ใช้ตัดสิน (2026-12-28):**

| # | ข้อเท็จจริง | ที่มา |
|:-:|:--|:--|
| 1 | GINVA artifacts อยู่ใน SoloCorp OS repo (untracked) | `git status --short \| grep -i ginva` → 6 paths |
| 2 | CMD-007 dispatch tracked | `git ls-files \| grep -i ginva` → `bus/dispatch/2026-12-23/CMD-007-ginva-legacy-critical-fixes.json` |
| 3 | MCP location-bound 10/10 | `POOL-AUDIT-D1.md` §3 · `axis_mcp/paths.py:84-117,197-214` |
| 4 | ginva-v2 repo มีอยู่แล้ว | `/data/projects/ginva-v2` (AGENTS.md, docs/, frontend/, programs/) |
| 5 | references mechanism (read-only, no copy) | `skills/@axis/platform/opencode-references/SKILL.md` |
| 6 | worktree mechanism | `skills/@axis/platform/opencode-worktrees/SKILL.md` |
| 7 | standalone MCP (PRD §6.1) | `docs/ARCHITECTURE.md` §Content Creator Pack |
| 8 | Repo หลักเป็น MIT | `pyproject.toml` `license = { text = "MIT" }` |
| 9 | 1 MCP = 1 แผนก | ADR-041 |
| 10 | Two-Tier separation | ADR-002 |

---

## การตัดสินใจ

### D1 — หลักการหลัก: 1 repo = 1 project

> **SoloCorp OS = platform/tool เท่านั้น** — Repo นี้เก็บ OS, agents, MCP, Central Bus, rules, skills. **ไม่เก็บ** product code, product PRD, product evidence, client deliverable

- ทุก product/client/future project อยู่ repo ของตัวเอง ภายใต้ `/data/projects/<project>/`
- ห้ามมี 2 project ใน repo เดียวกัน
- Project อื่น = repo แยก — ไม่ copy ข้าม repo (ใช้ `references` หรือ worktree แทน)
- MCP location-bound by design — ห้าม pool ข้าม location; ห้าม spawn MCP ของ project A ให้ session ของ project B

### D2 — Boundary ของ SoloCorp OS repo

**Scope ที่อนุญาต (tracked):**
- `axis_mcp/`, `central_bus/`, `workers/`, `profiles/`, `rules/`, `sop/`, `docs/` (OS docs only), `tests/`, `config/`, `bus/` (runtime, gitignored)
- OS-owned artifacts: `docs/prds/PRD-SOLOCORP-*`, `docs/prds/PRD-AXIS-*`, GTM artifacts ของ OS เอง (§2.3 exception)

**Scope ที่ห้าม (ต้องย้าย):**
- `docs/prds/PRD-<external-slug>-*`, `docs/<external-slug>-go-public/`, `bus/evidence/<external-slug>-*/`, `bus/dispatch/*<external-slug>*`, `central_bus/*/CMD-*<external-slug>*`

หลัก: ถ้า artifact เป็นของ OS เอง → อยู่ได้; ถ้าเป็นของ project อื่น (GINVA, client) → ต้องย้าย. CI gate ใช้ allowlist (PRD-SOLOCORP-*, PRD-AXIS-*) + denylist (external slugs) ตาม §4.5 ของ D1.

### D3 — Guardrails 5 ชั้น (A3 agent awareness 4 sub-layers รวมอยู่ในชั้น 4)

| ชั้น | Guardrail | รายละเอียด |
|:---:|:--|:--|
| **1** | `.gitignore` (commit guard) | generic wildcard + negation allowlist (D-2 hybrid): `docs/prds/PRD-*` (deny) + `!docs/prds/PRD-SOLOCORP-*` + `!docs/prds/PRD-AXIS-*` (allow); `docs/*-go-public/`; `bus/evidence/<slug>-*/`; `central_bus/*/CMD-*<slug>*`. Implemented 2026-12-28 |
| **2** | Rules (`rules/04-safety.md` amendment) | "ห้ามสร้างไฟล์ที่มีชื่อ project อื่นใน repo นี้"; "ตรวจ `git rev-parse --show-toplevel` ก่อนแก้ไขไฟล์"; "ตรวจ `git status` ก่อน commit หา path ที่มีชื่อ project อื่น" |
| **3** | SOP (ใหม่: `sop/SOP-08-project-isolation.md`) | preflight repo check, หยุดถ้า task อ้าง project อื่น, ตรวจไฟล์ก่อน commit, cross-project handoff ผ่าน references/PR, new project checklist |
| **4** | Agent awareness (4 sub-layers, A3) | L1 bootstrap preflight · L2 rules · L3 AGENTS.md template (child project) · L4 MCP guard (`SOLOCORP_PROJECT_ID` env + `.solocorp-project-id` file, fail-closed เมื่อ mismatch) |
| **5** | CI gate + MCP location guard | path-scoped scan + allowlist + registry-driven (`config/project-registry.json`) + PII/secret scan + local self-check `scripts/check-project-isolation.py` + test `tests/test_project_isolation.py`; MCP startup refuse ถ้า `data_root()` != expected |

### D4 — IP & Confidentiality (A1)

- **GINVA = Owner's IP** (BSL 1.1 + on-chain authority) — SoloCorp OS เป็นเครื่องมือที่ใช้พัฒนา ไม่ได้ถือ IP ของ GINVA
- **SoloCorp OS = Owner's platform** — OS เอง open source ภายใต้ MIT
- **Project = proprietary/owned** — ทุก project (GINVA, future products, client work) เป็น proprietary/owned ของ Owner หรือ client; ไม่ open source โดย default
- **External client work prerequisite:** NDA + IP assignment ต้องมีก่อนเริ่มงาน; client deliverable อยู่ repo แยกต่อ client; SoloCorp OS ไม่เก็บ client PII/deliverable
- **Third-party contribution:** hanuman CLA — ผู้มีส่วนร่วมภายนอกต้องลงนาม CLA ก่อน PR เข้า OS repo; ไม่มี CLA → ไม่ merge
- Open-core boundary (ADR-030/043): MCP adapter open, content engine closed

### D5 — OS-owned product artifacts exception (A7)

SoloCorp OS repo **อนุญาต**ให้เก็บ artifacts ของ OS เอง:
- **SoloCorp PRDs** (`docs/prds/PRD-SOLOCORP-*`) — OS-owned → tracked
- **AXIS PRDs** (`docs/prds/PRD-AXIS-*`) — OS-owned → tracked
- **GTM artifacts** (marketing briefs, launch plans ของ OS เอง) → tracked
- **External project artifacts** → **ต้องย้าย**ออก (ไม่ tracked)

### D6 — Scale: รองรับ project อนาคตไม่จำกัด

- โครงสร้าง `/data/projects/<project>/` — แต่ละ project = 1 repo = 1 directory
- Child project template (A8): `opencode.jsonc` (references path relative, cwd ".", pool off, protocol pinned) + `AGENTS.md` (project boundary section) + `PROJECT.md` + `.solocorp-project-id`
- ใช้ `references` (read-only) / worktree (แก้ไข) / standalone MCP + `SOLOCORP_DATA_DIR` (data root แยก) / submodule (rare) ตาม decision matrix
- เพิ่ม project ใหม่โดยไม่ต้องแก้ OS code — OS เป็น tool ที่ project ลูกเรียกใช้

### D7 — Data Lifecycle (Project End) (A5)

เมื่อ project สิ้นสุด:
- Retention period default 90 วันหลัง project end ก่อน deletion
- Export format: archive (zip/tar) + manifest (SHA-256) ก่อน deletion
- Sensitive data (PII, client deliverable) → delete (secure wipe); OS-relevant evidence → archive (immutable)
- Data subject rights (PDPA/GDPR): รองรับสิทธิ์ลบ/เข้าถึงข้อมูลภายใน 30 วัน
- Tombstone: หลัง delete → สร้าง tombstone record (traceability) ใน OS repo (tracked dispatch record)

### D8 — Compliance Mapping (A6)

- PDPA/GDPR: data residency, consent, right to erasure, data subject rights (D7)
- Data residency: data root ต่อ project (location-bound) → ไม่ cross-contaminate ข้าม location
- SOC 2 / ISO 27001 controls: access control (MCP location guard), audit trail (pipeline auditor), encryption at rest (backup chmod 600), change management (CI gate)
- Evidence: `bus/evidence/` + `bus/certs/` (runtime, gitignored) สำหรับ audit

### D9 — Migration Plan (GINVA artifacts) — copy-verify-delete (A4)

**ห้ามแตะโค้ด GINVA** — ย้ายเฉพาะ artifacts ที่ถูกสร้างใน SoloCorp OS repo ไปที่ `ginva-v2` repo (หรือ Owner กำหนด). รายละเอียด inventory + ขั้นตอนอยู่ใน `PROJECT-ISOLATION-D1.md` §5.1–§5.3.

Migration Audit Record (ต้องบันทึกทุกครั้ง): Approver, executor, timestamp, SHA-256 before/after, evidence path, receiving-side PR, rollback procedure. Copy-verify-delete แทน `mv`. Backup retention 7 วัน, chmod 600. Secret scan ก่อน move to ginva-v2 (public repo).

### D10 — Amendments 10 ข้อจาก D1 review (Legal + COO + Architect)

| # | Amendment | รายละเอียด | สถานะ |
|:-:|:--|:--|:--:|
| A1 | IP & Confidentiality | IP ownership statement, license boundary (OS=MIT, project=proprietary), client prerequisite NDA+IP assignment, hanuman CLA, open-core boundary | ✅ D1 §2.5 |
| A2 | CI gate | path-scoped scan + allowlist + registry-driven + PII/secret scan + local self-check script | ✅ D1 §4.5 |
| A3 | Agent awareness 4 ชั้น | bootstrap preflight · rules · AGENTS.md template · MCP guard (fail-closed) | ✅ D1 §4.4, §6.2 |
| A4 | Migration Audit Record | approver/executor/timestamp/SHA before-after/evidence path/receiving PR/rollback; copy-verify-delete; backup retention 7 วัน; chmod 600 | ✅ D1 §5.2 |
| A5 | Data Lifecycle (Project End) | retention 90 วัน, export archive+manifest, delete vs archive, data subject rights 30 วัน, tombstone | ✅ D1 §6.5 |
| A6 | Compliance Mapping | PDPA/GDPR, data residency, SOC 2/ISO 27001 controls, evidence path | ✅ D1 §6.6 |
| A7 | OS-owned exception | SoloCorp PRDs / AXIS PRDs / GTM artifacts ของ OS เอง tracked; external artifacts ต้องย้าย | ✅ D1 §2.3 |
| A8 | Child project template | opencode.jsonc + AGENTS.md + PROJECT.md + `.solocorp-project-id` | ✅ D1 §6.2 |
| A9 | Owned vs client (§1.1) | owned products (GINVA, future) = Owner IP แต่อยู่ repo แยก; external client work = NDA+IP assignment ก่อนเริ่ม | ✅ D1 §1.1 |
| A10 | Governance fix | independent checker สำหรับ D-3, D-5; phased approach (warn → fail-closed); split (urgent scrub now, full migration after E1) | ✅ D1 §8 |

### D11 — D-1..D-5 decisions ตาม CEO synthesis (จาก D1 §8)

| # | คำถาม | ตัวเลือก | คำตัดสิน (CEO Synthesis) |
|:-:|:--|:--|:--|
| D-1 | GINVA evidence (deploy/QA) ย้ายไป `ginva-v2` หรือ archive ใน `/tmp`? | A: ย้าย / B: archive | **A (ย้าย) + secret scan + legal hold check + archive in place ถ้ามี reference** |
| D-2 | `.gitignore` เพิ่ม pattern สำหรับ project ทั้งหมด หรือเฉพาะ GINVA? | A: ทั้งหมด (wildcard) / B: เฉพาะ GINVA | **Hybrid (generic wildcard + negation allowlist + project registry)** — ตาม Architect review |
| D-3 | `SOLOCORP_PROJECT_ID` env var บังคับหรือ optional? | A: บังคับ (fail-closed) / B: optional (warn only) | **Hybrid (file at data root = source of truth, env = override, fail-closed only when mismatch; default "solocorp" when unset)** — phased: warn → fail-closed (A10) |
| D-4 | CI gate ตรวจทุก PR หรือเฉพาะ main branch? | A: ทุก PR / B: main only | **A (ทุก PR) + path-scoped + registry-driven + allowlist + local self-check script** |
| D-5 | Migration ทำตอนนี้ หรือหลัง E1 (outsider test)? | A: ตอนนี้ (ก่อน E1) / B: หลัง E1 | **Split (urgent scrub now, full migration after E1, dedicated PR, safeguards ready)** — independent checker (A10) |

---

## ผลลัพธ์ที่วัดได้ (Acceptance Criteria)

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

## ผลที่ตามมา

### Positive (ผลบวก)
- **Isolation:** 1 repo = 1 project → ไม่มี cross-contamination ของ code/evidence/PRD ข้าม project
- **Security:** MCP location-bound by design + fail-closed guard → ป้องกัน data leak ข้าม project; PII/secret scan ก่อน commit/move
- **Scale:** เพิ่ม project อนาคตได้โดยไม่ต้องแก้ OS code; child project template standardize onboarding
- **Auditability:** Migration Audit Record + tombstone + CI gate → traceable ทุกการย้าย; SOC 2/ISO 27001 controls
- **Agent awareness:** 4 ชั้น (bootstrap → rules → AGENTS.md → MCP guard) → ลด agent confusion และ commit ผิด repo
- **Compliance:** PDPA/GDPR data subject rights, data residency, retention policy สำหรับ project end

### Negative (ผลลบ / ต้นทุน)
- **Migration effort:** ต้องย้าย GINVA artifacts (7 รายการ) ด้วย copy-verify-delete + secret scan + backup retention 7 วัน (D-5 split: urgent scrub now, full migration after E1)
- **Cross-repo coordination:** งานที่ข้าม project ต้องใช้ references/PR/dispatch แทนการ copy ไฟล์ → overhead เพิ่มขึ้น
- **CI gate overhead:** path-scoped scan + registry-driven + allowlist ต้อง maintain เมื่อเพิ่ม project ใหม่
- **Agent awareness maintenance:** 4 ชั้นต้อง sync (bootstrap/rules/template/MCP guard) — ถ้าชั้นใดชั้นหนึ่ง drift → awareness ลด
- **Phased fail-closed:** D-3 hybrid (warn → fail-closed) หมายความว่าช่วงแรก guard ยังไม่ block ทั้งหมด → ต้อง monitor

---

## ทางเลือกที่ถูกพิจารณา

| ทาง | ผล |
|:--|:--|
| ไม่แยก (เก็บทุกอย่างใน OS repo) | cross-contamination เพิ่มขึ้นตาม project; agent confusion; commit ผิด repo; ไม่ scale |
| แยกเฉพาะ GINVA (ไม่ generic) | แก้ปัญหาเฉพาะ GINVA; project อนาคตยังปน; CI gate hardcode GINVA slug; ไม่ scale |
| ย้ายทุกอย่างทันที (full migration now) | ความเสี่ยงสูง (secret scan, legal hold); ขัด D-5 split; อาจ block E1 |
| **1 repo = 1 project + hybrid guardrails (เลือก)** | isolation + scale + phased migration; ต้นทุน migration แต่ทำได้ทีละขั้น |

---

## สิ่งที่ ADR นี้ไม่ครอบคลุม

- การ implement D2 (mini-agent + test) — ต้องรอ CEO approve ADR นี้ก่อน
- การสร้าง `config/project-registry.json` / `config/project-denylist.json` — จะทำใน D2
- การสร้าง `scripts/check-project-isolation.py` / `tests/test_project_isolation.py` — จะทำใน D2
- การสร้าง MCP guard (`SOLOCORP_PROJECT_ID` + `.solocorp-project-id`) — จะทำใน D2
- การสร้าง bootstrap preflight `preflight_project_boundary()` — จะทำใน D2
- การสร้าง child project template (opencode.jsonc/AGENTS.md/PROJECT.md/.solocorp-project-id) — จะทำใน D2
- การย้าย GINVA artifacts (§5.2) — ต้อง CEO อนุมัติ migration plan ก่อน (D-5 split)
- การรับรองแผนกอื่น / การเปลี่ยน open-core boundary (ADR-030/043 ยังมีผล)

---

## References

- `docs/plans/PROJECT-ISOLATION-D1.md` — D1 design doc (10 amendments + decision gate D-1..D-5)
- `docs/plans/POOL-AUDIT-D1.md` — location-bound MCP audit (10/10 RISKY)
- `docs/plans/SOLOCORP-FILE-BRIDGE-D1.md` — file bridge design
- `decisions/ADR-002-two-tier-control-vs-data.md` — Two-Tier separation
- `decisions/ADR-030-content-mcp-open-core-boundary.md` — open-core boundary
- `decisions/ADR-041-one-mcp-one-department.md` — 1 MCP = 1 แผนก
- `decisions/ADR-043-open-core-moat-2026-12-07.md` — Open-Core + Portable by design
- `sop/SOP-08-project-isolation.md` — SOP สำหรับ boundary procedure
- `rules/01-receive.md` §3, §5 — routing + pillars (project boundary)
- `rules/04-safety.md` — safety rules (project boundary amendment)
- `.gitignore` — project isolation patterns (implemented 2026-12-28)

---

*SoloCorp OS — System First, Everything Follows*