# 2027 Freeze Memo — Phase 0: Freeze & Truth Audit

> **วันที่:** 2027-01-01 · **ผู้ทำ (Maker):** Product Head (`@product-produck`) · **คำสั่ง:** CEO ตามการอนุมัติของ Owner 2027-01-01
> **สถานะเอกสาร:** ฉบับร่างสำหรับ Freeze — **ไม่ใช่** การประกาศว่า Rung 1 E1, App D3/D4 หรือ Phase 5 E1 ผ่านเกณฑ์ใด ๆ
> **แหล่งทิศทาง:** `docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md` §7 (Must-Have) และ `docs/STATUS.md` (ข้อเท็จจริงปัจจุบัน — มี drift ตาม §5.4 ของเอกสารฉบับนี้)

> ⚠️ **แยก E1 สองตัวให้ชัดตลอดทั้งเอกสาร (ห้ามปะปน):**
>
> | รหัส | คืออะไร | ตัดสินด้วยอะไร | สถานะ ณ 2027-01-01 |
> |:--|:--|:--|:--|
> | **Rung 1 E1** | คนภายนอกติดตั้งเองบนเครื่องตัวเอง ได้ไฟล์จริง | มนุษย์ชั้น A ผ่าน M1–M6 บน **App path** (`docs/rung1/E1-OUTSIDER-CRITERIA.md` §5) | **ยังไม่ผ่าน — ยังไม่มีมนุษย์ภายนอกทดสอบ** |
> | **Phase 5 E1** | Exit criterion ข้อแรกของ Phase 5 production loop: baseline artifact 7 วัน (`baseline-7d-{start}--{end}.{json,md}` + SHA256SUMS) | Maker SRE ≠ Checker CTO + CEO accept (แผน Phase 5 v0.2 §11) | **ยังไม่มี artifact — ยังไม่ผ่าน** |
>
> การผ่านตัวหนึ่ง **ไม่ทำให้** อีกตัวหนึ่งผ่าน และห้ามอ้างชื่อ "E1" โดยไม่ระบุว่าเป็นตัวไหน

---

## 1. ขอบเขต Freeze = PRD §7 Must-Have (10 ข้อ)

Freeze ของต้นปี 2027 คือ **หยุดการขยายขอบเขต** และพิสูจน์ว่า Must-Have 10 ข้อของ PRD §7 ทำได้จริงบน wheel ที่เผยแพร่:

1. แอปเว็บ local แบบผู้ใช้คนเดียว: CEO chat อย่างง่าย, หน้าจอ modules, ประวัติ tasks, ตั้งค่า provider
2. Local runtime ที่ register / enable / disable / connect / disconnect / health-check MCP modules ได้
3. Module registry ที่บันทึก module ID, ชื่อ, เวอร์ชัน, transport/entry point, capabilities, dependencies, permissions ที่ประกาศ และสถานะ
4. Model/provider adapter ที่ผู้ใช้ตั้งค่าเอง 1 ตัว ด้วย credential ของผู้ใช้เอง — **ไม่มี silent fallback** ไป provider/model อื่น
5. ความสามารถด้านองค์กร/routing ของ Core MCP ใช้ได้ใน CEO app โดย **ไม่ทำให้ department MCP แบบ standalone ต้องพึ่ง Core MCP**
6. Content Creator เป็นโมดูลแผนกแรกที่ integrate (ใช้ department MCP pilot เดิมเป็นจุดเริ่ม)
7. Tracked task path แบบ end-to-end เส้นเดียว: brief → CEO เลือก Content Creator → สร้าง task record → แอปเรียก department MCP ที่ enable อยู่ → task ถึงสถานะ terminal พร้อม artifact references หรือ error ที่ชัด
8. สถานะ "unavailable" ที่มองเห็นได้ เมื่อ Content Creator ถูก disable/disconnect พร้อมคำแนะนำให้ enable/ซ่อม
9. เส้นทาง standalone: ต่อ Content Creator ตรงกับ external MCP client อย่างน้อย 1 ตัว โดยไม่ผ่าน Core MCP
10. Beta feedback controls: telemetry ปิดเป็นค่าเริ่มต้น, แชร์ diagnostic ได้เฉพาะแบบ opt-in, ไม่ upload prompts/artifacts เป็นค่าเริ่มต้น

