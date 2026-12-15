# SDLC Loop Foundation v0.1 — รากฐานความไว้วางใจของลูป SDLC

> **Status:** DRAFT v0.1 (ข้อเสนอ) — ยังไม่ใช่กฎบังคับ ต้องผ่านการอนุมัติก่อนใช้จริง
> **Author:** Product Manager (@product-manager) · **Date:** 2026-12-08
> **Input:** Owner brief ผ่าน CEO (2026-12-08) — เปลี่ยน SDLC จากเส้นตรงเป็นลูป และเริ่มจาก "รากฐานความไว้วางใจ" ก่อนสร้างระบบอัตโนมัติ
> **Scope:** เอกสารนี้ + เทมเพลตใน `docs/templates/loop/` เท่านั้น · ไม่มีการแก้โค้ด · ไม่มีการรันระบบ · ไม่แตะ production
> **Approver ที่รออยู่:** Owner (Dr.solodev) + CEO (เทอโบ)
> **สัญลักษณ์สถานะ:** ✅ ยืนยันแล้วจาก repo (มีหลักฐาน path) · 🟡 ข้อเสนอ v0.1 (ยังไม่บังคับ) · ❓ ยังต้องตัดสิน (Owner/CEO)

---

## 0. บทสรุปผู้บริหาร

Owner ต้องการเปลี่ยน SDLC จากเส้นตรง (PM → design → code → test → deploy → ops) ที่เป็นคอขวด ให้เป็นวงลูปที่ไอเดียหนึ่งใบวิ่งครบรอบแล้วกลับมาเป็นไอเดียใบใหม่จากสิ่งที่เจอใน production ข้อสรุปของ Owner: **ลูปจะวิ่งเองได้ก็ต่อเมื่อเทสต์ hook และ rollback เชื่อถือได้ก่อน** จึงต้องสร้างทีละขั้น ไม่รอทำครบทุกอย่างแล้วเปิดทีเดียว

เอกสารนี้คือ Phase 1 ของแผนนั้น: นิยาม "รากฐานความไว้ใจ" ให้เป็นข้อตกลงที่ตรวจสอบได้ ก่อนจะเขียน automation ใด ๆ

**ฐานเดิมที่มีอยู่จริงใน repo (ไม่ต้องสร้างใหม่):**

| ข้อ | หลักฐาน | สถานะ |
|:---|:--------|:-----:|
| บันไดรับรอง D1–D4 และสถานะ default = "ยังไม่ผ่าน" | `rules/06-certification.md` §2–3 | ✅ |
| Maker ≠ Checker ทุกด่าน | `rules/06-certification.md` §3 กฎข้อ 1 | ✅ |
| หลักฐานต้องเก็บที่ `bus/evidence/` | `rules/06-certification.md` §6 · `sop/SOP-06-certification.md` · `AGENTS.md` | ✅ |
| "ถ้าไม่มี exit code อย่าเขียน ✅" | `rules/06-certification.md` §7 | ✅ |
| ห้าม commit secret | `rules/04-safety.md` §1 · `docs/API-KEY-PROTECTION.md` | ✅ |
| บทเรียน CEO เป็น append-only | `brain/learnt.md` · `brain/session-log.md` | ✅ |
| Precedent: human approval ก่อน publish (Content MCP) | `docs/ARCHITECTURE.md` (Content Creator Pack) | ✅ |
| SOP deploy / incident | `sop/SOP-04-deploy.md` · `sop/SOP-05-incident.md` | ✅ |
| ไม่มี head ของ DevOps/SRE ใน roster ปัจจุบัน | `profiles/INDEX.md` | ✅ (ไม่พบ) → ต้อง map บทบาท ❓ |

**สิ่งที่เอกสารนี้เพิ่ม (ข้อเสนอ v0.1):** state machine ของลูป 9 ประตู (G0–G8), นิยาม "พร้อม" ของ intent/spec/plan, ชั้น Security พาดขวาง, กติกาความจำทีม (`Axis.md`), ความเชื่อถือของเทสต์และ rollback, การเฝ้า production, เพดานรอบ/ค่าใช้จ่าย และ audit trail

---

## 1. หลักการ (Principles)

ทุกข้อด้านล่างคือหลักที่ใช้ตัดสินเวลาเกิดข้อขัดแย้ง ถ้ากฎย่อยข้อใดขัดกับหลักข้อนี้ ให้ยกธงและถามเจ้าของอำนาจ

| # | หลักการ | ความหมายในทางปฏิบัติ | สถานะ |
|:-:|:--------|:---------------------|:-----:|
| P1 | **ตรวจสอบย้อนกลับได้ (audit trail)** | ทุกการเปลี่ยนสถานะของ intent มีบันทึก: ใคร เมื่อไร จากหลักฐานอะไร ใครอนุมัติ — ย้อนดูได้แม้ agent ที่ทำจะจากไปแล้ว | 🟡 (รากฐาน: Central Bus audit ✅) |
| P2 | **Maker ≠ Checker ทุกประตู** | คนเขียนไม่ใช่คนตรวจ; agent ห้ามอนุมัติงานตัวเอง — ถ้าไม่มี checker อีกคน ประตูนั้นไม่ผ่าน | ✅ `rules/06-certification.md` |
| P3 | **คนอนุมัติที่ประตู production** | deploy ขึ้น production ต้องมี human approval ที่บันทึกได้ ไม่ใช่ agent อนุมัติแทนกัน | 🟡 (precedent Content approval ✅) |
| P4 | **Fail-closed** | ข้อมูลไม่พอ/ตรวจไม่ได้/หลักฐานหาย = **หยุด** ไม่ใช่ผ่านเงียบ ๆ ("ตรวจไม่ได้ = ไม่ผ่าน") | ✅ หลักเดียวกับ `rules/06-certification.md` §7 (ข้อยกเว้น: dashboard ที่ต้อง fail-open ตาม PRD §9) |
| P5 | **เรียบง่ายภายนอก ซับซ้อนภายใน** | ผู้ใช้/Owner เห็นแค่ intent → ผลลัพธ์; ความซับซ้อนทั้งหมดอยู่ในประตู หลักฐาน และเอกสาร ไม่ใช่ในหัวคน | 🟡 |
| P6 | **หลักฐานก่อนคำพูด** | "เสร็จ" ต้องมี artifact + exit code + hash; "blocked" พร้อมหลักฐานคือผลงานที่ถูกต้อง | ✅ `rules/06-certification.md` |
| P7 | **แก้ที่เอกสารก่อนรื้อโค้ด** | แก้แผน/สเปกตอนเป็นเอกสารถูกกว่าตอนเป็นโค้ด — แผนเปลี่ยนก่อน build เสมอ | 🟡 |
| P8 | **hook กันความผิด แต่ hook ไม่ใช่หลักฐาน** | hook ลดการทำผิดได้มาก แต่การผ่านประตูต้องอิงหลักฐานที่ reviewer ตรวจ ไม่ใช่ "hook ไม่ฟ้อง" | 🟡 |

