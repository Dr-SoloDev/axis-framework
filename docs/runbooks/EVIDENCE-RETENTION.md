# Evidence Retention (90 วัน + แจ้งเตือน 7 วัน / 1 วัน)

> **Policy source:** Owner decision 2026-12-08 — `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §11 Q12 (และ §9.3)
> **Tool:** `scripts/evidence-retention.py` — implement 2026-12-15 (report-only)
> **Status:** 🟡 รายงานได้แล้ว · ❌ ยังไม่มีนโยบาย/อนุมัติการลบจริง (ดู §5)

## 1. นโยบาย (Q12)

- เก็บหลักฐานใต้ `bus/evidence/` **90 วัน** นับจากวันที่ของหลักฐาน
- ก่อนถึงกำหนด **แจ้งเตือนล่วงหน้า 7 วัน และ 1 วัน** พร้อม **จำนวนไฟล์/ขนาด** และให้เลือก "เก็บต่อ" หรือ "ลบ"
- **ห้ามลบเงียบ ๆ** — ไม่มี delete โดยไม่มี explicit confirmation
- รายละเอียด "ใครเข้าถึงได้" ยังเป็นคำถามเปิด (Q12 ❓) — ยังไม่ตัดสินในเอกสารนี้

## 2. วิธีใช้ (report-only)

```bash
# รายงานสรุป (text)
python3 scripts/evidence-retention.py

# JSON สำหรับ audit/automation (ตรวจซ้ำได้ด้วย --as-of)
python3 scripts/evidence-retention.py --format json --as-of 2026-12-15

# ชี้ root อื่น (เช่น test dir)
python3 scripts/evidence-retention.py --root /tmp/opencode/evidence-sample --format json
```

Exit code: `0` = สร้างรายงานสำเร็จ · `2` = usage error / root ไม่มีจริง / `--as-of` ผิดรูปแบบ (fail-closed)

## 3. กติกาการคำนวณอายุ

ลำดับการหา timestamp ของแต่ละไฟล์ (`timestamp_source` ในรายงาน):

1. **`path-date`** — โฟลเดอร์ `YYYY-MM-DD` ใน path (เช่น `bus/evidence/2026-11-02/...`) → midnight UTC ของวันนั้น
2. **`json-timestamp`** — top-level key ใน JSON (`timestamp`, `created_at`, `date`, `ts`, `time`, `created`, `updated_at`) หรือบรรทัดแรกของ JSONL
3. **`mtime`** — file modification time (fallback; หลัง git checkout อาจเป็นเวลาที่ checkout — ระบุในรายงาน)

bucket:
| bucket | ความหมาย |
|:--|:--|
| `expired` | `expires_at <= as_of` (อายุ >= 90 วัน) — candidate สำหรับลบ (ยังไม่ลบ) |
| `warn_1d` | เหลือเวลา <= 1 วัน |
| `warn_7d` | เหลือเวลา > 1 วัน และ <= 7 วัน |
| `active` | ยังไม่ถึงกำหนดเตือน |

รายงาน JSON (`schema: evidence-retention-report/1`) มี `summary` ต่อ bucket เป็น `count` + `bytes` และ `files` รายการละเอียด (`path`, `size_bytes`, `age_days`, `expires_at`, `days_left`, `timestamp_source`, `bucket`)

## 4. `--delete` (ยังไม่ให้ใช้จริง)

- `--delete` อย่างเดียว → ปฏิเสธ exit 2 (ต้องมี `--confirm-delete` ด้วยเสมอ)
- `--delete --confirm-delete` ลบเฉพาะไฟล์ใน bucket `expired` ใต้ root (ไม่ตาม symlink, ไม่ลบโฟลเดอร์, ปฏิเสธ path นอก root)
- **งานนี้ไม่รัน `--delete` กับ `bus/evidence/` จริง** — ปัจจุบัน `bus/evidence/` ถูก track ใน git (616 ไฟล์ ≈ 11 MB ณ `ff97023`, 2026-12-15) การลบจริงจึงกระทบ git working tree/history และต้องมีคำตัดสินก่อน

## 5. สิ่งที่ยังต้องให้ Owner/CEO ตัดสิน

1. **ใครมีอำนาจสั่งลบ** evidence ที่ `expired` (Owner / CEO on-call / ต้องมี 2 คน?)
2. **ลบแบบไหน** — ลบออกจากดิสก์อย่างเดียว หรือ `git rm` (และจะให้มีสำเนา git ถาวรหรือไม่ — Q4 เรื่องสำเนา git ยังเปิด)
3. **การเก็บต่อ (keep)** — ถ้าเลือกเก็บต่อ ต้องมีกลไก bump/waiver record รูปแบบไหน
4. **ช่องทางแจ้งเตือน** — inbox `__human__` / CEO report / ไฟล์สรุปใน `bus/evidence/`

## 6. Proposal — ผูกเป็น loop (ยังไม่เปิดใช้)

เสนอเพิ่ม loop ใน `loop_runner` (หรือ cron) **รายวัน**, report-only:

```
loop: evidence_retention
action: python3 scripts/evidence-retention.py --format json
notify: CEO / inbox __human__ เฉพาะเมื่อ warn_7d > 0 หรือ warn_1d > 0 (พร้อม count/bytes)
never: delete
```

**สถานะ:** ยังไม่สร้าง/ไม่เปิดใช้ — รอ CEO/Owner อนุมัติ (ห้ามเปิดเอง)

## 7. อ้างอิง

- `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §9.3, §11 Q12
- `sop/SOP-06-certification.md` — ที่เก็บหลักฐาน
- `scripts/evidence-retention.py` · `tests/test_evidence_retention.py`