**นอกเหนือ 10 ข้อนี้ = ไม่ใช่ Freeze scope** (ดูรายการตัดใน §2) งานระหว่าง freeze = พิสูจน์/แก้เอกสาร/ทดสอบกับคนนอกเท่านั้น ไม่ใช่เพิ่มฟีเจอร์

Should-Have ใน PRD §7 (catalog พร้อมป้าย free/premium โดยไม่มี billing enforcement, cancellation/retry ที่ปลอดภัย, local export) **ถือเป็น backlog หลัง Beta** — ไม่ดึงเข้า Freeze เว้นแต่ CEO สั่งเป็นลายลักษณ์อักษร

## 2. รายการที่ตัดออกจาก Freeze อย่างชัดเจน

| รายการตัด | เหตุผล / อ้างอิง | กลับเข้าแผนเมื่อ |
|:--|:--|:--|
| Hosted / multi-user SaaS | PRD §7 Out of Scope; §6.1/§11 Phase 6 | หลัง Closed Beta มีหลักฐาน (`PRD §11` Phase 6) |
| Billing, subscriptions, payment processing, usage billing | PRD §7 Out of Scope (MVP ไม่มี billing enforcement) | Phase 6 + validation แยกต่างหาก |
| Public marketplace / ติดตั้ง MCP จากแหล่งไม่น่าเชื่อถือ | PRD §7 Out of Scope: ห้าม general dynamic plugin จาก untrusted commands | หลัง Beta, ต้องมี curated/trusted model (§9) |
| Concat render (`render_campaign_with_concat`) | **ยังไม่เคยรัน render บนเครื่องนี้เลย** (`docs/STATUS.md` §4) — handshake ผ่าน ≠ render ผ่าน | ต้องมี render proof จริง + checker แยก ก่อนอ้างใช้ได้ |
| Degraded publish | **NO-GO** — รอ D1 waiver ของ Architect + real degraded render บน throwaway campaign (`docs/STATUS.md` §4) | มี waiver + หลักฐานrender + gate ไม่ปลอมเป็น clean pass |
| ทุกแผนก / specialist ทุกตัว | PRD §7 Out of Scope: MVP พิสูจน์ workflow เดียวที่ bounded | Phase 5 (Product Expansion) เลือกจาก Beta evidence |
| Full autonomous worker pool / หัวหน้า LLM แยกทุกแผนก | PRD §7 + MVP Execution Boundary: tool call ≠ autonomous department-head session | หลัง First Beta |
| เปลี่ยน/เขียน Central Bus ใหม่ | PRD §7 Out of Scope: reuse ก่อนหลังประเมิน task contract | มี ADR แยกเท่านั้น |
| Core MCP เป็น server-side proxy ทุกแผนก | PRD §7 Out of Scope | — |
| สร้างภาพ/วิดีโอจริงจากในแอป (Rung 1) | `OUTSIDER-KIT.md` §10: ยังไม่เปิดใน Rung 1 | Rung ถัดไป พร้อมหลักฐานแยก |

**กฎ freeze:** งานใหม่ที่ไม่อยู่ใน §1 ต้องมี ADR/คำสั่ง CEO ที่ระบุว่า "ออกจาก freeze" เป็นลายลักษณ์อักษร พร้อมระบุว่าจะเลื่อนอะไรออกไปแทน — ห้ามเพิ่มเงียบ ๆ

## 3. ข้อจำกัดที่ต้องบอกผู้ใช้ (ห้ามซ่อน H้ามแต่งเติม)

ต้องปรากฏใน `OUTSIDER-KIT.md` และทุกข้อความเชิญชวน Closed Beta โดยไม่ตัดทอน:

1. **Local-first ผู้ใช้คนเดียวเท่านั้น** — ไม่มี cloud, ไม่มีผู้ใช้หลายคน/ทีม (`OUTSIDER-KIT.md` §10)
2. **พิสูจน์กับ provider จริงเพียง 1 ราย** (`maxplus.ai / deepseek-v4-flash`) — provider อื่นยังไม่ทดสอบ (F12)
3. **Gateway ที่มีเฉพาะ `/responses` ใช้ไม่ได้** — แอปเรียก `/chat/completions` เท่านั้น (F11)
4. **Evidence bundle ไม่ผูก commit** — ติดตั้งแบบ wheel แล้วขึ้น `commit: unknown` (F10 ยังไม่แก้) และ evidence bundle ยัง unsigned
5. **ชื่อรุ่นพิมพ์เองนอกตารางราคา → ต้นทุนแสดง `unknown`** (F08) — พฤติกรรมนี้ตั้งใจ ไม่เดาราคา แต่ผู้ใช้ต้องรู้ก่อนรัน
6. **OpenCode path ยังไม่ได้ทดสอบบนเครื่องคนนอก** — เป็น explorer track เชิงคุณภาพ ไม่นับปิด E1 (`E1-OUTSIDER-CRITERIA.md` §9)
7. **App เป็น pre-alpha** — ข้อจำกัดจริงตาม `FINDINGS-2026-12-04.md` ต้องแนบไปกับ kit
8. **ไม่มีการรับประกันผลของโมเดล** — ไม่ใช่คำแนะนำกฎหมาย/แพทย์/การเงิน; ห้ามใช้คำว่า audited / bank / insured สำหรับ Rung 1
9. **ค่า API key ผู้ใช้จ่ายเอง** กับ provider ของเขา — SoloCorp ไม่เรียกเก็บเงินใน Rung 1 และไม่มีเซิร์ฟเวอร์เก็บข้อมูลของเขา
10. **ถอนแอปขณะรัน** อาจค้างถือ port `8766` (F04 แก้ guard ใน wheel v0.1.1 แล้ว แต่ยังควร Ctrl+C ก่อนถอน)

## 4. เกณฑ์ E1 (Rung 1) M1–M6 และ Go/No-Go สำหรับ Closed Beta

### 4.1 Rung 1 E1 — เกณฑ์ตัดสิน (`E1-OUTSIDER-CRITERIA.md` §5, §7)

**ปิด E1 ได้เมื่อ: มนุษย์ชั้น A (ไม่ใช่ dev, ไม่เคยเห็น AXIS, เครื่อง+key ของตัวเอง, ไม่ได้รับความช่วยเหลือเกินเพดาน) ผ่าน M1–M6 ครบทั้ง 6 ข้อบน App path**

| # | ตัวชี้วัด | เกณฑ์ผ่าน |
|:-:|:--|:--|
| M1 | เวลาถึงไฟล์แรก | < 30 นาที |
| M2 | จำนวนครั้งที่ถามทีม AXIS | ≤ 1 ครั้ง (ถาม AI ผู้ช่วยส่วนตัวของเขาเองไม่นับ — §9 Q3) |
| M3 | ได้ไฟล์ `.md` จริงและเปิดอ่านได้ | ใช่ |
| M4 | ใช้ key ของตัวเอง (ขั้น AI turn ของ kit) | ผ่าน |
| M5 | เห็นต้นทุนก่อนรัน | เห็นตัวเลข หรือ `unknown` ที่อธิบายได้ |
| M6 | `verify.sh` exit 0 | ใช่ |

เงื่อนไขตกสิทธิ์ D1–D6 (Owner / เคยใช้ AXIS / อ่านเอกสารภายใน / รับคำบอกขั้นตอน / เป็น AI ของเรา / collaborator) = รอบนั้นไม่นับ ชั้น B (dev) ผ่าน = `E1 partial` เท่านั้น ห้ามเขียนว่าผ่าน

### 4.2 Go / No-Go — Closed Beta (คนกลุ่มเล็กได้รับเชิญ นี้ไม่ใช่ Public Launch)