---

## 2. State machine ของลูป

### 2.1 แผนภาพ

```
 idea
  │ G0 (intake)
  ▼
 intent ──G1──▶ spec ──G2──▶ plan ──G3──▶ build ──G4──▶ test ──G5──▶ review ──G6──▶ deploy ──G7──▶ monitor
                                                                                            │
                                                                          G8 (incident/ผลพบ) │
                                                                                            ▼
                                                                                     intent ใบใหม่
```

### 2.2 ประตู (Gates) — entry / exit / เจ้าของ / ผู้ตรวจ

ทุกประตูมีกฎร่วม: (a) ห้ามข้ามสถานะ (b) ถอยหลังได้แต่ต้องบันทึกเหตุผล + bump version (c) การยกเว้น (waiver) ต้องมีผู้อนุมัติ เหตุผล และวันหมดอายุ (d) verdict ต้องถูกเขียนใน audit trail พร้อมหลักฐาน

> **Clarification 2026-12-15 (OQ-P4-1 · CEO co-sign: `PHASE4-CEO-DECISION-2026-12-15.md` + `g3-ceo-decision-2026-12-15.md`):** **SDLC audit trail = `transitions.jsonl` (state transitions) + `automation/gate-attempts.jsonl` (gate evaluation verdicts)** — append-only JSONL สองไฟล์ใน intent dir เดียวกัน · retention 90 วันชุดเดียวกัน (Q12) · ไม่ผลัก git (Q4) · `transitions` verdict enum = `{pass, superseded}` · `gate-attempts` verdict enum = `{fail, blocked, error}` · cross-link `prior_attempts[]` · waiver shape `{type, scope, ref, approver, reason, expires_at}` · legacy `INT-20261215-01` read-only (OQ-P4-6) · schema v1 + bootstrap rule: `docs/runbooks/SDLC-PHASE4-FOUNDATIONS.md`

| ประตู | เส้นทาง | Entry (เข้าเงื่อนไข) | Exit (ผ่านเมื่อ) | Maker (เจ้าของงาน) | Checker (ผู้ตรวจ) |
|:-----:|:--------|:---------------------|:-----------------|:-------------------|:------------------|
| **G0** Intake | idea → intent | Owner/CEO มี brief ตั้งต้น | `intent.md` ครบตามนิยาม §3 + Product อ่านกลับแล้วไม่มีความหมายคลาดเคลื่อน | CEO (+Owner) | Product |
| **G1** Intent | intent → spec | G0 ผ่าน | intent ได้รับการยอมรับเป็นงานของรอบ; success signal วัดได้ ≥1 ข้อ | CEO | Product |
| **G2** Spec | spec → plan | G1 ผ่าน | `spec.md` ครบ + ธงทุกข้อมีสถานะ (resolved/accepted/deferred) + security section ผ่านการอ่านของ CyberSec | Product | CTO + CyberSec (+CEO เมื่อมีข้อขัดกัน) |
| **G3** Plan | plan → build | G2 ผ่าน + spec version ล่าสุด | `plan.md` ครบ + ทุก acceptance criterion มีที่อยู่ในแผนเทสต์ + rollback note | Engineering | Product (traceability) + CTO (feasibility) |
| **G4** Build | build → test | G3 ผ่าน | โค้ดครบตาม plan (หรือ deviation ถูกบันทึกและอนุมัติ) + self-test ผ่าน + PR เปิดพร้อมหลักฐาน | Engineering | QA (รับเข้าสู่ test) |
| **G5** Test | test → review | G4 ผ่าน + เทสต์ใหม่เคย fail ก่อน fix (red → green) | CI เขียวครบ §6 + locked tests ไม่ถูกแก้โดยไม่มีอนุมัติ + evidence bundle ครบ | Engineering (เขียนเทสต์) | QA |
| **G6** Review | review → deploy | G5 ผ่าน | รีวิวโดยคนอื่น ≥1 + security review (CyberSec) + ไม่มี self-approval | QA (หลักฐาน) | Reviewer engineer + CyberSec |
| **G7** Deploy | deploy → monitor | G6 ผ่าน + rollback artifact/runbook พร้อม (§7) | production gate มี human ผู้อนุมัติ + artifact hash ตรง + post-deploy smoke ผ่าน | DevOps/SRE (function ใต้ CTO) | Owner/CEO (ประตู production) + QA verify |
| **G8** Monitor | monitor → intent ใหม่ / ปิด | deploy สำเร็จ + baseline/alert ตั้งไว้ | steady ตามเกณฑ์ หรือมี incident → `intent.md` ใบใหม่ผูกกับใบเก่า | SRE/monitor | CEO (รายงาน) · Owner (กรณีหนักมาก) |

### 2.3 กฎเหล็กของ state machine

1. **1 intent = 1 สายงาน** (branch/งาน) ชื่ออ้าง intent id + spec version ใน PR เสมอ 🟡
2. **Agent ห้ามเป็นทั้ง maker และ checker ของประตูเดียวกัน** ✅ หลักเดียวกับ `rules/06-certification.md`
3. **ประตู G7 เป็นประตูของคนเสมอ** 🟡 (ข้อเสนอ; ต้องตัดสินว่า CEO อนุมัติแทน Owner ได้ในกรณีใด ❓ → บางส่วนตอบแล้ว: rollback ฉุกเฉินตาม Q2 ✅ 2026-12-08 §11; กรณีอื่นของ G7 ยังเปิด)
4. **ห้ามแก้ artifact ที่อนุมัติแล้วโดยไม่ bump version และบันทึกใน Change Log** (§3)
5. **ถ้าประตูไม่ผ่าน ให้สถานะคงอยู่ที่เดิม** และรายงาน `blocked` พร้อมหลักฐาน ไม่ใช่ "เกือบผ่าน" 🟡

> **Q6 ✅ Owner ตัดสิน 2026-12-08:** ไม่ตั้งกฎข้ามลูป (hotfix bypass) ไว้ล่วงหน้า — เมื่อเกิดเหตุจริงให้ยกมาหารือร่วมกันและตัดสินเป็นกรณี ไม่มี bypass อัตโนมัติ

### 2.4 บทบาทที่เกี่ยวข้อง (RACI ย่อ)

