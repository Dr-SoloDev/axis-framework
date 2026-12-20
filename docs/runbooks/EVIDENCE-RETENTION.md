# Evidence Retention (90 วัน + แจ้งเตือน 7 วัน / 1 วัน)

> **Policy source:** Owner decision 2026-12-08 — `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §11 Q12 (และ §9.3) · Owner L5 2026-12-15: Q12a/e · CEO L4 2026-12-15: Q12b/c/d
> **Tool:** `scripts/evidence-retention.py` — implement 2026-12-15 (report-only)
> **Status:** ✅ report-only tool + waivers (Q12c) + daily loop (Q12d) implemented 2026-12-15 · Owner (L5) 2026-12-15: Q12a/e ✅ · CEO 2026-12-15: Q12b/c/d ✅ · **ยังไม่มีการลบจริง**

## 1. นโยบาย (Q12)

- เก็บหลักฐานใต้ `bus/evidence/` **90 วัน** นับจากวันที่ของหลักฐาน
- **Phase 5.1 (M8 — B0 mandatory):** default report roots = **`bus/evidence/` + `bus/monitor/`** (samples/alerts/daily/heartbeats 90 วัน, แจ้งเตือน 7 วัน/1 วัน, report-only, ห้ามลบเงียบ) — `bus/evidence/incidents/` และ `bus/evidence/sdlc-loop/phase5/` อยู่ใต้ `bus/evidence/` แล้ว
- ก่อนถึงกำหนด **แจ้งเตือนล่วงหน้า 7 วัน และ 1 วัน** พร้อม **จำนวนไฟล์/ขนาด** และให้เลือก "เก็บต่อ" หรือ "ลบ"
- **ห้ามลบเงียบ ๆ** — ไม่มี delete โดยไม่มี explicit confirmation
- **การเข้าถึง/ลบ (Q12a/e — Owner L5 2026-12-15):** open-read ใน repo · write append-only ผ่าน tooling · delete ต้องอนุมัติเป็น batch จาก Owner

## 2. วิธีใช้ (report-only)

```bash
# รายงานสรุป (text) — default roots: bus/evidence + bus/monitor (Phase 5.1 M8)
python3 scripts/evidence-retention.py

# JSON สำหรับ audit/automation (ตรวจซ้ำได้ด้วย --as-of)
python3 scripts/evidence-retention.py --format json --as-of 2026-12-15

