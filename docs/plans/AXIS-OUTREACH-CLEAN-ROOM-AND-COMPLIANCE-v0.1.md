# AXIS OUTREACH — CLEAN-ROOM & COMPLIANCE v0.1

> **Authority:** CEO/Owner approval (2026-12-20) — สร้าง **AXIS Outreach** เป็น outreach engine ของเราเอง (Sales + CMO) แบบ **clean-room & MIT** · Sellbird (AGPL-3.0) ยังเป็น **benchmark process แยก** แบบ optional เท่านั้น
> **Phase:** 0 — เอกสารอย่างเดียว (docs only) · **ยังไม่ implement · ไม่ commit** (commit เป็นงาน Orchestrator/เจ้าของงานหลังตรวจ)
> **Maker:** Legal — ตุลย์ (Head of Legal, Compliance & Governance) · **Checker:** ต้องมีผู้ตรวจ ≠ ผู้ทำ (CEO / Owner / human counsel)
> **สถานะ:** 🟡 DRAFT — ผ่าน Legal ภายในแล้ว แต่ **ไม่ใช่คำแนะนำทางกฎหมาย**
> ⚠️ **ไม่ใช่คำแนะนำทางกฎหมาย** — ข้อ PDPA / กฎหมายอีเมล marketing ต้องให้ทนายหรือผู้เชี่ยวชาญมนุษย์ตรวจก่อนใช้จริง (เช่นเดียวกับ `legal_vault/templates/privacy-policy-pdpa/th.md` ที่ตั้ง `status: draft`, `requires_external_counsel: true`)

---

## 1. Clean-Room Rules (สำหรับทีม Sales + CMO ที่สร้าง AXIS Outreach)

### 1.1 อ่านได้ / ห้าม (ขอบเขตเดียวที่ใช้ตัดสิน)

| ✅ อ่าน/ใช้ได้ (public + observable) | ❌ ห้ามเด็ดขาด |
|:--|:--|
| เอกสารสาธารณะ: README, หน้าทางการ, changelog, GitHub metadata (stars/license/version), สไลด์/โพสต์สาธารณะ | **ซอร์สโค้ด Sellbird ทุกไฟล์** — ทั้งใน repo clone และ `site-packages`/venv |
| ข้อเท็จจริง license (AGPL-3.0-only + SPDX ใน `LICENSE`/`pyproject.toml`) | **Prompts** (`prompts/`), skill Markdown (`skills/`), ข้อความ UI/หน้าจอแบบคำต่อคำ |
| **Observed behaviour** จากการใช้เป็นกล่องดำ: `tools/list`, ชื่อ tool และรูปคำตอบ/ผลลัพธ์ที่เครื่องมือคืน, พฤติกรรมที่ผู้ใช้มองเห็น | **Test fixtures / ข้อมูลทดสอบ / รายการ test** ของ Sellbird |
| แนวคิดระดับสูง ("pre-send gate", "signals", "ICP fit", "opt-out/DNC") ที่ประกาศสาธารณะ | รายชื่อ banned-phrase, regex, code list, ข้อความ error, โครงสร้างภายใน/ชื่อไฟล์/ชื่อฟังก์ชัน |
| ของเราเองทั้งหมด: `docs/plans/SELLBIRD-ANALYSIS-v0.1.md` แบบ **idea-level เท่านั้น** (ดู §1.3), `sales/`, ADR-030/043, `legal_vault/` | **import / vendor / subprocess** ของ `sellbird` หรือ prompts ในโค้ด AXIS Outreach (ดู §1.4) |

**หลัก:** AXIS Outreach ต้องเขียนใหม่จาก requirements ของเราเอง (Sales + CMO + compliance) — เล่าให้ได้ว่า "ทำไมต้องมีกฎนี้จากปัญหาธุรกิจ/กฎหมายของเรา" ไม่ใช่ "ลอกจากตรงไหนของ Sellbird"

### 1.2 บันทึก Provenance ต่อผู้มีส่วนร่วม (sign-off)