| บทบาท | ในลูปนี้ | หมายเหตุ |
|:------|:---------|:---------|
| Owner (Dr.solodev) | L5: อนุมัติประตู production, นโยบาย, กรณี heavyweight | `rules/01-receive.md` |
| CEO (เทอโบ) | L4: เจ้าของ intent, coordinate, รายงาน Owner | |
| COO (กิจ) | L3: gatekeeper ของ process/audit trail (ข้อเสนอ) | `profiles/INDEX.md` |
| Product (โปรดัค) | เขียน spec, ตรวจ intent, traceability | |
| CTO (เวคเตอร์) | เจ้าของ technical gate; ครอบ Engineering/QA/CyberSec ตาม roster ปัจจุบัน | `profiles/INDEX.md` |
| QA (QA-ทีม) | ตรวจความน่าเชื่อถือของเทสต์/หลักฐาน | function ใต้ CTO |
| CyberSec (ซาย) | security review, threat model, IR | function ใต้ CTO · ทีมมี threat-analyst/vulnerability-assessor/incident-responder/red-team-operator |
| DevOps/SRE | deploy, rollback, monitor | ❓ ไม่มี head ใน roster ปัจจุบัน — ต้องมอบหมายใต้ CTO → **✅ Q11 Owner ตัดสิน 2026-12-08: CTO รับผิดชอบรวม · SRE นำเส้น app/busd · DevOps นำ config/MCP · Incident Commander ประสานเมื่อเกิดเหตุ** |

> **Q10 ✅ Owner ตัดสิน 2026-12-08:** ใช้ข้อเสนอเดิมของ reviewer pool ไว้ก่อน — ผู้ตรวจต้องไม่ใช่ผู้ทำ · หมุนเวียน CTO+QA+CyberSec · งานความเสี่ยงสูงใช้ผู้ตรวจ 2 คน · แผนกผู้ตรวจอิสระเป็นอนาคต

---

## 3. นิยาม "พร้อม" ของ artifact และกฎการแก้ไขแบบมีเวอร์ชัน

### 3.1 ตารางความพร้อม

| Artifact | "พร้อม" เมื่อ (ขั้นต่ำ) | เจ้าของ | ผู้ตรวจ | เทมเพลต |
|:---------|:-------------------------|:--------|:--------|:--------|
| `intent.md` | ระบุ (1) อยากได้อะไร (2) ทำไมตอนนี้ (3) ติดอะไร (4) success signal ที่วัดได้ ≥1 (5) ขอบเขต/ไม่ทำอะไร (6) owner + sponsor (7) ไม่มีคำถาม blocking ที่ไม่มีเจ้าของ | CEO | Product | `docs/templates/loop/intent.md` |
| `spec.md` | (1) เป้าหมาย/ไม่ใช่เป้าหมาย (2) acceptance criteria ทุกข้อทดสอบได้ (3) threat model + data classification (4) brand/UX ที่กระทบ (5) dependency/ข้อจำกัด (6) ธงทุกข้อมีสถานะ + ผู้อนุมัติ (7) version + Change Log | Product | CTO + CyberSec (+CEO) | `docs/templates/loop/spec.md` |
| `plan.md` | (1) อ้าง spec version (2) ไฟล์ที่แตะเป็นตาราง (3) test plan: เทสต์ที่จะเขียน **ก่อน** fix + เทสต์ที่จะ lock (4) security impact (5) rollback/migration (6) ลำดับงาน (7) Deviation Log (8) หลักฐาน red→green ครบ: คำสั่ง + log/ผลรัน+exit code + commit ก่อน fix (fail) และหลัง fix (ผ่าน) + PR (ไม่งั้นไม่ผ่าน G3) | Engineering | Product + CTO | `docs/templates/loop/plan.md` |
| `Axis.md` / `agent.md` | entry มี: id, วันที่, ผู้บันทึก, หลักฐาน, กฎที่เสนอ, ขอบเขต, สถานะ, วันทบทวน | หัวหน้าแผนก | หัวหน้าแผนก (ทบทวน) | `docs/templates/loop/axis-memory.md` |

> **Q9 ✅ Owner ตัดสิน 2026-12-08:** CEO ประเมินและกำหนดเป็นรายงานเป็นรายใบ — งานเล็กมากที่เปลี่ยนนิดหน่อยข้าม spec เต็มได้ แต่ถ้ากระทบส่วนสำคัญต้องใช้กระบวนการเต็ม (ผู้ทำประเมินเองไม่ได้)

### 3.2 กฎการแก้ไขแบบมีเวอร์ชัน

| กรณี | ทำได้โดย | ต้องอนุมัติจาก | ผลต่อลูป |
|:-----|:---------|:---------------|:---------|
| intent: Clarify (ความหมายชัดขึ้น ไม่เปลี่ยนขอบเขต) | CEO | Product | ไม่ต้อง restart |
| intent: Scope change | CEO | Owner | กลับไป G0 |
| spec: Clarify (ถ้อยคำ, ไม่แตะ acceptance criteria) | Product | CTO (inform) | version minor |
| spec: เปลี่ยน acceptance criteria / security / ขอบเขต | Product | CEO (+Owner ถ้าเปลี่ยนเจตนาของ intent) | **ยกธง 🚩** + กลับไป G2 |
| plan: เปลี่ยนลำดับ/ไฟล์ภายใน spec เดิม | Engineering | CTO | บันทึก Deviation Log |
| plan: เปลี่ยนจนกระทบ spec | Engineering | ต้องยกระดับเป็น spec amendment ก่อน | กลับไป G2 |

**รูปแบบ version:** `vMAJOR.MINOR` ต่อ artifact โดย MAJOR = เปลี่ยนสิ่งที่ตกลงกัน (scope/acceptance), MINOR = clarification ทุกตาราง Change Log มีคอลัมน์ `version | date | change | by | approval ref` และแต่ละเวอร์ชันที่อนุมัติแล้วควรมี SHA-256 เก็บใน audit trail 🟡

---

## 4. ชั้น Security พาดขวางทุกขั้น

> เจ้าของชั้นนี้: CyberSec (ซาย) หัวหน้าด้านความปลอดภัย พร้อมทีม threat-analyst / vulnerability-assessor / incident-responder / red-team-operator / security-engineer (function ใต้ CTO ตาม `profiles/INDEX.md`)

### 4.1 ตารางกิจกรรมต่อขั้น