| ประตู | เกณฑ์ GO (ทุกข้อต้องจริง มีหลักฐาน) | NO-GO ทันทีถ้า… |
|:--|:--|:--|
| G-B1 ขอบเขต | §1 Must-Have ทั้ง 10 ข้อมีหลักฐานบน wheel ตัวที่จะแจก (ไม่ใช่บนโค้ดในเครื่องทีม) | อ้างหลักฐานจากโค้ดที่ยังไม่ลง wheel |
| G-B2 ตัวติดตั้ง | ดาวน์โหลด wheel + `SHA256SUMS` จาก Release ได้, `sha256sum` ตรง, **build commit พิสูจน์ได้** (ดู §5.2 — ปัจจุบันยังพิสูจน์จากไฟล์จริงใน repo ไม่ได้) | ไม่มีไฟล์ wheel ให้ตรวจ หรือ sha ไม่ตรงเอกสาร |
| G-B3 คนใช้งานจริง | **Rung 1 E1 ผ่าน** ตาม §4.1 โดย checker เป็นผู้บันทึก M1–M6 (Maker≠Checker, §6) | ใช้ Owner/dev/AI ของทีมแทนคนนอก, หรือ M2 ≥ 2 |
| G-B4 ข้อจำกัด | §3 ปรากฏครบใน kit + ข้อความเชิญ (Legal ตรวจคำอ้างแล้ว) | โฆษณาเกินหลักฐาน เช่น "รองรับทุก provider", "ผ่าน certification" ทั้งที่ยังไม่ผ่าน |
| G-B5 ความปลอดภัย/ข้อมูล | telemetry ปิดเป็นค่าเริ่มต้น, ไม่ upload prompt/artifact โดยไม่ opt-in, key ไม่อยู่ใน artifact (PRD §9) | พบ key/secret ในหลักฐานที่แจก |
| G-B6 วัดผล Beta ได้ | บันทึก cohort แรกได้ตาม PRD §12 (เป้าเริ่มต้น: ≥80% ของผู้รับเชิญต่อโมดูลแรกสำเร็จ, ≥70% ของผู้ที่ต่อได้จบ 1 งาน Content — เป็นเป้า cohort ไม่ใช่คำรับประกันสาธารณะ) | ไม่มีวิธีรู้ว่าใครติดตรงไหน |

**ไม่ใช่ประตูของ Closed Beta:** Phase 5 E1 (baseline 7 วัน) เป็นประตูเปิด *production loop* ไม่ใช่ประตูแจก Closed Beta — แต่ห้ามใช้สถานะของตัวหนึ่งมาอ้างอีกตัว (ดูคำเตือนหัวเอกสาร) และห้ามเปิด production loop/ติดตั้ง evaluator (`*/5 evaluate`) ก่อน Phase 5 E1–E4 ครบตาม `docs/STATUS.md` §4

## 5. ผล Truth Audit สด (2027-01-01) พร้อมหลักฐาน

> วิธีตรวจ: อ่านอย่างเดียว (`git status`/`git diff`/`ls`/`find`/`sha256sum`/`cat`) ยกเว้น `report-doc-counts.py` ที่รันตามคำสั่ง ไม่มี clean/overwrite/commit ในรอบนี้

### 5.1 Repo state ก่อนแก้ไฟล์

| รายการ | ผลจริง |
|:--|:--|
| Branch ปัจจุบัน | `feat/file-bridge` (`git branch --show-current` exit 0) |
| HEAD | `057ee009b3787c774efa5cdeb72860d4c4c6dbf8` — `cert: D3 eval (30/30 pass) + D4 runbook for File Bridge feature` (2026-12-28 05:56 +0700) |
| Dirty (ไม่แตะต้อง) | `M rules/01-receive.md` (+6 บรรทัด project isolation, `git diff --stat` exit 0) และไฟล์ untracked หลายรายการใน `app/`, `bus/media/`, `central_bus/content/`, `docs/plans/`, `docs/prds/PRD-GINVA-*`, `docs/rung1/` (FEEDBACK-TRACKER ฯลฯ), `solocorp_app/src/`, `sop/SOP-08-*`, `config/provider.json` — **บันทึกไว้เฉย ๆ ไม่ clean ไม่ overwrite** |
| ไฟล์นี้มีอยู่ก่อนไหม | `ls docs/rung1/2027-FREEZE-MEMO.md` → No such file or directory, **exit 2** → สร้างใหม่ได้ ไม่ทับใคร |

คำเตือนขอบเขตงาน: tree มีไฟล์ของงานอื่น (รวมงาน GINVA ที่ควรอยู่คนละ repo ตาม SOP-08) ปนอยู่ — Freeze นี้ไม่ย้าย/ไม่ลบ/ไม่ commit ไฟล์เหล่านั้น การตัดสินเรื่อง project isolation เป็นงาน CEO+CTO แยกต่างหาก