ทุก contributor (agent หรือคน) ต้องลงนามก่อน PR แรกของงาน AXIS Outreach — ใส่ใน PR description **และ** commit trailer ของ commit แรก:

```
Clean-Room-Signoff: I have not read or copied Sellbird source code, prompts,
UI copy, or test fixtures for this work.
Clean-Room-Sources: <public URLs / "none (AXIS docs only)">
Clean-Room-At: <YYYY-MM-DD>
Clean-Room-By: <agent-id / person>
```

- แหล่งที่อ้างได้ใน `Clean-Room-Sources`: `docs/`, ADR, public README ของ Sellbird, บันทึก observed behaviour ของตัวเอง (ไม่ใช่ไฟล์ภายใน)
- ถ้าเคยอ่านไฟล์ต้องห้ามมาก่อน → **ห้ามเซ็นแบบสะอาด** ให้แจ้ง Legal (§1.3) แทน
- เก็บ sign-off รวมใน PR/หลักฐานที่ `bus/evidence/<date>/` (Maker ≠ Checker)

### 1.3 ผู้เคยอ่านโค้ด Sellbird มาก่อน (taint handling)

หลักฐานใน repo: `docs/plans/SELLBIRD-ANALYSIS-v0.1.md` ระบุว่าข้อเท็จจริงมาจาก **clone `ethanplusai/sellbird` @ `6b118c6`** (อ่าน `LICENSE`, `pyproject.toml`, `prompts/`, `skills/`, ไฟล์ภายในเช่น gate/policy/server และนับ test) และ `integrations/sellbird-thai/` (งาน Phase 4 + `tests/test_sellbird_thai_extension.py`) ทำงานใน Sellbird venv + import `sellbird.send_hooks`

| ใคร | ถือว่า | ทำอะไรได้ / ไม่ได้ |
|:--|:--|:--|
| ผู้ทำ/ผู้ช่วยที่สร้าง `SELLBIRD-ANALYSIS-v0.1` (session/agents ตาม git history) | **tainted** | ❌ ไม่ implement / ไม่ design algorithm / ไม่ตั้งชื่อ field ให้ AXIS Outreach · ✅ ส่งต่อได้เฉพาะ license facts + observed-behaviour notes |
| ผู้ทำ `integrations/sellbird-thai/` (รวม test) | **tainted** | ❌ ไม่ implement AXIS Outreach core · ✅ ตรวจ AGPL boundary (Legal role) ได้ |
| คนที่อ่านแค่ README/ใช้ black box | ok | ✅ implement ได้ ถ้าลงนาม §1.2 |
| ยังไม่แน่ใจว่าอ่านอะไร | ถือว่า tainted | ให้ Legal ตัดสินเป็นรายคนก่อน |

- **ผู้ทบทวน clean-room** ต้องเป็นคนละคนกับผู้ทำ และไม่ใช่ tainted list (Maker ≠ Checker)
- `SELLBIRD-ANALYSIS-v0.1.md` ใช้ได้เฉพาะ **แนวคิดระดับสูง** (§3/§4 ของเอกสารนั้น) — **ห้ามใช้เป็น spec** ตั้งแต่รายละเอียดภายใน (ชื่อไฟล์/บรรทัด/จำนวน prompt/รายละเอียด algorithms) · แนะนำให้ CEO/เจ้าของงานเติมหมายเหตุ "non-implementation reference" ที่หัวเอกสารนั้น (ไม่ทำใน Phase 0 นี้)
- ข้อมูล observed behaviour ต้องบันทึกแยก (tool ไหน, input, output ที่มองเห็น, วันที่) ไม่ใช่ "ก๊อปจากโค้ด"

### 1.4 ทำไม repo นี้ยังเป็น MIT