| ขั้น | กิจกรรม security | Maker | Checker | หลักฐาน |
|:-----|:------------------|:------|:--------|:--------|
| intent | ระบุ asset/data ที่อาจกระทบ + ความอ่อนไหวเบื้องต้น | CEO/Product | CyberSec (consult) | บันทึกใน intent §7 |
| spec | **threat model**: asset, trust boundary, entry point, abuse case, data classification, secret handling | Product | CyberSec | section Security ใน `spec.md` |
| plan | **security impact**: attack surface ที่เปลี่ยน, dependency ใหม่, auth/permission ที่แตะ | Engineering | CyberSec + CTO | section Security impact ใน `plan.md` |
| build | secret scan ก่อน commit, ห้าม hardcode credential, pin dependency | Engineering | machine hook (ไม่ใช่หลักฐานเพียงลำพัง) | scan log + exit code |
| test | **secret scan + SAST + dependency check** (+ DAST เมื่อเป็น service ที่มี input ภายนอก) | QA/Engineering | CyberSec | report + severity table |
| review → deploy | **security review ก่อน deploy**; red-team เมื่อเป็นการเปลี่ยนที่เสี่ยงสูง | CyberSec | CTO + human ที่ G7 | security sign-off |
| deploy | ตรวจ artifact hash, ไม่มี secret ใน config/ไฟล์, least privilege | DevOps/SRE | CyberSec | deploy record |
| production | security monitoring, IR playbook, incident → intent ใหม่ | SRE + CyberSec | CEO/Owner | incident report |

### 4.2 นโยบาย secret (hard rule)

- **Secret ห้ามเข้า repo** ✅ (`rules/04-safety.md`; `.env` ถูก gitignore; คู่มือ `docs/API-KEY-PROTECTION.md`) 🟡 ใช้กับ artifact ใหม่ทุกชนิด (log, evidence, ไฟล์แนบ)
- หลักฐานที่เก็บต้อง **มีแค่ชื่อ/path/ผลลัพธ์ ไม่มีค่าจริงของ secret** 🟡
- ถ้าพบ secret หลุด: หยุดลูปทันที → แจ้ง CyberSec + CEO → เก็บกวาด + rotate ก่อนดำเนินการต่อ (ห้าม "ลบทิ้งแล้วไปต่อ") 🟡

### 4.3 กฎหยุดของชั้น security

- SAST/secret scan/dependency check ระดับ High/Critical ที่ยังไม่แก้ = **hard block** ที่ G5/G6 🟡
- CyberSec ให้ความเห็นได้ทุกประตู; ❓ ต้องตัดสินว่า CyberSec มี veto หรือเป็น advisory (แนวเทียบ: CFO veto ใน repo เป็น advisory) → **✅ Q5 Owner ตัดสิน 2026-12-08: veto เฉพาะระดับ High–Critical; ระดับกลางดูเป็นรายกรณีตามเกณฑ์ที่รับได้**
- Waiver ด้าน security ต้องอนุมัติโดย Owner เท่านั้น 🟡

---

## 5. ความจำของทีม (`Axis.md`) และ `agent.md`

Owner ต้องการให้ทีมจดความรู้ (โดยเฉพาะ "ผิดเรื่องเดิมซ้ำ 2–3 ครั้ง ให้จดลงไปทันที") หลักคือ: ความจำของ agent ใช้ปรับพฤติกรรม แต่ **กฎที่คนบังคับต้องอยู่ใน `rules/`/`sop/` เท่านั้น**

### 5.1 สามระดับของความรู้ 🟡

| ระดับ | ที่เก็บ | ผู้ใช้ | ลักษณะ |
|:-----:|:--------|:------|:--------|
| L1 | `agent.md` (ต่อ agent) | agent ตัวนั้น | โน้ตทำงานส่วนตัว ยังไม่ผ่านการทบทวน |
| L2 | `Axis.md` (ทีม/แผนก) | ทีม | ความจำร่วมที่หัวหน้าทบทวนแล้ว ใช้เป็น guidance |
| L3 | `rules/` + `sop/` + hook | ทั้งองค์กร | กฎบังคับที่คนกำหนด/อนุมัติ |

การยกระดับ L1 → L2 → L3 ต้องมีคนทบทวน (หัวหน้า/CEO) และ agent ห้ามยกระดับกฎเอง 🟡

### 5.2 กติกาการบันทึก

1. **Append-only** — ห้ามแก้หรือลบ entry เดิม; ถ้าตกยุคให้เพิ่ม entry ใหม่สถานะ `retired` อ้าง id เดิม 🟡
2. **ทุก entry ต้องมีหลักฐาน** (path/log/PR/ตัวเลข) + วันที่ + ผู้บันทึก 🟡
3. **กติกา "ผิดซ้ำ 2–3 ครั้ง"** — นับ occurrence ใน entry เดิม: ครั้งที่ 2 = บันทึกได้, ครั้งที่ 3 = **บังคับบันทึก** + แจ้งหัวหน้าแผนก 🟡
4. **ทบทวนรายเดือน/ก่อน milestone** — retire กฎที่ไม่จริงแล้วพร้อมเหตุผล; ห้ามเก็บกฎตายไว้ให้รก 🟡 → **✅ Q7 Owner ตัดสิน 2026-12-08: CTO+CEO ทบทวน `Axis.md` ร่วมกัน ทำได้เองไม่ต้องรอ Owner และอนุมัติให้ตั้งเป็น automation วนซ้ำรายเดือนได้** (บันทึกเป็นข้อกำหนด automation รอ implement — ยังไม่สร้างจริงในรอบนี้)
5. **ห้ามบันทึก** secret, ข้อมูลส่วนบุคคล, credential, หรือคำสั่ง one-off ที่ไม่มีคุณค่าเรียนรู้ 🟡
6. ความรู้ระดับ CEO (`brain/learnt.md`) ✅ ยังอยู่แยกจาก `Axis.md` (ทีม) — ไม่ทับกัน

### 5.3 รูปแบบ entry ขั้นต่ำ

ดู `docs/templates/loop/axis-memory.md` — ประกอบด้วย `id`, `date`, `author`, `scope`, `trigger` (ผิดซ้ำกี่ครั้ง/เหตุการณ์), `rule`, `evidence`, `status` (`proposed|adopted|retired`), `review_by`

---

## 6. ความเชื่อถือของเทสต์

### 6.1 เทสต์ที่ lock แล้ว

- เทสต์ที่ครอบ behavior หนึ่งและเขียวแล้ว = **locked** 🟡
- แก้ locked test ต้องมีป้าย `test-change` + เหตุผล + QA อนุมัติ + อ้าง spec version 🟡
- ห้ามใช้วิธี "ทำให้เขียว" ด้วย `skip`, `xfail` ที่ไม่มี ticket, หรือลด assertion เงียบ ๆ 🟡

### 6.2 กฎ "แก้โค้ดก่อนแก้เทสต์"

1. เจอบั๊ก → เขียนเทสต์ที่ **fail ก่อน** แล้วล็อกไว้ → แก้โค้ดจนเทสต์ผ่าน → lock 🟡
2. **เทสต์พังต้องแก้โค้ด ไม่ใช่แก้เทสต์** 🟡
3. ข้อยกเว้นเดียว: **spec ผิด** → หยุด, ยกธง, อนุมัติ spec amendment (§3.2) แล้วจึงแก้เทสต์พร้อมอ้าง spec version ใหม่ 🟡
4. Flaky test → กัก (quarantine) + ผู้ออกแบบต้องแก้ภายในเวลาที่ตกลง; ห้ามลบเพื่อให้ CI เขียว 🟡