### 5.2 Wheel ปัจจุบัน — พิสูจน์จากไฟล์จริงไม่ได้ (มีแต่เอกสารอ้าง)

| คำถาม | ผลตรวจ |
|:--|:--|
| มีไฟล์ `.whl` ใน repo ไหม | `find . -name "*.whl" -not -path "./.venv/*"` → **ว่างเปล่า, exit 0** (ไม่มีไฟล์ให้ `sha256sum`) |
| เอกสารอ้างอะไร | `OUTSIDER-KIT.md:7` อ้าง `solocorp-0.1.1-py3-none-any.whl` (tag `v0.1.1-rung1`, sha256 `ed213f9fecd42fc1e06ee8f1f2a3a9152ad671793ac7bc5041775a639b30a106`) |
| Tag ชี้ commit ใด | `git rev-parse v0.1.1-rung1^{commit}` = `6a741951643a1ab9c814e6fcd5e4916395d350f6` ("Merge pull request #258 …/release/rung1-v0.1.1", 2026-12-20 15:54 +0700) |
| `FINDINGS` อ้าง build จาก commit ใด | `FINDINGS-2026-12-04.md:6` อ้างว่า build จาก `main` `f2681c2` — ตรวจแล้ว `f2681c2` เป็น ancestor ของ tag commit (ไม่ใช่ commit เดียวกับปลาย tag) |
| **สรุปที่ซื่อสัตย์** | **ยังพิสูจน์ไม่ได้จากไฟล์จริง** ว่า sha256 ในเอกสารตรงกับ asset จริงใน Release และ build commit ที่แท้จริงคือ `6a741951` หรือ `f2681c2` — ต้องให้ Checker ดาวน์โหลด asset จาก Release + `SHA256SUMS` มา `sha256sum` ซ้ำ (Day 1–2, §7) ห้ามคัดลอก sha จากเอกสารเป็นหลักฐาน |

### 5.3 Baseline artifact หลัง 2026-12-28 — ไม่มี

| รายการตรวจ | ผล (path / exit code) |
|:--|:--|
| Artifact เดิม `baseline-7d-2026-12-21--2026-12-27.*` | `ls bus/evidence/sdlc-loop/phase5/baseline-7d-2026-12-21--2026-12-27.*` → No such file, **exit 2** |
| Artifact หลัง restart `baseline-7d-2026-12-24--2026-12-30.*` (Option A, pin v2) | `ls …` → No such file, **exit 2**; `find bus -name "baseline-7d*"` → ว่าง, exit 0 |
| Pin ปัจจุบัน | `bus/evidence/2026-12-23/phase5-b0-12-day1-pin-v2.json` sha256 `65d1cd0958af535ff70875edfa20d031e095ba3a0533850f91cdace6041958ab` (คำนวณสด) — window `2026-12-24T00:00Z → 2026-12-31T00:00Z`, runtime_commit `0789fa6…`, branch `work/phase5-baseline-v2` |
| Head drift ใน window ใหม่ | samples `repo.head_sha`: 2026-12-24 มี `0789fa6`×33 แต่ `a128e41`×255; 25–27 มี head เปลี่ยนทุกวัน; **HEAD ปัจจุบัน `057ee009` (branch `feat/file-bridge`) ≠ pin `0789fa6`** → เข้าเกณฑ์ §10.2 restart-trigger เหมือนรอบแรก (2026-12-23 finding: baseline-report exit 1 `repo_head_sha_mismatch_pin`) |
| Coverage วันครึ่งหลัง window | samples **ไม่มี** `2026-12-29/30.jsonl` (ls exit 2); daily aggregate **ไม่มี** 27/28/29/30; `bus/monitor/daily/2026-12-31.json` coverage **0.0%** (samples 0/288, generated 2027-01-01T05:31:50Z) |
| Config เทียบ pin v2 | `config/sdlc-loop.json` และ `config/ops-monitor.json` sha256 **ตรง pin v2** (`e6f916c9…` / `b1148026…`) — จุดเดียวที่ยังตรง |
| **สรุป** | **ไม่มี Phase 5 E1 artifact หลัง 2026-12-28 และ window 24–30 ดู compromised ทั้ง head-drift และ coverage หาย** — verdict งดใช้/restart เป็นของ Architect/CTO+SRE+CEO เดิม (ห้ามแก้ pin ย้อนหลังให้ "ผ่าน") เอกสารนี้ **ไม่รัน** `baseline-report.py` เพื่อสร้าง artifact ในรอบ Truth Audit |

