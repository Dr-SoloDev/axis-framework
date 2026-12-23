# Finding — Baseline window repo head drift (2026-12-23, CEO)

**Severity:** HIGH — E1 artifact blocked (fail-closed)
**Found by:** CEO (เทอโบ) 2026-12-23 07:10 UTC (between tasks; command evidence below)
**Status:** ⚠️ open — ต้องให้ Owner เคาะ (restart baseline / re-pin) · ยังไม่แก้ไขอะไร

## อาการ

`scripts/baseline-report.py --start-date 2026-12-21 --end-date 2026-12-27 --out-dir /tmp/baseline-probe`
→ **exit 1 · `artifact_written: false`** โดยมี finding:

```
repo_head_sha_mismatch_pin: observed=49da509…,5605c98…,7993128…,c458925…,cd3849e…,d1e3747…
expected(pin.runtime_commit)=412f4ab02ae0d319abc9766b754686795dbf12fc
— runtime commit drift is a §10.2 restart-baseline trigger (fail-closed)
```

## หลักฐานจาก samples (`bus/monitor/samples/2026-12-2*.jsonl` · service=repo · metrics.head_sha)

| วัน | observed heads (count) |
|:--|:--|
| 2026-12-21 | `5605c98` ×4 · `7993128` ×284 |
| 2026-12-22 | `7993128` ×288 |
| 2026-12-23 | `7993128` ×70 · `49da509` ×1 · `cd3849e` ×2 · `d1e3747` ×4 · `c458925` ×8 |

**pin (B0-12 Day-1)**: `runtime_commit` = `412f4ab02ae0d319abc9766b754686795dbf12fc` (branch `work/phase5-baseline`) — ดู `bus/evidence/2026-12-20/phase5/b0-12-day1-pin.json`
**observed ทุกตัว ≠ pin** → fail-closed ตาม §5b ของ `scripts/baseline-report.py` ( code: `if mismatched: v.add("repo_head_sha_mismatch_pin: …")` → `return DAY_EXIT_VALIDATION`)

## Root cause (จาก reflog)

- `2026-12-20 18:37 +07` — checkout `work/phase5-baseline` → `rung1-phase0-gate` (`c41b09e`) (ก่อน window)
- `2026-12-20 19:40 +07` — checkout → `feat/axis-outreach` (`a1a9d19`)
- `2026-12-21 07:16 +07` (= `2026-12-21T00:16Z`, หลัง window เริ่ม 16 นาที) — rebase → `7993128` บน `feat/axis-outreach-phase2`
- `2026-12-23 12:47–13:20 +07` — CEO docs commits `49da509` `cd3849e` `d1e3747` `c458925` (docs/brain only, ไม่แตะ runtime/config)

⇒ runtime root อยู่บน branch/commit อื่นตั้งแต่ **ก่อน/ต้น window** (ไม่ใช่ฝีมือ session นี้; commit ของ CEO วันนี้เป็น docs-only และเพิ่ม observed head เข้าไปอีก 4 ตัว)

## ผลกระทบ

- E1 artifact (`baseline-7d-2026-12-21--2026-12-27`) **จะ fail validation และไม่ถูกเขียน** ตราบใดที่ pin ยังเป็น 412f4ab
- §10.2 "runtime commit เปลี่ยน" = restart-baseline trigger — window ปัจจุบันนับเป็น compromised
- ยังมี daily aggregates/samples ต่อ (collector ทำงาน) — ข้อมูลไม่หาย แต่ใช้เป็น E1 ไม่ได้

## ทางเลือก (รอ Owner)

| # | ทาง | ข้อดี | ข้อเสีย |
|:-:|:--|:--|:--|
| A | **Restart window**: re-pin (Day-1 pin ใหม่) ให้ head ปัจจุบัน (หรือ head ที่ต้องการ) แล้วเริ่มนับ 7 วันใหม่ เช่น `2026-12-24T00:00Z → 2026-12-31T00:00Z` | ยังได้ baseline จริง · fail-closed ตาม§10.2 | เลื่อน E1/E2/E3/E4 ไป ~7 วัน |
| B | กลับ runtime root ไป `412f4ab` (work/phase5-baseline) แล้ว restart window (pin เดิม + 7 วันใหม่) | consistent กับ pin เดิม · เหมือน B0 condition | ต้องย้าย worktree/checkout (และต้องหยุด commits บน runtime root ตลอด window) |
| C | ยกเว้นด้วย CEO waiver | — | **ใช้ไม่ได้**: waiver เป็น day-level (blind/invalid) ≠ bypass pin check (โค้ด fail ก่อน) — ไม่ควร |

**ข้อเสนอ CEO:** ทาง A หรือ B อย่างใดอย่างหนึ่ง (เลือกจากว่า branch ไหนจะเป็น "runtime" ต่อไป) — ต้อง re-pin + เริ่มนับใหม่หลัง Owner เคาะ
**ห้าม**: แก้ pin ให้ชี้ `5605c98/7993128/49da509/…` ย้อนหลังเพื่อ "ทำให้ผ่าน" (จะกลายเป็นปลอมหลักฐาน)

## Reproduce

```bash
source .venv/bin/activate && export PYTHONPATH=.
python scripts/baseline-report.py --start-date 2026-12-21 --end-date 2026-12-27 --out-dir /tmp/baseline-probe
# exit 1 + finding repo_head_sha_mismatch_pin (ดูใน output)

python3 - <<'EOF'
import json,glob,collections
for f in sorted(glob.glob('bus/monitor/samples/2026-12-2*.jsonl')):
    c=collections.Counter()
    for line in open(f):
        d=json.loads(line)
        if d.get('service')=='repo': c[((d.get('metrics') or {}).get('head_sha') or '')[:7]]+=1
    print(f.split('/')[-1], dict(c))
EOF
```

---
*CEO (เทอโบ) · 2026-12-23 · finding only — ยังไม่มีการแก้ไข*
