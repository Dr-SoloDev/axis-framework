# SELLBIRD THAI EXTENSION v0.1 — สิทธิ์ AGPL + ขอบเขต + หลักฐาน

> **Authority:** [SELLBIRD-ANALYSIS v0.1](SELLBIRD-ANALYSIS-v0.1.md) Phase 4 · Owner อนุมัติ "เริ่ม Phase 4" (2026-12-07)
> **Package:** `integrations/sellbird-thai/` (`axis-sellbird-thai`, AGPL-3.0-only)
> **สถานะ:** v0.1 ติดตั้งและทดสอบบนเครื่องนี้แล้ว · **ยังไม่แจกจ่าย**

---

## 1. ทำอะไร

Extension สำหรับ Sellbird ผ่านจุดต่อขยายที่เขาประกาศ (`sellbird.extensions`):

| ของที่ลงทะเบียน | ทำอะไร |
|:--|:--|
| send rule `axis_thai.claims` | ยกเลิก (Cancel) อีเมลที่ออกไปแล้วจะผิดกฎไทย: claim สุขภาพ/การันตี, placeholder ค้าง, invisible chars, secret หลุด, subject ยาวเกิน |
| CLI `sellbird thai-check <text-or-file> [--all]` | ตรวจด้วยมือแบบเดียวกัน (exit 1 เมื่อพบ block) |
| dashboard routes `/api/axis-thai/rules` · `/api/axis-thai/check` | API อ่านอย่างเดียว (อยู่หลัง sign-in ของ dashboard) — ไม่แตะข้อมูล Sellbird |

**ไม่ทำ:** ไม่ส่งอีเมล ไม่ approve ไม่ bypass ด่านของ Sellbot ไม่เรียก network ไม่ส่งข้อมูลออกเครื่อง

## 2. การทบทวนสิทธิ์ AGPL (สรุป)

| คำถาม | คำตอบ | เหตุผล |
|:--|:--|:--|
| Sellbird เป็น license อะไร | **AGPL-3.0-only** | `LICENSE`, `pyproject.toml` |
| Extension เราเป็นงานอิสระไหม | **อาจเป็น derivative/combined** เพราะรันใน process เดียวและ import `sellbird.send_hooks` | ใช้จุดต่อขยายสาธารณะ ไม่ได้ copy โค้ดเขา |
| ถ้าใช้เองในบ้าน/บริษัทเดียว ต้องแจก source ไหม | **ไม่ต้อง** | AGPL ประกาศใช้เมื่อ distribute หรือให้บริการผ่าน network
| ถ้าจะแจก/ขาย extension | **ต้อง AGPL-3.0 + ให้ source ของ extension** | เป็นสิ่งเดียวที่เราขอสงวน: เราไม่ขายสิทธิ์ AGPL ของเขา
| License ที่ประกาศ | extension: **AGPL-3.0-only** · core ของเรา: **MIT** | สองส่วนแยกกัน ไม่มีการ link เข้า core
| ห้ามอะไร | **ห้าม copy โค้ด Sellbird เข้า repo MIT** | กฎเดียวกับ ADR-030/043
| ถ้าให้บริการ hosted | network clause มีผลกับ Sellbird+extension ที่แก้ | ยังไม่ทำ

> **ไม่ใช่คำแนะนำทางกฎหมาย** — ก่อนแจกจ่ายเชิงพาณิชย์ครั้งแรก ต้องให้ผู้เชี่ยวชาญตรวจอีกครั้ง

## 3. ขอบเขตที่ extension นี้ห้ามข้าม

1. **ห้ามส่ง/อนุมัติ** อีเมล — เป็นสิทธิ์ของ Owner ใน dashboard
2. **ห้ามปล่อยอีเมลที่ Sellbird gate กันไว้** — rule ทำได้แค่ Hold/Cancel
3. **ห้ามเรียก network** หรืออ่าน key ของผู้ใช้
4. **ห้าม bypass** `agent_policy.py`
5. ถ้า rule ผิดพลาดเอง → **Hold** (ไม่ใช่ปล่อยผ่าน) ตามสัญญาของ Sellbird

## 4. หลักฐานบนเครื่องนี้ (2026-12-07)

```
$ ~/.opencode/sellbird/.venv/bin/pip install -e integrations/sellbird-thai
$ ~/.opencode/sellbird/.venv/bin/python -c "from sellbird import extensions; extensions.load(); r=extensions.registry(); print(list(r.send_rules), list(r.cli_commands))"
send_rules: ['axis_thai.claims']
cli_commands: ['thai-check']

$ sellbird thai-check "ครีมนี้รักษาโรคหายขาด"; echo exit=$?
[block] banned_claim: claim needs legal evidence: 'รักษาโรค'
[block] banned_claim: claim needs legal evidence: 'หายขาด'
exit=1

$ sellbird thai-check "สนใจระบบจองไหมครับ"; echo exit=$?
OK: no Thai compliance findings
exit=0

# send rule ตรง ๆ
bad  -> Cancel(reason="Thai compliance: banned_claim: ...")
good -> None
```

Tests ใน repo: `tests/test_sellbird_thai_extension.py` **10 passed**

## 5. ยังไม่ทำ (v0.1)

- Thai prompt/skill pack ที่แก้พฤติกรรม writer ของ Sellbird (จะเป็นการแก้ prompts มากกว่าจุดต่อขยาย)
- การแจกจ่าย extension ให้คนนอก (รอ legal review)

## 6. ข้อควรรู้

- Extension เป็น **trusted code ใน process ของ Sellbird** — มีสิทธิ์เท่า Sellbird; ติดตั้งเฉพาะของที่ไว้ใจ
- `pip install` ของ Sellbird หายไปเมื่อ recreate venv → ต้องติดตั้งใหม่ (บันทึกไว้ใน runbook)