- `LICENSE` = **MIT** (SoloCorp Organization, Dr-SoloDev) — สิทธิ์ที่ให้ไปแล้วเรียกคืนไม่ได้; `pyproject.toml` ระบุ `license = { text = "MIT" }`
- ADR-043 D1/D2: **Core = MIT + DCO**; Domain Packs = commercial แยก
- **AGPL-3.0-only เข้ากับ MIT ในงานรวมชิ้นเดียวไม่ได้** — ถ้าเอาโค้ด AGPL เข้ามา repo นี้ตรง ๆ จะทำให้ obligation ของ AGPL ติดทั้งงานรวม และขัด MIT ที่ประกาศไว้
- ดังนั้น **AXIS Outreach = โค้ดเขียนใหม่ทั้งหมดใน repo นี้ ภายใต้ MIT** ไม่มีเซลล์ใดจาก Sellbird · ไม่มี dependency ที่ต้องมี Sellbird ติดตั้ง

### 1.5 สถานะ `integrations/sellbird-thai/` (AGPL — แยกส่วน)

| ข้อ | สถานะ |
|:--|:--|
| License | **AGPL-3.0-only** แยกจาก MIT core — ไม่อยู่ใน wheel/app/core และไม่ใช่ dependency |
| การใช้ | **ภายในเท่านั้น ยังไม่แจกจ่าย**; ติดตั้งเฉพาะเข้า Sellbird venv (`pip install -e`), import `sellbird.send_hooks` → อาจเป็น derivative/combined ของ Sellbird |
| ถ้าจะแจกจ่าย | ต้อง AGPL-3.0 + เผย source + ผู้เชี่ยวชาญตรวจก่อน (ตาม `SELLBIRD-THAI-EXTENSION-v0.1.md`) |
| ขอบเขต | อยู่คนละ process — AXIS Outreach ต้องไม่ import และไม่ copy ใด ๆ จากโฟลเดอร์นี้ (เช่น `thai_rules.py` แม้เป็น pure module ก็อยู่ในแพ็กเกจ AGPL) |
| ตำแหน่ง | อยู่ใต้ repo เดียวกัน — การย้ายออก/แยก repo เป็นการตัดสินใจของ Owner (§4 R2) |

---

## 2. Data & Outreach Compliance (v0.1 — draft-only, no send)

### 2.1 Contact data minimization

| ✅ เก็บได้ (เท่าที่ต้องใช้) | ❌ ห้ามเก็บ/สร้าง |
|:--|:--|
| ชื่อธุรกิจ, บทบาท/ตำแหน่งงานสาธารณะ, อีเมลติดต่อธุรกิจที่มีแหล่งที่มา, เบอร์/เว็บธุรกิจสาธารณะ | อีเมลเดา/สร้างจากชื่อ (permutation) หรือรายการที่ไม่มี source ยืนยัน |
| `source_url`, `observed_at`, `source_type`, `confidence`, `notes` | ข้อมูลส่วนตัวอ่อนไหว, บัญชีส่วนตัว (ไม่ใช่บทบาทงาน), ข้อมูลจากหลัง login/paywall, สำเนาฐานข้อมูลที่ไม่มีสิทธิ์ |

- เก็บเฉพาะ field ที่ field schema อนุญาต + ต้องมี **`source_url` + `observed_at`** ต่อข้อมูล/สัญญาณ (รูปแบบตาม `sales/README.md` signals v2)
- เก็บตรงตามแหล่ง ไม่อยู่ในบริบทเกินจำเป็น; ไม่ซื้อ/ไม่รับ dump จากแหล่งที่ไม่ชัดว่ามีสิทธิ์

### 2.2 เก็บจากแหล่งสาธารณะ

- ใช้เฉพาะแหล่งที่ **เข้าถึงได้สาธารณะ** — เคารพ robots/ToS/rate limit ของแต่ละแหล่ง · ไม่ login-bound scraping · ไม่ automate บนแพลตฟอร์มที่ห้าม (เช่น LinkedIn automation — ดู `SELLBIRD-ANALYSIS` §7 ข้อ 3)
- ทุก observation บันทึก `source_url` + `observed_at` + วันที่ตรวจ · ผ่านไปเกินหนด refresh (ดู §2.5) → ต้องยืนยันใหม่ ไม่ใช้ต่อแบบเงียบ
- **source allowlist** เป็นการตัดสินใจระดับ Owner (ดู §4 R4) — v0.1 เริ่มจากแหล่งเปิด: เว็บธุรกิจ/public directories/maps ที่เปิดให้ใช้

