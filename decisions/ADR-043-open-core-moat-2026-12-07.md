# ADR-043: Open-Core + Systemic Complexity — เส้นแบ่ง สิทธิ์ และนิยาม Memory

**วันที่:** 2026-12-07
**สถานะ:** **Accepted** — Owner อนุมัติทิศทางและข้อเสนอของ CEO (2026-12-07, L5)
**Maker:** CEO เทอโบ · **Checker:** Owner (L5)
**เกี่ยวกับ:** ADR-030 (open-core boundary ของ Content) · ADR-041 (1 MCP = 1 แผนก) · ADR-037 (C-Suite + AI-Native OS) · `rules/07-privacy.md` · [`docs/plans/STRATEGY-MOAT-v0.1.md`](../docs/plans/STRATEGY-MOAT-v0.1.md)

---

## บริบท

Owner เสนอทิศทางยกระดับ AXIS ให้ผ่านเกณฑ์ Inimitability และก้าวสู่ความได้เปรียบยั่งยืน
ด้วย 4 เสา: Open-Core · Data & Memory Lock-in · Ecosystem/Network Effect · Hyper-Localization

ADR-030 วางหลัก open-core ไว้แล้ว **เฉพาะ Content Creator MCP** (adapter เปิด / engine ปิด)
แต่ยังไม่มีบันทึกกลางว่า repo นี้ (MIT) กับแพ็กเสริมเชิงพาณิชย์แบ่งกันตรงไหน
และยังไม่มีการตัดสินว่าความจำขององค์กร (brain/) ควรเป็น "กำแพง" หรือ "คุณค่า"

## ข้อเท็จจริงที่ใช้ตัดสิน (2026-12-07)

| # | ข้อเท็จจริง | ที่มา |
|:-:|:--|:--|
| 1 | Repo หลักเป็น **MIT** | `pyproject.toml` `license = { text = "MIT" }` |
| 2 | Open-core เคยถูกอนุมัติแล้วเฉพาะ Content | ADR-030 (2026-11-02) |
| 3 | 10 แผนก operational, 13 registry modules, 22 profiles | `config/departments.json`, `config/module-registry.json` |
| 4 | Skills มี manifest (`skill.toml`) + registry กลาง | `skills/REGISTRY.md`, `skills/@axis/**` |
| 5 | มีบันไดรับรอง D1–D4 และ registry กลาง | `profiles/CERTIFICATION-REGISTRY.md` |
| 6 | ข้อมูลของผู้ใช้อยู่เครื่องผู้ใช้ (local-first) และมี privacy gate | `rules/07-privacy.md`, `README.md` |

## การตัดสินใจ

### D1 — เส้นแบ่ง Open-Core

| ส่วน | License | เหตุผล |
|:--|:--|:--|
| **Core**: Central Bus, org model (`config/departments.json`), rules, profiles, MCP adapters/tool contracts, skills framework, app shell | **เปิด — MIT (คงเดิม)** | funnel + ความน่าเชื่อถือ; protocol shell ลอกกันง่าย ไม่ใช่ moat |
| **Domain Packs**: ฐานความรู้เฉพาะทางที่ตรวจแล้ว (กฎหมายไทย, บัญชี/ภาษี, eval suites ที่ calibrate แล้ว, prompt/playbook ที่ผ่าน D3), Thai language/media quality pack | **ปิด — commercial** | ความรู้ + หลักฐานที่ผ่านด่าน คือสิ่งที่คัดลอกใน 1 สัปดาห์ไม่ได้ |
| **Runtime data ของลูกค้า**: brain, ADR, task/evidence, facts, settings | **ของผู้ใช้ 100%** | local-first + privacy; export ได้เสมอ (ดู D3) |

หลักการ: **เปิดให้กว้างเท่าที่ทำให้ moat แน่นขึ้น** ไม่ใช่เปิดเพราะอุดมการณ์
หรือปิดเพราะกลัว