### 5.4 ตัวเลขสดและ PRD drift (§13 เทียบ `docs/STATUS.md`)

รันจริง: `source .venv/bin/activate && export PYTHONPATH=. && python3 scripts/report-doc-counts.py` → **exit 0**

```
profiles 23 · skills 34 · agent files 95 · config agents 24 · primary agents 3
mcp servers 14 (12 enabled, 2 disabled: outreach, stealth-browser) · commands 13
```

| จุด drift | PRD §13 (2026-11-29) | `docs/STATUS.md` (snapshot 2026-12-20) / ความจริงวันนี้ |
|:--|:--|:--|
| Real Content E2E | "Still pending: real end-to-end run" | §1 ระบุ **Verified (1 vendor)** `task-aa841b18c04a` — ไฟล์หลักฐาน `bus/evidence/2026-12-04/real-vendor-e2e/EVIDENCE.md` **มีอยู่จริง** (ls exit 0) → §13 เก่าเกินจริง (ทิศดี) ต้อง sync |
| Snapshot/branch | ไม่ระบุ branch | STATUS อ้าง `work/phase5-baseline-v2 @ 1582897/ccb81e1` — วันนี้อยู่ `feat/file-bridge @ 057ee009` → snapshot เก่า |
| Baseline window | ไม่กล่าวถึง | STATUS §4/§7 ยังเล่า window เดิม 21→28 ธ.ค. — ถูกแทนด้วย restart Option A (24→31 ธ.ค., pin v2) ตั้งแต่ 2026-12-23 และ window นั้นก็มี drift ตาม §5.3 → STATUS ยังไม่ sync |
| ตัวเลข inventory | — | STATUS §2 ตรงกับสคริปต์วันนี้ (23/34/95/14-12enabled) แต่ §7 ที่ "re-verified" บอก profiles 22, mcp 13 (11 enabled) — **ขัดกันเองในไฟล์เดียว** ใช้ตัวเลขจากสคริปต์สดเท่านั้น |
| ขอบเขตที่โตเกิน Must-Have | §7 Must-Have 10 ข้อ | STATUS §1b อ้าง OpenCode integration "8 phases complete" และ mobile/UI redesign — เป็นงานจริง แต่อยู่**นอก** Freeze scope ฉบับนี้ ห้ามนับเป็น Must-Have ผ่านแล้ว |

**ข้อสรุป drift:** PRD §13 และ STATUS ต่างไม่ได้ "ผิดทั้งหมด" — STATUS ใหม่กว่าและถูกทางเรื่อง E2E จริง 1 vendor แต่ทั้งคู่ตามหลังเหตุการณ์ 23–28 ธ.ค. (restart baseline, File Bridge, branch เปลี่ยน) §5 นี้จึงใช้แทน snapshot ชั่วคราวจนกว่า CTO จะ sync เอกสาร (Day 2–3)

## 6. ผู้ทำ vs ผู้ตรวจ (Maker ≠ Checker)

| ชิ้นงานที่ต้องตัดสิน | Maker (ผู้ทำ) | Checker (ผู้ตรวจ ต้อง ≠ Maker) | ผู้รับ verdict |
|:--|:--|:--|:--|
| Freeze Memo ฉบับนี้ + ขอบเขต §1–§4 | Product Head | CTO (ตรวจขอบเขต/ตัวเลข §5 ซ้ำ) | CEO |
| Wheel + build provenance | CTO/Engineering (ผู้ build/release) | Reality Checker หรือ QA อิสระ: ดาวน์โหลด Release ใหม่ → `sha256sum` → เทียบ `SHA256SUMS` + commit | CEO |
| **Rung 1 E1 (M1–M6)** | Product/CMO เป็นผู้ *จัดรอบ* (ส่ง kit อย่างเดียว ห้ามสอนขั้นตอน) | ผู้บันทึกฟอร์ม M1–M6 ที่ไม่ใช่ผู้สอน + คนชั้น A เองเป็นผู้ให้หลักฐาน; CEO ตรวจ D1–D6 ก่อนนับ | CEO (ปิด E1) — Product **ห้ามตัดสินเอง** |
| **App D3** (≥20 งาน: คาด/จริง/root cause) | CTO/App team | Reality Checker / `pipeline-auditor` คนละคนกับผู้ทำ app path | CEO → ลง `profiles/CERTIFICATION-REGISTRY.md` |
| **App D4** (คนอื่นทำตาม runbook ได้ผลเดิม) | CTO/App team | มนุษย์/agent อิสระรัน runbook เอง | CEO |
| **Phase 5 E1 baseline** | SRE (maker) | CTO (checker) ตามแผน v0.2 | CEO accept; เปิด production loop ต้อง Owner+CEO (E4) |