### 2.3 Suppression / DNC — ต้องเคารพเสมอ

- ใช้ `suppressions.json` (ตาม `sales/README.md`) หรือเทียบเท่าเป็น authoritative list — ตรวจ **ก่อนร่าง** และก่อนมีการแสดง/จัดคิวใด ๆ
- Opt-out จากช่องทางไหนก็ตาม (อีเมล/ข้อความ/เว็บ) → **เพิ่ม suppression ทันที + หยุดติดต่อ**, บันทึกเวลา/ที่มา; จะเอาออกได้ต่อเมื่อมี **human approval** เท่านั้น
- กฎ truth-in-negative: **ไม่มีไฟล์ = ยังไม่ได้ตรวจ** — gate ต้องรายงานตามจริง ไม่ถือว่าผ่าน
- ทุกครั้งที่ตรวจ suppression ให้เก็บหลักฐานใน activity/evidence

### 2.4 ห้าม auto-send · Human approval

- **v0.1 = ร่างเท่านั้น (draft-only)** — ไม่มี tool/credential/ทางส่ง; ไม่มี auto-approve
- ก่อนมีการส่งใด ๆ (ถ้ามีในอนาคต) ต้องมี **human approval ต่อข้อความ/แคมเปญ** ผูกกับเนื้อหา: `{draft_sha256, version, approved_by, approved_at, channel}` — agent ห้าม approve เอง
- approval record เป็น **append-only / tamper-evident** และแยกจาก draft — การ approve ไม่เท่ากับส่ง (การส่งถ้ามี = ขั้นแยกที่คนกด)
- ถ้าเนื้อหาเปลี่ยนหลัง approve → approval เดิมสิ้นผลทันที (hash ไม่ตรง)

### 2.5 Retention (ข้อเสนอ — ยังต้องให้ Owner + human counsel ยืนยัน)

| ข้อมูล | ข้อเสนอ v0.1 | หมายเหตุ |
|:--|:--|:--|
| Contact + signal observation | หมดอายุ **12 เดือน** นับจาก `observed_at` ถ้าไม่ refresh (ต้องมี `source_url` ใหม่) | ตั้งเป็น policy ปรับได้หลัง counsel |
| Draft (ยังไม่ approve) | ลบ/หมดอายุ **30 วัน** | local |
| approval record + suppression | เก็บไว้ตราบเท่าที่จำเป็น (suppression เก็บต่อแม้ลบ contact) | เก็บ record ขั้นต่ำ ไม่เก็บเนื้อหาเต็ม |
| activity log (`activities.jsonl`) | local-only, append-only, **gitignored** | ตาม `sales/README.md` |
| contact/suppression ใน git | 🔴 **ดู §4 R3** — มี PII ใน tracked file | ต้องมีคำตัดสินก่อน v0.1 |

### 2.6 Thai PDPA + email marketing consent/opt-out — สิ่งที่ต้องให้ human counsel ตรวจ

> เอกสารนี้ **ไม่ตีความกฎหมายและไม่อ้างมาตราที่ไม่ได้ตรวจ** — ระบุเป็นประเด็นที่ต้องให้ผู้เชี่ยวชาญไทยตรวจ:

1. **ฐานทางกฎหมาย** ในการติดต่อ B2B ทางอีเมลถึงบุคคล (อีเมลงานยังระบุตัวบุคคลได้) — ต้องใช้ consent/ฐานอื่นหรือไม่, ต้องแจ้งอะไรก่อนเก็บ; PDPA ใช้กับบุคคลธรรมดาด้วย (`docs/strategy/LADDER-1-PLATFORM.md` L8)
2. **สิทธิเจ้าของข้อมูล**: ขอเข้าถึง/ลบ/คัดค้าน — ต้องมีขั้นตอนรองรับ (รวมกรณีลบ contact แต่ยังเก็บ suppression)
3. **email marketing**: ต้องมี opt-out ชัดเจน, ระบุผู้ส่ง, subject/header ไม่หลอก — และ **ต้องยอมรับว่าฐาน consent/opt-out ที่กฎหมายไทยต้องการสำหรับ cold B2B email เป็นเรื่องที่ทนายต้องยืนยัน** (ไม่ให้สรุปเองในโค้ด/เอกสาร)
4. **การโอนข้อมูลออกนอกเครื่อง**: ถ้าใช้ LLM/email provider ภายนอกที่มีข้อมูลติดต่อ/เนื้อหา → เป็นประเด็นโอน/ประมวลผลโดยผู้ให้บริการ ต้องเปิดเผย + ตรวจước
5. **Breach/เหตุขัดข้อง** และ **retention** — policy ขั้นต้นตาม §2.5 ต้องให้ counsel เห็นชอบ

อ้างอิงภายใน: `legal_vault/templates/privacy-policy-pdpa/th.md` (draft, ต้อง external counsel) — **ห้ามใช้เป็นคำตอบสุดท้าย** จนกว่าทนายตรวจ

### 2.7 คำสัญญา Privacy ของ AXIS Outreach (ถ้อยคำที่ใช้ได้)

ใช้ได้เมื่อ **เงื่อนไขจริงครบ** (ต้องมี test/หลักฐานยืนยันก่อนโฆษณา — ดู §5):

> **TH:** "AXIS Outreach รันอยู่บนเครื่องของคุณ — รายชื่อติดต่อ รายการ suppression และบันทึกการทำงานถูกเก็บเป็นไฟล์ในเครื่องคุณ ไม่มีเซิร์ฟเวอร์ SoloCorp และไม่มี telemetry ส่งออก
> เมื่อคุณตั้งค่าโมเดลหรือผู้ให้บริการอีเมลเอง ข้อความที่คุณส่งให้ผู้ให้บริการนั้นจะไปยังผู้ให้บริการรายนั้นตามเงื่อนไขของพวกเขา"
>
> **EN:** "AXIS Outreach runs on your machine. Your contacts, suppression list, and activity log stay in local files on your computer — no SoloCorp server, no telemetry. When you configure your own model or delivery provider, the text you send to it goes to that provider under their terms."

**ห้ามเขียนเกินจริง:** ห้ามพูดว่า "ข้อมูลไม่ออกจากเครื่องเลย" แบบไม่มีเงื่อนไข ถ้าเส้นทางร่างใช้ LLM ภายนอก (ข้อความ/ข้อมูลติดต่ออาจออกไป) · ถ้ามี hosted/SaaS ภายหลัง ต้องแก้ข้อความก่อน

---

## 3. Security (สำหรับ implementation phase)

| เรื่อง | กติกา |
|:--|:--|
| **Secrets** | อยู่ host/env เท่านั้น (mode 0600, แนว `provider.credentials.json`) — **ห้าม** ใน log, git, data file, `activities.jsonl`, evidence · ห้าม commit `.env`, `sellbird-home/`, venv · สแกนก่อนส่ง (`privacy_guard.py`, secret history scan) |
| **PII ในไฟล์** | `privacy_guard.py` สแกนก่อน commit data/doc ที่อาจมีอีเมล/เบอร์ · activity log local-only · อย่าใส่ contact เต็มใน evidence (ใช้ hash/นับ) |
| **Approval record** | append-only, hash-bound (§2.4), เขียนได้เฉพาะ flow ที่คนกด approve · agent ไม่มี write path · ผู้ตรวจ ≠ ผู้ทำ |
| **Audit / evidence** | เก็บที่ `bus/evidence/<date>/` — มี timestamp, what/who, `source_url`/`observed_at` ของ signal, ผล gate (pass/fail รายข้อ), exit code · "ตรวจไม่ได้ = ไม่ผ่าน" (fail-closed) |
| **Clean-room evidence** | sign-off §1.2 ต่อ contributor + PR provenance block + หลักฐานว่าไม่มี `sellbird` import/การ copy (grep/test) |