### 6.3 เกณฑ์ CI เขียว

- รันชุดเต็มแบบเดียวกับ CI: `python -m pytest tests/ central_bus/tests/ --tb=short --cov-report=json:.coverage.json --no-header -q` ✅ (คำสั่งจริงใน `AGENTS.md`)
- เทสต์ใหม่ต้องถูกนับใน suite (ไม่มี skip ใหม่), coverage ไม่ลดต่ำกว่า baseline 9 ✅ (baseline ตั้งใจต่ำ — ห้าม "แก้" โดยเพิ่มเลขเงียบ ๆ)
- หลักฐานที่แนบได้: pytest log + exit code, `.coverage.json`, CI run id/link, screenshot สำหรับ UI 🟡

> **X4 ✅ Owner ตัดสิน 2026-12-08:** ใช้ข้อ (ก) ของ ADR-029 — ยึด **9% เป็นพื้นบังคับก่อน** แล้วค่อย ๆ ยกระดับทีละโมดูลผ่าน ADR เมื่อภาพรวมแข็งแรงขึ้น; วันนี้ยังไม่ต้องขึ้น 80% · **implement 2026-12-15:** `workers/qa_signoff_gate.py` + `sop/SOP-04-deploy.md` + `docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` EX-4
> **X5 ✅ CEO ตัดสิน 2026-12-08:** `/deploy` ต้องเรียก QA gate ด้วยมาตรฐานเดียวกับ CI ไม่ให้ข้ามเงียบ ๆ · **implement `23eedcc`** (`scripts/deploy-qa-gate.py` + `opencode.jsonc`)

---

## 7. ความเชื่อถือของ rollback

> เงื่อนไขก่อนให้ลูป deploy เองได้: "ติดตั้งซ้ำได้ + ถอยกลับได้ + เคยรันจริงแล้ว"

### 7.1 สิ่งที่ต้องมี

| องค์ประกอบ | ข้อกำหนด | สถานะ |
|:-----------|:---------|:-----:|
| Artifact ที่ติดตั้งซ้ำได้ | immutable artifact (wheel/container) + SHA-256 + คำสั่งติดตั้งที่ทดสอบแล้ว | 🟡 (precedent: `solocorp-0.1.0-py3-none-any.whl` ใน `AGENTS.md` ✅) |
| Runbook rollback | อยู่ใน `docs/runbooks/` ตามรูปแบบเดิมของ repo | 🟡 (`docs/runbooks/` มีจริง ✅) |
| **เคยรันจริง** | runbook ต้องถูก rehearsal บนงานทดลอง ≥1 ครั้ง พร้อม output + exit code + เวลาที่ใช้ | 🟡 |
| ผู้อนุมัติ | production rollback: Owner+CEO; กรณีฉุกเฉิน **✅ Q2 ตัดสินแล้ว 2026-12-08 = hybrid**: CEO on-call สั่ง rollback ได้เองเฉพาะเส้นทางที่ซ้อมแล้วใน runbook และไม่ทำลายข้อมูล (config deploy, app/busd restart, MCP reconnect) แล้วแจ้ง Owner ทันที · rollback ที่กระทบข้อมูลหรือย้อนไม่ได้ = รอ Owner อนุมัติเสมอ · ทุกครั้งบันทึกหลักฐานก่อน/หลัง + ผู้สั่งใน audit trail | ✅ (Q2, §11) |
| หลักฐานก่อน autonomy | บันทึก rehearsal + RTO ที่วัดได้ + แผนจัดการข้อมูลที่อาจไม่ reversible (migration) | 🟡 |

> **Q11 ✅ Owner ตัดสิน 2026-12-08 (เจ้าของ rollback path):** CTO รับผิดชอบรวม · SRE นำเส้น app/busd · DevOps นำ config/MCP · Incident Commander ประสานเมื่อเกิดเหตุ

### 7.2 กฎ

1. ถ้าไม่มี rollback ที่ rehearsal แล้ว ลูป **ห้าม deploy เอง** (fail-closed) 🟡
2. Migration ที่ย้อนกลับไม่ได้ต้องมี forward-fix plan ก่อน deploy 🟡
3. Rollback ทุกครั้งถูกบันทึกใน audit trail: ใครสั่ง เมื่อไร เพราะอะไร หลักฐานอะไร 🟡
4. ห้ามแตะ production "เพื่อลอง" — rehearsal ต้องทำบนงานทดลองเท่านั้น 🟡

---

## 8. การเฝ้า production

### 8.1 Metric ขั้นต่ำ (ข้อเสนอ)

| หมวด | Metric | ตัวอย่างเกณฑ์ ❓ |
|:-----|:-------|:----------------|
| สุขภาพ | error rate, availability | > 2× baseline หรือ > 5% ใน 30 นาที |
| ประสิทธิภาพ | latency p95, timeout count | > 2× baseline ต่อเนื่อง 30 นาที |
| ทรัพยากร | CPU/RAM/disk, restart count | restart loop ≥ 3 ครั้ง/10 นาที |
| คิว/งาน | queue depth, task failed | เพิ่มต่อเนื่องไม่ลด 1 ชม. |
| ค่าใช้จ่าย | token/cost ต่อวัน | เกินเพดาน §9 |
| Security | auth failure, secret-scan alert, anomaly | แจ้ง CyberSec ทันที |

- **Baseline** = ค่ากลางจากการทำงานปกติ (ขั้นต่ำ rolling 7 วัน หรือ baseline ของ release ก่อน) 🟡
- ตัวเลขทั้งหมดเป็นข้อเสนอ ต้อง calibrate ต่อ service ก่อนใช้จริง ❓ → **✅ Q1 Owner ตัดสิน 2026-12-08: เกณฑ์ตัวเลขใช้ได้ แต่ 30% = "ต้องเข้าแก้ไข" และ 50% = วิกฤต "ช้าเกินไป" ต้องเรียก Owner+CEO ทันที**

### 8.2 ระดับความผิดปกติและสิ่งที่ทำ

| ระดับ | เกณฑ์ (ข้อเสนอ) | สิ่งที่ทำ | ใคร |
|:-----:|:-----------------|:----------|:----|
| **เพี้ยนนิด** | เบี่ยงเบนเล็กน้อยไม่เกินเกณฑ์, ไม่กระทบผู้ใช้ | **จด** ใน ops journal + ติดตามต่อ | SRE/monitor |
| **เพี้ยนมาก** | เกินเกณฑ์ต่อเนื่อง / error rate สูง / restart loop | **เรียก CEO/ทีมวิเคราะห์ แต่ห้ามแตะ production**; วิเคราะห์ read-only | CEO + department head |
| **หนักมาก** | outage, data loss, security incident | CEO+Owner ร่วมวิเคราะห์ **รออนุมัติก่อน PR/rollback** เว้นแต่เป็นเส้นทางที่ซ้อมแล้วและไม่ทำลายข้อมูล — CEO on-call สั่งได้ตาม Q2 ✅ (2026-12-08) แล้วแจ้ง Owner ทันที; rollback ที่กระทบข้อมูลยังต้องรอ Owner | Owner + CEO |

