# Fixture Data for CI Baselines — Evidence (2026-12-26)

## Problem

Visual baselines ชุดแรกถ่ายจากข้อมูลจริงของเครื่องพัฒนา
(tasks จริง 3 รายการ, conversations, registry state) →
เครื่องอื่น/CI จะ diff ทันทีแม้ UI ไม่เปลี่ยน

## Solution: SOLOCORP_DATA_DIR fixture root

`axis_mcp/paths.py` รองรับ env override อยู่แล้วทุก path
(config/, central_bus/, bus/) และ `TaskTracker` รองรับ
`SOLOCORP_TASKS_ROOT` ตรง ๆ — ไม่ต้องแก้โค้ดแอปแม้แต่บรรทัดเดียว

Fixture ที่ `tests/ui/fixtures/data/`:
- `config/module-registry.json` — freeze จาก git HEAD ณ วันสร้าง
- `config/provider.json` — fixed choice, ไม่มี secret,
  ไม่มี credentials file → unconfigured ทุกเครื่อง
- `central_bus/module-registry.state.json` — state ว่าง, timestamp fixed
- `central_bus/content/tasks/task-111111111111.json` — completed
- `central_bus/content/tasks/task-222222222222.json` — cancelled
- `central_bus/content/tasks/task-333333333333.json` — failed + error_detail
- `central_bus/conversations/` — ว่าง (No chats yet ทุกเครื่อง)

Deterministic เพราะ: `short_ts` ตัด string ตรง ๆ ไม่แปลง timezone,
ไม่มีไฟล์ credentials, state timestamp เป็น fixed literal

## Wiring

- `tests/ui/playwright.config.ts`: webServer.env =
  `SOLOCORP_DATA_DIR=<repo>/tests/ui/fixtures/data`,
  `MAXPLUS_FREE_CREDITS_API_KEY=""`
- `tests/ui/run-tests.sh`: export ค่าเดียวกันตอน start server
  (axe/Lighthouse จึงวัดบนข้อมูลชุดเดียวกัน)

## Verification (รันจริง)

- Regenerate baselines ด้วย fixture: `playwright test -u` → 37 passed
- รันซ้ำแบบไม่ update: **37 passed, 3 skipped, 0 failed**
- ภาพ tasks ยืนยันด้วยตา: เห็น task-333/222/111 + error_detail จาก fixture
  (`tests/ui/specs/visual-regression.spec.ts-snapshots/tasks-desktop-1280-linux.png`)
- axe บน fixture server: **0 violations** ทุกหน้า/viewport

## Known remaining edges

- `reuseExistingServer: true` (local): ถ้ามี server ข้อมูลจริงค้างที่พอร์ต 8000
  Playwright จะ reuse ตัวนั้นและ env fixture ไม่ถูกใช้ — ปิด server เก่าก่อนรัน
  (CI สะอาดไม่เจอปัญหานี้)
- Fixture เป็น freeze: tracked `config/module-registry.json` เปลี่ยนในอนาคต
  fixture ไม่ตามเองโดยตั้งใจ — อัปเดตมือ + ถ่าย baseline ใหม่เมื่อต้องการ