---

## 4. Red flags — ต้องให้ Owner ตัดสิน (ห้าม Legal ตัดสินเอง)

| # | เรื่อง | ทางเลือก / ข้อเสนอ |
|:-:|:--|:--|
| **R1** | **Taint:** ผู้ทำ `SELLBIRD-ANALYSIS-v0.1` และ `integrations/sellbird-thai/` เคยอ่านซอร์ส/ใช้ internals ของ Sellbird | Owner ยืนยันรายชื่อผู้ถูกกันออกจาก implementation (หรือให้ Legal ตัดสินรายคน) · อนุมัติให้เติมหมายเหตุ "non-implementation reference" ที่หัว analysis doc; Lead ของ AXIS Outreach ต้องเป็นคนไม่ tainted |
| **R2** | `integrations/sellbird-thai/` (AGPL) อยู่ใต้ repo MIT เดียวกัน | เก็บไว้ (internal, แยก package) หรือย้ายออก/แยก repo ก่อน AXIS Outreach เปิดตัว — **Owner ตัดสิน**; ห้าม copy `thai_rules.py` เข้า MIT |
| **R3** | `sales/README.md` ระบุ `suppressions.json` เป็น **tracked ✅ git** — มีอีเมล/โดเมน = ข้อมูลส่วนบุคคล | เปลี่ยนเป็น gitignored ก่อนมีข้อมูลจริง + ขอ Owner/counsel ยืนยันวิธีเก็บ suppression (minimal record) ที่ไม่ขัดสิทธิลบ |
| **R4** | **Source allowlist** สำหรับเก็บ contact (maps/directories/social) — ToS ของแหล่ง | Owner เซ็น allowlist ระดับแหล่ง + กติกาไม่ scrape หลัง login |
| **R5** | **การส่งจริง** (rule/ข้อความ marketing) | v0.1 คง **no-send**; จะเปิด send path ต้องมี human counsel ตรวจ PDPA/email marketing + approval flow ก่อน |
| **R6** | AXIS Outreach = core MIT หรือ commercial Domain Pack (ADR-043 D1) | Owner/CEO ตัดสินก่อนเริ่ม implement — ถ้าเป็น Domain Pack ต้องไม่ปนกับ MIT core (หลัก ADR-030) |

---

## 5. Legal ยังไม่เซ็นรับรองอะไร (must-have ก่อน sign-off)

1. **Human Thai counsel review** — PDPA bases + email marketing consent/opt-out + anti-spam (§2.6) · เอกสารนี้ไม่ใช่คำแนะนำทางกฎหมาย
2. **Clean-room sign-off ครบทุก contributor** (§1.2) + taint list ที่ Owner ยืนยัน (§4 R1)
3. **Schema บังคับ `source_url` + `observed_at`** ทุก contact/signal + test ที่ fail เมื่อขาด
4. **Suppression/DNC เป็น code gate + test** (ไม่ใช่แค่ prompt) — "ไม่มีไฟล์ ≠ ผ่าน"
5. **Proof of no-send / no auto-approve** — approval ผูก content hash, append-only, agent เขียนไม่ได้; ทดสอบ tamper
6. **หลักฐาน secrets/PII** — `privacy_guard.py` + secret scan ผ่าน, ไม่มี PII ที่ tracked (R3 ปิด)
7. **Proof of clean-room boundary** — ไม่มี `sellbird` import/ข้อความ/lists ใน AXIS Outreach; grep + test ยืนยัน
8. **Proof of privacy wording match** — test ว่าไม่มี telemetry/network call ใน default path; ถ้ามี provider call ต้องเปิดเผยตาม §2.7

---

*Legal (ตุลย์) — Phase 0 memo · ไม่ commit · ไม่ใช่คำแนะนำทางกฎหมาย · เอกสารนี้แตะเฉพาะ `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md`*