หมายเหตุกันสับสน: `product-produck` ผ่าน D1–D3 ของ**แผนก Product** ใน certification registry ≠ App shell D3 และ ≠ Rung 1 E1 — ห้ามอ้างแทนกัน สถานะ App shell D3/D4 และ Rung 1 E1 ณ วันนี้คือ **Not passed** (`docs/STATUS.md` §1, §3)

## 7. Next Actions รายวัน Day 1–14 (เริ่ม 2027-01-01)

เจ้าของงาน (Owner) หมายถึงผู้รับผิดชอบให้เสร็จในวันนั้น — ทุกขั้นจบด้วยหลักฐานที่ตรวจซ้ำได้ ไม่ใช่ checkbox ลอย ๆ

| วัน | งาน | เจ้าของ → ส่งต่อ | Acceptance ที่ตรวจได้ |
|:--|:--|:--|:--|
| Day 1 · 2027-01-01 | Freeze ประกาศขอบเขตนี้; ส่ง memo ให้ CEO/CTO ตรวจตัวเลข §5 | Product → CTO, CEO | Memo ฉบับนี้อยู่บน disk + CTO ติ๊ก/แก้ตัวเลขผิดพร้อมหลักฐานของตัวเอง |
| Day 2 · 2027-01-02 | พิสูจน์ wheel: Checker ดาวน์โหลด Release asset + SHA256SUMS → `sha256sum` | CTO (Maker=release) → Reality Checker | มีไฟล์ wheel จริงบนเครื่องตรวจ + sha ตรง/ไม่ตรงระบุชัด + build commit สรุปจบ (`6a741951` หรือ `f2681c2`) |
| Day 3 · 2027-01-03 | Verdict baseline window 24–30: head-drift + coverage หาย → restart หรือปิด track? | Architect/CTO + SRE → CEO | เอกสาร verdict ระบุ window ใหม่หรือยุบ track, ห้ามแก้ pin ย้อนหลัง; CEO เคาะ |
| Day 4 · 2027-01-04 | Sync `docs/STATUS.md` + เสนอแก้ PRD §13 (ร่างให้ CEO อนุมัติ ไม่แก้เงียบ) | CTO → Product/CEO | STATUS snapshot ตรง HEAD จริง, ตัวเลขตรง `report-doc-counts.py` exit 0 ล่าสุด |
| Day 5 · 2027-01-05 | ตรวจคำอ้าง/ข้อจำกัด §3 ใน kit + ข้อความเชิญ Beta (ห้าม audited/bank/insured, ห้ามเคลม provider เกินทดสอบ) | Legal → CMO | Legal ลงนามตรวจแล้วหรือมีรายการแก้ที่ปิดแล้วทุกข้อ |
| Day 6 · 2027-01-06 | ชี้แจงต้นทุน: ผู้ใช้จ่ายค่า key เอง, ไม่มี billing ของ SoloCorp ใน Rung 1, ห้ามตั้งค่าราคา/แพ็กเกจในสื่อเชิญ | CFO → CMO/Product | ข้อความต้นทุนใน kit ตรง `cost.py` พฤติกรรม `unknown` ไม่เดา |
| Day 7 · 2027-01-07 | คัดผู้ทดลองชั้น A ตาม D1–D6 + เตรียม kit 3 ไฟล์ (OUTSIDER-KIT + AGENT-BRIEF + FEEDBACK-FORM, ไม่มี QUICKSTART/repo) | CMO → Product | มีรายชื่อ/นามแฝง + ผลคัดกรอง D1–D6 เป็นลายลักษณ์อักษร 1 คนหลัก (+สำรอง) |
| Day 8 · 2027-01-08 | ส่ง kit อย่างเดียว — ห้ามสอนขั้นตอน/อยู่ดูแบบพูด (OWNER-WALKTHROUGH ไม่ส่ง) | CMO | บันทึกเวลาส่ง + ช่องทาง + ยืนยันไม่สอน; เริ่มจับเวลา M1 |
| Day 9 · 2027-01-09 | วันรันทดสอบ (เผื่อเลื่อนจาก Day 8 ได้ 1 วันโดยบันทึกเหตุ) — ผู้ทดลองทำเองบนเครื่องเขา | คนชั้น A → Checker บันทึก | ได้ฟอร์ม/หลักฐาน M1–M6 หรือติดตรงไหน+error ครบ; M2 นับตามเกณฑ์ |
| Day 10 · 2027-01-10 | Checker สรุป M1–M6 แยก App path / OpenCode explorer track (ถ้าใช้ทั้งคู่แยกบันทึก) | Checker อิสระ → CEO | ตาราง M1–M6 มีหลักฐานทุกแถว; CEO ประกาศ E1 pass/partial/fail แยก Rung 1 E1 ชัด |
| Day 11 · 2027-01-11 | ถ้า fail: แก้เอกสาร/kit เฉพาะจุดที่ติด (ห้ามแก้โค้ดฟีเจอร์นอก freeze โดยไม่มี ADR) แล้วหาคนชั้น A ใหม่ | Product + CTO → CMO | Finding ทุกข้อมี root cause; คนเดิมห้ามเป็นตัวตัดสินรอบแก้ |
| Day 12 · 2027-01-12 | App D3: ตาราง ≥20 งานโดย Maker CTO/App, Checker อิสระตรวจ (ไม่ cherry-pick) | CTO → Reality Checker | ตาราง ≥20 แถว คาด/จริง/root cause + exit codes; verdict ≠ ผู้ทำติ๊กเอง |
| Day 13 · 2027-01-13 | ประชุม Go/No-Go Closed Beta ตาม §4.2 (G-B1–G-B6) | CEO (ตัดสิน) ทุกแผนกรายงาน | มติ Go/No-Go เป็นลายลักษณ์อักษรพร้อมเหตุผลอ้างหลักฐานแต่ละประตู |
| Day 14 · 2027-01-14 | ปิด Phase 0: สรุปส่ง Owner ผ่าน CEO — อะไร freeze, อะไรยังไม่ผ่าน, cohort แรกเชิญใครถ้า GO | Product → CEO → Owner | สรุป 1 หน้า: Rung 1 E1=?, App D3=?, Phase 5 E1=?, Go/No-Go=? (แยกกัน) + backlog หลัง Beta |

**งานส่งต่อหลัก:**
- **Architect/CTO:** Day 2 wheel provenance, Day 3 baseline verdict, Day 4 doc sync, Day 12 App D3 (Maker) — Acceptance: หลักฐานไฟล์+sha+exit code ทุกชิ้น ส่ง Checker คนละคน
- **CMO:** Day 7–9 หาคนชั้น A + ส่ง kit โดยไม่สอน, ข้อความเชิญไม่เกิน §3 — Acceptance: บันทึก D1–D6 + เวลาเริ่ม M1
- **Legal:** Day 5 ตรวจคำอ้าง/ข้อจำกัด — Acceptance: ลงนามหรือรายการแก้ปิดครบ
- **CFO:** Day 6 ยืนยันกรอบต้นทุนไม่มี billing Rung 1 — Acceptance: ข้อความ kit ตรงพฤติกรรมจริง

---
*Product Head (`@product-produck`) · 2027-01-01 · Phase 0 Freeze & Truth Audit — เอกสารนี้ไม่ประกาศ E1/D3/D4 ผ่าน และไม่มีตัวเลขที่แต่งขึ้น ทุกตัวเลขใน §5 มาจากคำสั่งที่รันสดตามที่ระบุ*