### 8.3 กฎ

1. **ห้าม agent แตะ production เองโดยไม่มีอนุมัติ** 🟡
2. ทุก incident ต้องจบที่อย่างใดอย่างหนึ่ง: postmortem + **`intent.md` ใบใหม่** (ลูปปิด) หรือปิดพร้อมเหตุผลว่าไม่ใช่ปัญหา 🟡
3. ใช้ `sop/SOP-05-incident.md` ✅ เป็นฐานของ IR flow
4. incident ที่เกี่ยวกับ security ต้องมี CyberSec (incident-responder) เป็นหัวหน้าทีมตอบสนอง 🟡

---

## 9. เพดานค่าใช้จ่าย/จำนวนรอบ, การหยุดลูป และ audit trail

### 9.1 เพดานต่อ intent (ข้อเสนอ ต้อง calibrate ❓)

| เพดาน | ค่าเริ่มต้นที่เสนอ | เมื่อเกิน |
|:------|:------------------|:----------|
| รอบ build↔test | 3 รอบ | หยุด + escalate CEO |
| เวลารวม | 1 working day (สำหรับงานขนาดเล็ก) | หยุด + รายงาน |
| Token/cost | ตามเพดานของ LLM provider ที่มีอยู่ (`SOLOCORP_LLM_DAILY_*` ✅ มีอยู่จริง) | หยุด ไม่ยิง LLM เพิ่ม |
| ไฟล์ที่แตะ | แจ้งเมื่อเกินขอบเขต plan | ต้องอนุมัติ plan amendment |
| จำนวน waiver | ต่อประตู ≤ 1 | เกินแล้วต้อง CEO/Owner |

> **Q3 ✅ Owner ตัดสิน 2026-12-08:** ใช้เพดานชั่วคราวตามตารางนี้ระหว่างช่วงเร่งพัฒนา และต้องมีเพดานจริงเมื่อเริ่มใช้งานจริงจัง (ตัวเลขสุดท้ายยัง calibrate ได้)

### 9.2 การหยุดลูป (fail-closed conditions)

หยุดทันที + สถานะ `blocked` + แนบหลักฐาน เมื่อ:

1. artifact ที่ต้องใช้หาย / hash ไม่ตรง / version ไม่ชัด
2. ไม่มี verdict หรือ verdict ไม่มีผู้เซ็น
3. เทสต์ flaky หรือ lock test ถูกแก้โดยไม่มีอนุมัติ
4. rollback ไม่พร้อม (§7)
5. security finding High/Critical ค้างอยู่
6. เกินเพดาน §9.1 หรือข้อมูลไม่พอต่อการตัดสิน (spec กำกวม)
7. พบ secret ใน artifact/หลักฐาน

### 9.3 Audit trail

ทุกการเปลี่ยนสถานะเขียนเป็น entry ต่อบรรทัด (JSONL) เก็บแบบ append-only:

```json
{"ts":"2026-12-08T10:00:00Z","intent":"INT-001","from":"test","to":"review","gate":"G5","verdict":"pass","actor":"engineering-changful","checker":"qa-team","artifacts":["spec.md#sha256:…","test-log#sha256:…"],"approval":null}
```

> **Clarification 2026-12-15 (OQ-P4-1 · CEO co-sign: `PHASE4-CEO-DECISION-2026-12-15.md` + `g3-ceo-decision-2026-12-15.md`):** audit trail มีสองไฟล์ append-only ใน intent dir เดียวกัน — `transitions.jsonl` (verdict `{pass, superseded}` · writer-only หลัง bootstrap) และ `automation/gate-attempts.jsonl` (verdict `{fail, blocked, error}` · writer-only · `attempt_id <intent>-<gate>-<n>` · cross-link `prior_attempts[]`) · waiver ต้องมี `expires_at` (fail-closed เมื่อหมดอายุ) · legacy `INT-20261215-01` คงเดิม read-only · schema v1 contract + bootstrap rule: `docs/runbooks/SDLC-PHASE4-FOUNDATIONS.md`

- ที่เก็บ (**✅ Owner ตัดสิน 2026-12-08, Q4 = Central Bus ก่อนในช่วงแรก**): audit trail ทั้งหมดเก็บใน Central Bus แบบ JSONL append-only ตามแนวทาง `bus/evidence/` ของ SOP-06 — path ที่เสนอ `bus/evidence/sdlc-loop/<intent-id>/transitions.jsonl` · ยังไม่ผลักเข้า git ในระยะแรก และไม่ `git add -f` evidence bundle ในช่วงนี้ · หลักฐานจึงยังอยู่ที่ Central Bus และยังไม่เข้า git history
- ห้ามแก้/ลบ entry; แก้ด้วย entry ใหม่ 🟡
- ระยะเวลาเก็บ (retention): ข้อเสนอเดิม = ตลอดอายุของ intent + 1 ปี → **✅ Q12 Owner ตัดสิน 2026-12-08: เก็บ 90 วัน** และ **ต้องมีระบบแจ้งเตือนล่วงหน้าก่อนถึงกำหนด** (แจ้ง 7 วันและ 1 วัน พร้อมจำนวน/ขนาด และให้เลือกเก็บต่อหรือลบ — ห้ามลบเงียบ ๆ) · **อัปเดต 2026-12-15:** เครื่องมือรายงาน `scripts/evidence-retention.py` (report-only) + `docs/runbooks/EVIDENCE-RETENTION.md` — การลบจริงยังไม่เปิดใช้ · รายละเอียดการเข้าถึงและ Q4 สำเนา git ภายหลังยังเป็นคำถามเปิด ❓

---

## 10. แผนทยอยสร้าง 5 ระยะ (Owner เห็นชอบ)