### D2 — กติกาสิทธิ์ของ contribution (ตัดสินก่อนสร้าง marketplace)

| ชั้น | สิทธิ์ขาเข้า | เหตุผล |
|:--|:--|:--|
| Core (repo นี้) | **MIT + DCO** (Developer Certificate of Origin 1.1) ไม่มี CLA โอนลิขสิทธิ์ | ตรงกับ MIT ของ core และ community คุ้นเคย |
| Marketplace packs | ผู้สร้างถือลิขสิทธิ์, ให้ AXIS **non-exclusive commercial license** แบบมี revenue share (สัดส่วนเป็นข้อเสนอ v0.1 ใน strategy doc) | ถ้าใช้ MIT ขาเข้า จะปิด/ขายต่อไม่ได้ภายหลัง |

> **ห้ามรับ contribution ที่เข้าระบบปิดด้วยสิทธิ์ MIT แบบไม่มีเงื่อนไข** (บทเรียนเดียวกับ ADR-030: snapshot ที่แจกไปแล้วปิดคืนไม่ได้)

### D3 — นิยาม Memory: **Portable by design, compounding by value**

| เรื่อง | การตัดสิน |
|:--|:--|
| ข้อมูล | เป็นของผู้ใช้ ย้าย/export ได้เสมอ (ไม่กักข้อมูล) |
| Switching cost | มาจาก **value ที่สะสม**: context, SOP, ADR, skill ที่ tune แล้ว ทำให้ย้ายแล้ว "ต้องสอนใหม่" ไม่ใช่ "ย้ายไม่ได้" |
| ตัวชี้วัด | วัด "ความเก่งเฉพาะตัวที่สะสม" (time-to-context, ADR/SOP/skill ต่อเดือน) ไม่วัด "การกัก" |

เหตุผล: การกักข้อมูลขัดคำสัญญา local-first, privacy gate และการจัดซื้อขององค์กร
แต่ organic lock-in จากคุณค่าตรงกับที่ Owner ต้องการและยั่งยืนกว่า

### D4 — Pro Pack แรก

เริ่มจาก **Content/Media + Thai language quality** (มี D1–D4 ครบ + หลักฐานใน `central_bus/content/`)
ไม่เริ่มจาก Legal/CFO เพราะต้องมีพาร์ทเนอร์วิชาชีพผู้รับผิดชอบ (ทนาย/CPA) ก่อนขายเป็น Pro

### D5 — มาตรฐานที่ผลักดัน

ผลักดัน **AXIS Handoff/Org Protocol** (สัญญา handoff + 1 MCP = 1 แผนก + หลักฐาน D1–D4)
ไม่ใช่ MCP เอง ซึ่งเป็นมาตรฐานชุมชนที่เราใช้งาน ไม่ใช่เจ้าของ

## ผลที่ตามมา

- Must: strategy doc + moat metrics ก่อนเปิด marketplace
- Must: ก่อนแยก Pro pack ใด ๆ ต้องล้าง MIT header/metadata ใน commit แรก (กติกา ADR-030 §2)
- Must: export path ของ brain เป็นข้อกำหนดของ D4 ไม่ใช่ feature เสริม
- Should: เพิ่ม Pro pack ผ่าน packaging แยก (ไม่ปน repo เปิด)

## ทางเลือกที่ถูกพิจารณา

| ทาง | ผล |
|:--|:--|
| ปิด core ทั้งหมด | ตัด funnel และ communauté; ขัด MIT ที่ประกาศแล้ว |
| เปิดทุกอย่างรวม domain packs | ไม่มีรายได้เลี้ยงระบบ; ADR-030 ขัด |
| Memory แบบกักข้อมูล (เต็มรูปแบบ) | ขัด local-first/privacy; procurement องค์กรปฏิเสธ | 
| Memory แบบ portable-compounding (**เลือก**) | trust สูง + switching cost จากคุณค่า |