# ชี้ root อื่น (เช่น test dir)
python3 scripts/evidence-retention.py --root /tmp/opencode/evidence-sample --format json
```

Exit code: `0` = สร้างรายงานสำเร็จ · `2` = usage error / root ไม่มีจริง / `--as-of` ผิดรูปแบบ / **waiver malformed (fail-closed)**

## 3. กติกาการคำนวณอายุ

ลำดับการหา timestamp ของแต่ละไฟล์ (`timestamp_source` ในรายงาน):

1. **`path-date`** — โฟลเดอร์ `YYYY-MM-DD` ใน path (เช่น `bus/evidence/2026-11-02/...`) → midnight UTC ของวันนั้น
2. **`json-timestamp`** — top-level key ใน JSON (`timestamp`, `created_at`, `date`, `ts`, `time`, `created`, `updated_at`) หรือบรรทัดแรกของ JSONL
3. **`mtime`** — file modification time (fallback; หลัง git checkout อาจเป็นเวลาที่ checkout) → bucket **`unknown-date`** — **ห้ามเป็น delete candidate** (Q12d)

bucket:
| bucket | ความหมาย |
|:--|:--|
| `expired` | `expires_at <= as_of` (อายุ >= 90 วัน) — candidate สำหรับลบ (ยังไม่ลบ) |
| `warn_1d` | เหลือเวลา <= 1 วัน |
| `warn_7d` | เหลือเวลา > 1 วัน และ <= 7 วัน |
| `waived` | expired แต่ถูก cover โดย waiver ที่ยังไม่หมดอายุ (Q12c) |
| `unknown-date` | ใช้ `mtime` fallback (ไม่มี date) — **not deletable** (Q12d) |
| `active` | ยังไม่ถึงกำหนดเตือน |

**Waivers (Q12c):** ไฟล์ `<root>/waivers/<YYYY-MM-DD>-waiver.json` โครงสร้าง
`{paths|dir, kept_by, decided_at, expires_at, reason}` — ไฟล์ `expired` ที่ถูก cover
จะอยู่ใน bucket `waived` (ไม่นับ expired candidate) จนถึง `expires_at`
· waiver ที่เลยกำหนดจะถูกรายงานใน `waivers.expired` และไม่ cover ไฟล์อีก
· waiver malformed (ชื่อไฟล์/JSON/ฟิลด์/วันที่ผิด) → **exit 2 fail-closed** ห้ามเงียบ
· ไฟล์ใน `waivers/` ไม่ถูกนับเป็น evidence

รายงาน JSON (`schema: evidence-retention-report/1`) มี `summary` ต่อ bucket เป็น `count` + `bytes` และ `files` รายการละเอียด (`path`, `size_bytes`, `age_days`, `expires_at`, `days_left`, `timestamp_source`, `bucket`)

## 4. `--delete` (ยังไม่ให้ใช้จริง)

- `--delete` อย่างเดียว → ปฏิเสธ exit 2 (ต้องมี `--confirm-delete` ด้วยเสมอ)
- `--delete --confirm-delete` ลบเฉพาะไฟล์ใน bucket `expired` ใต้ root (ไม่ตาม symlink, ไม่ลบโฟลเดอร์, ปฏิเสธ path นอก root) — **`waived` และ `unknown-date` ไม่ถูกลบ**
- **งานนี้ไม่รัน `--delete` กับ `bus/evidence/` จริง** — ปัจจุบัน `bus/evidence/` ถูก track ใน git (616 ไฟล์ ≈ 11 MB ณ `ff97023`, 2026-12-15) · **CEO 2026-12-15 (Q12b):** ใช้ `git rm` เมื่อ Owner อนุมัติ batch แรก + แยก cleanup untrack 616 ไฟล์เป็นเรื่องแยก (C) — ยังไม่ดำเนินการในรอบนี้
- **Owner อนุมัติ batch (Q12a — Owner L5 2026-12-15):** ลบเป็น batch จากรายงาน (`warn_7d`/`warn_1d`/`expired`) → CEO execute `git rm` (ตาม Q12b)

## 5. สถานะคำตัดสิน Q12 (ครบแล้ว — CEO 2026-12-15 + Owner 2026-12-15)

- **Q12a (Owner L5 2026-12-15):** Owner อนุมัติเป็น batch จากรายงาน (`warn_7d`/`warn_1d`/`expired`), CEO execute `git rm` (ตาม Q12b) + แยก untrack 616 ไฟล์เป็นเรื่อง C
- **Q12b (CEO L4 2026-12-15):** `git rm` เมื่อ Owner อนุมัติ batch แรก + แยก cleanup untrack 616 ไฟล์เป็นเรื่องแยก (C)
- **Q12c (CEO L4 2026-12-15 · implemented 2026-12-15):** waiver JSON ที่ `bus/evidence/waivers/<date>-waiver.json` โครงสร้าง `{paths|dir, kept_by, decided_at, expires_at, reason}` — ดู §3
- **Q12d (CEO L4 2026-12-15 · implemented 2026-12-15):** daily report-only loop → แจ้ง inbox `__human__` + CEO digest เฉพาะเมื่อ `warn_7d`/`warn_1d` > 0 เท่านั้น (0 = เงียบ) + ไฟล์ `mtime` fallback = `unknown-date` **ห้ามเป็น delete candidate** — ดู §6
- **Q12e (Owner L5 2026-12-15):** open-read ใน repo · write append-only ผ่าน tooling · delete ต้องอนุมัติ (Owner batch)
- **ยังไม่มีการลบจริงในรอบนี้** (ไม่มีคำถามค้าง Owner)

## 6. Daily loop — `evidence_retention` (implemented 2026-12-15, Q12d)

`loop_runner/loops/evidence_retention.py` (ลงทะเบียนใน `loop_runner.loops.ALL_LOOPS`):

- รันรายวัน (date-gate ≥06:00) · trust L1 · report-only · **ไม่ลบไฟล์**
- เรียก `scripts/evidence-retention.py --format json`
- `warn_7d > 0` หรือ `warn_1d > 0` → ส่ง inbox **`__human__`** (count/bytes/ตัวอย่างไฟล์ + root/as_of/generated_at) + **CEO digest** (`ceo`)
- `warn_7d = warn_1d = 0` → เงียบ (`⏭`, ไม่ส่ง inbox)
- `timestamp_source=mtime` → `unknown-date` — ไม่เป็น delete candidate และไม่ถูกส่งเป็นตัวอย่างลบ
- fail-closed: script error / waiver malformed / ส่ง inbox ไม่สำเร็จ → loop FAIL (`❌` / raise)

**สถานะ:** ✅ implemented 2026-12-15 · ยังไม่มีการลบจริง (delete ต้อง Owner batch approval)

## 7. อ้างอิง

- `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §9.3, §11 Q12
- `sop/SOP-06-certification.md` — ที่เก็บหลักฐาน
- `scripts/evidence-retention.py` · `tests/test_evidence_retention.py`
- `loop_runner/loops/evidence_retention.py` · `tests/test_evidence_retention_loop.py`