| ระยะ | สิ่งที่สร้าง | ผ่านเมื่อ (exit criteria) | เจ้าของ |
|:----:|:-------------|:--------------------------|:--------|
| **1** | เอกสารรากฐานนี้ + เทมเพลต `docs/templates/loop/` | Owner/CEO อนุมัติ v0.1 → v1.0 | Product |
| **2** | เทสต์/rollback ที่เชื่อได้ | (a) มี test-lock policy + hook ตัวอย่าง (b) rollback rehearsal บนงานทดลอง ≥1 ครั้ง มี output จริง (c) evidence เก็บครบ | CTO + QA + CyberSec |
| **3** | ลูป manual ครบรอบ 1 ใบ | intent จริง 1 ใบวิ่ง G0→G8 ด้วยมือ มี audit trail ครบ + เกิด new intent จาก monitor | CEO + ทุกฝ่าย |
| **4** | อัตโนมัติทีละ transition | ต่อ transition: มี hook test, maker≠checker ยังคงอยู่, audit entry ถูกเขียน, และ automation เอง rollback ได้ | CTO + COO |
| **5** | Production loop | ลูปวิ่งเองภายใต้ประตู human ที่ G7 + monitoring → intent อัตโนมัติ ตามเกณฑ์ที่ตกลง | Owner + CEO |

หลักการของแผน: **ห้ามข้ามระยะ**; ระยะ 4 ต้องอัตโนมัติทีละ transition ไม่ใช่เปิดทั้งลูป; ทุกระยะต้องมีหลักฐานก่อนไปต่อ ✅ (แนวเดียวกับ `rules/06-certification.md`)

> **Q8 ✅ Owner ตัดสิน 2026-12-08:** เริ่มใช้ลูปกับ SoloCorp App ใน repo นี้

---

## 11. คำถามเปิดที่ยังต้องให้ Owner/CEO ตัดสิน

> Q1–Q12 ได้รับคำตัดสินครบแล้ว 2026-12-08 (แถว ✅) · X4/X5 ของ ADR-029 มีคำตัดสินแล้วเช่นกัน (บันทึกใน `SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` §2.2) · รายละเอียดที่ยังเปิด (การเข้าถึง audit trail / สำเนา git) ระบุไว้ในแถว Q4 และ Q12

| # | คำถาม | ตัวเลือกที่เห็น | ข้อเสนอของ Product |
|:-:|:------|:----------------|:-------------------|
| Q1 | เกณฑ์ "เพี้ยนนิด/เพี้ยนมาก" ของแต่ละ service | ตั้งตัวเลขตายตัว vs calibrate หลัง baseline | calibrate ก่อน Phase 5 · **✅ Owner ตัดสิน 2026-12-08: เกณฑ์ตัวเลขใช้ได้ แต่ 30% = "ต้องเข้าแก้ไข" และ 50% = วิกฤต "ช้าเกินไป" ต้องเรียก Owner+CEO ทันที** |
| Q2 ✅ | ใครสั่ง rollback ได้ตอนฉุกเฉิน (กลางคืน/ไม่มี Owner) | CEO on-call สั่งได้แล้วรายงาน vs รอ Owner เท่านั้น | **✅ Owner ตัดสิน 2026-12-08: hybrid** — CEO on-call สั่ง rollback ได้เองเฉพาะเส้นทางที่ซ้อมแล้วใน runbook และไม่ทำลายข้อมูล (config deploy, app/busd restart, MCP reconnect) แล้วแจ้ง Owner ทันที · rollback ที่กระทบข้อมูลหรือย้อนไม่ได้ต้องรอ Owner อนุมัติเสมอ · ทุกครั้งต้องมีหลักฐานก่อน/หลังและผู้สั่งใน audit trail (ข้อเสนอเดิมของ Product: CEO สั่งได้เฉพาะ runbook ที่ rehearsal แล้ว)
| Q3 | เพดาน cost/รอบต่อ intent | ตาม provider limit vs แยกงบต่อ intent | แยก ledger ต่อ intent · **✅ Owner ตัดสิน 2026-12-08: ใช้เพดานชั่วคราวที่เสนอไว้ระหว่างช่วงเร่งพัฒนา และต้องมีเพดานจริงเมื่อเริ่มใช้งานจริงจัง** |
| Q4 ✅ | Audit trail เก็บที่ไหน | git vs Central Bus (`bus/evidence`) | **✅ Owner ตัดสิน 2026-12-08: Central Bus ก่อนในช่วงแรก** — audit trail ทั้งหมดเก็บใน Central Bus (JSONL append-only) ยังไม่ผลักเข้า git ในระยะแรก · evidence bundle คงอยู่ใต้ `bus/evidence/` ตามเดิมโดยไม่ `git add -f` ในช่วงนี้ · retention และการย้ายไป git ภายหลังยังเป็นคำถามเปิด ❓ → **อัปเดต 2026-12-08: retention ตัดสินแล้วที่ Q12 (90 วัน); การย้ายเข้า git ภายหลังยังเปิด** (ข้อเสนอเดิมของ Product: Central Bus + สำเนา git เมื่อปิด intent — ส่วนสำเนา git ยังไม่ตัดสิน) |
| Q5 | CyberSec มี veto หรือ advisory | veto vs advisory | High/Critical = veto · **✅ Owner ตัดสิน 2026-12-08: CyberSec มี veto เฉพาะระดับ High–Critical; ระดับกลางดูเป็นรายกรณีตามเกณฑ์ที่รับได้** |
| Q6 | Hotfix path (แก้ production ด่วน) bypass ลูปได้ไหม | bypass + postmortem vs ต้องวิ่งลูปย่อ | ลูปย่อ 3 ประตู (G4/G6/G7) + postmortem · **✅ Owner ตัดสิน 2026-12-08: ไม่ตั้งกฎข้ามลูปไว้ล่วงหน้า ให้ยกมาหารือร่วมกันเมื่อเกิดเหตุจริง** |
| Q7 | `Axis.md` ทบทวนบ่อยแค่ไหน ใครยกระดับเป็น `rules/` | รายเดือน vs per milestone | รายเดือน + ต้องมี CEO · **✅ Owner ตัดสิน 2026-12-08: CTO+CEO ทบทวนร่วมกัน ทำได้เองไม่ต้องรอ Owner และอนุมัติให้ตั้งเป็น automation วนซ้ำรายเดือนได้** (ข้อกำหนด automation รอ implement) |
| Q8 | ลูปนี้ใช้กับ repo/service ไหนก่อน | AXIS app อย่างเดียว vs ทั้ง org | เริ่มที่ AXIS app (repo นี้) · **✅ Owner ตัดสิน 2026-12-08: เริ่มใช้ลูปกับ SoloCorp App ใน repo นี้** |
| Q9 | ทุก intent ต้องมี spec เต็มหรือมี "small change path" | เต็มทุกใบ vs path ย่อ | path ย่อสำหรับงาน < 1 วัน แต่คง security check · **✅ Owner ตัดสิน 2026-12-08: CEO ประเมินและกำหนดเป็นรายงาน — งานเล็กมากที่เปลี่ยนนิดหน่อยข้ามได้ แต่ถ้ากระทบส่วนสำคัญต้องใช้กระบวนการเต็ม** |
| Q10 | ใครคือ reviewer pool ที่ G6 และหมุนเวียนอย่างไร | ทีม CTO ทั้งหมด vs rotate รายสัปดาห์ | rotate + ต้องมี 1 คนที่ไม่ใช่ author · **✅ Owner ตัดสิน 2026-12-08: ใช้ข้อเสนอเดิม (ไม่ใช่ผู้ทำ, หมุนเวียน CTO+QA+CyberSec, ความเสี่ยงสูงมี 2 คน) ไว้ก่อน; แผนกผู้ตรวจอิสระเป็นอนาคต** |
| Q11 | DevOps/SRE จะสังกัดไหน | function ใต้ CTO vs ตั้ง head ใหม่ | ใต้ CTO ก่อน (ยังไม่มี head ใน roster) · **✅ Owner ตัดสิน 2026-12-08: CTO รับผิดชอบรวม โดย SRE นำเส้น app/busd, DevOps นำ config/MCP และ Incident Commander ประสานเมื่อเกิดเหตุ** |
| Q12 | เก็บ audit trail นานเท่าไร และใครเข้าถึงได้ | 1 ปี vs ตลอด | 1 ปีหลังปิด intent · **✅ Owner ตัดสิน 2026-12-08: เก็บ 90 วัน และต้องมีระบบแจ้งเตือนล่วงหน้าก่อนถึงกำหนด (แจ้ง 7 วันและ 1 วัน พร้อมจำนวน/ขนาด ให้เลือกเก็บต่อหรือลบ ไม่ลบเงียบ ๆ)** — **อัปเดต 2026-12-15:** มี `scripts/evidence-retention.py` (report-only) + `docs/runbooks/EVIDENCE-RETENTION.md`; การลบจริง/รายละเอียดการเข้าถึงยังเปิด ❓ |

