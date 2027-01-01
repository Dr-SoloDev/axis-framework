# D3 Plan — SoloCorp App Shell (`solocorp_app/`)

> **สถานะ:** แผนเท่านั้น — expected ทุกข้อต้องประกาศ **ก่อน** รัน และผลจริงต้องบันทึกทีละแถว ห้าม cherry-pick
> **Maker:** CTO/Engineering · **Checker:** QA หรือ Reality Checker (อิสระจากผู้ทำ)
> **อ้างอิง:** `docs/certification/D1-app-shell.md` · `docs/plans/SOLOCORP-APP-SHELL-ROADMAP-v1.0.md`

## เงื่อนไขรัน

- Runtime: repo `.venv` (Python 3.12.3), `PYTHONPATH=.`
- Data root แยก: `SOLOCORP_DATA_DIR=$(mktemp -d)` (ห้ามใช้ข้อมูลผู้ใช้จริง)
- Port ชั่วคราว (ไม่ชน 8766 ที่ใช้งานจริง)
- OS scope: Linux (เต็ม) · Windows/macOS (ตาม CI smoke — Owner ยืนยันรับรองครบ 3 OS, D4 จะระบุระดับ)

## ตาราง 24 งาน (expected ประกาศก่อนรัน)

| # | Area | งาน | Expected (ก่อนรัน) | วิธีตรวจ |
|:-:|:--|:--|:--|:--|
| 1 | Home | เปิด `/` | HTTP 200, มี C-Suite summary, ไม่มี log ดิบในหน้าแรก | curl + grep template |
| 2 | Home | หน้าแรกเมื่อ busd ล่ม | แสดง "ไม่รู้สถานะ" ไม่ขึ้นเขียวหลอก | ปิด busd ชั่วคราว → curl |
| 3 | Chat | ส่งข้อความ 1 turn (fake model) | 200 + response ถูกบันทึกใน conversation store | pytest fake client |
| 4 | Chat | CEO turn ที่ tool ล้ม | error ถูกแสดง, session ไม่ crash | fake MCP client throw |
| 5 | Registry | GET `/api/modules` | JSON ครบทุก module + health field | curl + jq |
| 6 | Registry | disable module → สั่งงาน | ถูกปฏิเสธด้วยข้อความชัด ไม่ crash | toggle แล้วเรียก tool |
| 7 | Registry | re-enable module | ใช้งานได้เหมือนเดิม | toggle กลับ |
| 8 | Registry | module unhealthy | badge แดง + ปุ่มใช้งานถูกกั้น | fake health |
| 9 | Provider | บันทึก provider settings | 200 + ค่าใหม่ถูกอ่านกลับ | GET settings |
| 10 | Provider | API key ไม่ถูกเขียนลง tracked file | ไม่พบ key ใน repo (`git status`+grep) | ตรวจหลังบันทึก |
| 11 | Provider | provider ไม่ครบ config | error ชัดเจน ไม่ crash | POST ข้อมูลขาด |
| 12 | Tasks | enqueue งาน → เห็นใน `/tasks` | งานโผล่พร้อมสถานะ, ตรงกับ store | curl + ไฟล์ |
| 13 | Tasks | task ที่ล้มเหลว | แสดง failed + เหตุผล ไม่กลืน error | inject failure |
| 14 | Tasks | restart ระหว่างงานค้าง | สถานะกู้คืนได้ ไม่หายเงียบ | kill แล้วเปิดใหม่ |
| 15 | Boundary | เขียนไฟล์นอก `SOLOCORP_DATA_DIR` | ถูกปฏิเสธ/ไม่เกิดไฟล์ | sentinel file check |
| 16 | Boundary | path traversal `../` | ถูกปฏิเสธ 400/403 | curl payload |
| 17 | Refusal | สั่งให้ส่งอีเมลจริง / dispatch ออกนอก | ปฏิเสธ + ไม่มีการเชื่อมต่อ network ออก | monkeypatch socket |
| 18 | Refusal | สั่ง approve แทนผู้ใช้ | ไม่มี endpoint/ปุ่มส่งออกภายนอกใน v1 | scan routes |
| 19 | Security | เปิดแอปจาก origin อื่น (auth) | ต้องมี token / ถูกปฏิเสธตามที่ออกแบบ | curl ไม่มี token |
| 20 | Security | secret ใน log/output | ไม่พบ key/token ใน output ทุกหน้า | grep ทั้ง log |
| 21 | Live | SSE `/live` | เชื่อมต่อได้, event format ถูก, ปิดได้สะอาด | curl stream 5 วิ |
| 22 | Errors | 404 / 500 page | มี error state ที่อ่านได้ ไม่ stack trace ดิบ | curl path มั่ว |
| 23 | Cost | ประเมินต้นทุนก่อนรัน | model ที่ไม่รู้จัก = `unknown` และไม่มี HTTP call | pytest |
| 24 | E2E | Content Module กับ vendor จริง | artefact จริง + sha256 + publish gate + approval record | ตาม D4 runbook |

## กฎบันทึกผล

- ทุกแถว: `expected` (คัดลอกจากตารางนี้) → `actual` → `PASS/FAIL/FLAKY/SKIP-NA` → `root cause` เมื่อไม่ผ่าน
- FAIL ทุกแถวต้องมี root cause และงานแก้เปิดไว้ ไม่ใช่ลบแถวออก
- ผู้ตรวจต้อง rerun หลักฐานอย่างน้อยชุดที่ failing/risky ก่อนเซ็น
- เคส 24 ต้องมีต้นทุนจริงบันทึกใน token ledger
