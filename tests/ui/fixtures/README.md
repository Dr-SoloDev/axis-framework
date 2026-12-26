# UI Test Fixtures — deterministic data root

Playwright/axe/Lighthouse รันกับ data root นี้ผ่าน `SOLOCORP_DATA_DIR`
ไม่ใช่ข้อมูลจริงของเครื่อง (`axis_mcp/paths.py` รองรับ override นี้อยู่แล้ว)

| Path | คืออะไร |
|:-----|:--------|
| `config/module-registry.json` | สำเนาจาก git HEAD ณ วันที่สร้าง fixture (freeze เพื่อ baseline) |
| `config/provider.json` | provider choice แบบ fixed (ไม่มี secret — มีแค่ api_key_ref) และ**ไม่มี** `provider.credentials.json` → สถานะ unconfigured ทุกเครื่อง |
| `central_bus/module-registry.state.json` | state ว่างแบบ fixed timestamp |
| `central_bus/content/tasks/task-111…/222…/333….json` | งานจำลอง 3 สถานะ: completed / cancelled / failed, timestamp ตายตัว |
| `central_bus/conversations/` | ว่าง → "No chats yet" ทุกเครื่อง |

หมายเหตุ:
- `short_ts` ในแอปเป็นการตัด string ตรง ๆ ไม่แปลง timezone → timestamp ใน fixture แสดงเหมือนกันทุกเครื่อง
- ถ้าเปลี่ยน fixture ต้องถ่าย baseline ใหม่: `playwright test -u`
- ถ้า tracked `config/module-registry.json` เปลี่ยนในอนาคต fixture นี้**ไม่ตามเองโดยตั้งใจ** (freeze) — อัปเดตมือเมื่อต้องการ baseline ใหม่