---

## 12. อ้างอิง (References)

**กฎและ SOP**
- `rules/06-certification.md` — บันได D1–D4, Maker ≠ Checker, หลักฐาน, "ตรวจไม่ได้ = ไม่ผ่าน"
- `rules/01-receive.md` · `rules/02-work.md` · `rules/04-safety.md` · `rules/05-env.md`
- `sop/SOP-04-deploy.md` · `sop/SOP-05-incident.md` · `sop/SOP-06-certification.md` · `sop/INDEX.md`

**ความจำและบริบทองค์กร**
- `brain/learnt.md` · `brain/session-log.md` · `brain/ceo-identity.md`
- `docs/STATUS.md` — สถานะ implementation ปัจจุบัน
- `profiles/INDEX.md` — roster จริง (CTO/QA/CyberSec/Product/COO)

**เครื่องมือและสคริปต์**
- `scripts/validate-opencode-config.py` — ตรวจ `opencode.jsonc` กับของจริงบนดิสก์ (7 checks)
- `docs/API-KEY-PROTECTION.md` — แนวทางจัดการ secret
- `docs/runbooks/` — แนวทาง runbook เดิมของ repo

**Agent ที่เกี่ยวข้อง**
- CTO: `profiles/cto/` (ครอบ Engineering/QA/CyberSec ตาม `profiles/INDEX.md` ปัจจุบัน)
- QA: `profiles/10-qa/SOUL.md`
- CyberSec: `profiles/17-cybersec/SOUL.md` (ทีม threat-analyst / vulnerability-assessor / incident-responder / red-team-operator / security-engineer)
- Product: `profiles/06-product/`
- DevOps/SRE: ❓ ยังไม่มี head ใน roster — บทบาทต้องถูกมอบหมายชัดเจนก่อน Phase 2

**เทมเพลตที่เกี่ยวข้อง**
- `docs/templates/loop/intent.md`
- `docs/templates/loop/spec.md`
- `docs/templates/loop/plan.md`
- `docs/templates/loop/axis-memory.md`

---

## Change Log

| version | date | change | by |
|:--------|:-----|:-------|:---|
| v0.1 | 2026-12-08 | ฉบับแรก — รากฐานของลูป SDLC ตาม Owner brief | @product-manager |
| v0.2 | 2026-12-08 | บันทึกคำตัดสิน Owner: **Q2 = hybrid** (CEO on-call rollback เฉพาะเส้นทางที่ซ้อมแล้วและไม่ทำลายข้อมูล + แจ้ง Owner; กระทบข้อมูล = รอ Owner; หลักฐานก่อน/หลัง + ผู้สั่งใน audit trail) และ **Q4 = Central Bus ก่อนในช่วงแรก** (JSONL append-only, ไม่ผลัก git, `bus/evidence/` ไม่ `git add -f`; retention/ย้าย git ภายหลังยังเปิด) — อัปเดต §2.3, §7.1, §8.2, §9.3, §11 (เอกสารเท่านั้น) | @workflow-architect |
| v0.3 | 2026-12-08 | บันทึกคำตัดสินครบชุด 2026-12-08: **X4** (Owner: ยึด 9% เป็นพื้นก่อน ยกทีละโมดูลผ่าน ADR), **X5** (CEO: `/deploy` เรียก QA gate มาตรฐานเดียวกับ CI), **Q1** (30% = ต้องเข้าแก้ไข / 50% = วิกฤต เรียก Owner+CEO), **Q3** (เพดานชั่วคราวก่อน เพดานจริงเมื่อใช้จริงจัง), **Q5** (CyberSec veto เฉพาะ High–Critical), **Q6** (ไม่ตั้ง bypass ล่วงหน้า), **Q7** (CTO+CEO ทบทวน `Axis.md` รายเดือน + automation รอ implement), **Q8** (เริ่มกับ SoloCorp App), **Q9** (CEO ประเมิน small change path), **Q10** (reviewer pool ตามข้อเสนอเดิม), **Q11** (CTO รวม · SRE app/busd · DevOps config/MCP · IC ประสาน), **Q12** (retention 90 วัน + ระบบแจ้งเตือนรอ implement) — อัปเดต §2.3, §2.4, §3.1, §4.3, §5.2, §6.3, §7.1, §8.1, §9.1, §9.3, §10, §11 (เอกสารเท่านั้น) | @workflow-architect |
| v0.4 | 2026-12-15 | **OQ-P4-1 clarification (§2.2(d)/§9.3):** audit trail = `transitions.jsonl` + `automation/gate-attempts.jsonl` · enums `{pass, superseded}` / `{fail, blocked, error}` · waiver shape `{type, scope, ref, approver, reason, expires_at}` · legacy rule · cross-link `prior_attempts[]` — **CEO co-sign:** `PHASE4-CEO-DECISION-2026-12-15.md` (OQ-P4-1 ruling) + `g3-ceo-decision-2026-12-15.md` (G3 approval INT-20261215-02) | @engineering-changful (Engineering · INT-20261215-02) |
