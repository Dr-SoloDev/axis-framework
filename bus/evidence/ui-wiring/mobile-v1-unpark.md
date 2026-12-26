# Mobile v1 Un-park — Evidence (2026-12-26)

## Scope (เทียบสเปค AXIS-HOME-DESIGN-v1)

ทำในสเปค §4 (MCP catalog) + §3 (Chat) ส่วนที่เหลืออยู่จริง
Home/M1-M2 มีอยู่แล้วก่อนหน้า (bottom tabs, summary 2×2, composer)

## Changes

### 1. Mobile MCP catalog → การ์ด v2 (`solocorp_app/static/mobile.css`)
- ≤720px: `.modules-pc` แสดง (เดิมซ่อน), `.modules-legacy` ซ่อน (เดิมแสดง)
  → มือถือได้การ์ด expandable ตัวเดียวกับ desktop: icon+ชื่อ+badge+toggle+chevron,
  stats 3 ช่อง + ปุ่ม Check health ในส่วนขยาย, search sticky ใต้ header
- Toggle มือถือกว้าง 48px สูง 44px (สเปค §4 เขียน 48×28 แต่ §6 กำหนด tap ≥44 —
  ใช้ 44 เพื่อผ่าน a11y, knob travel ปรับเป็น 22px)
- `.module-card-grid` บนมือถือเป็นคอลัมน์เดียว (desktop minmax(360px,1fr)
  ล้นจอ 320/390)
- `.hub-tab` สูงขั้นต่ำ 44px

### 2. Chat audit line (`solocorp_app/templates/home.html`)
- ใน chat task card เพิ่มบรรทัด mono: task_id · module · tool
  จาก snapshot จริงใน turn — ไม่มี trace_id แต่ง (สเปค §8.5 ห้าม)

### 3. Fixture conversation + baselines
- เพิ่ม `c-111111111111` ใน fixture data root (turn.task snapshot
  รูปแบบเดียวกับของจริงจาก conversations.append_turn)
- Playwright pages เพิ่ม `chat` (/?c=c-111111111111) → baseline ครบ 5 หน้า
- เทสต์ใหม่: module card expand (mobile), active tab มี aria-current,
  chat audit line แสดงผล, tap-targets เช็คหน้า /modules เพิ่ม

### 4. Fixture isolation ต่อรอบรัน (กัน state drift)
- พบระหว่างทำงาน: แอปเขียน module-registry.state/index กลับลง fixture dir
  → ตัวเลขนับ enabled ในภาพ baseline เพี้ยนระหว่าง 320/390 และ rerun
- แก้: playwright webServer และ run-tests.sh copy fixture → 
  `/tmp/opencode/ui-fixture-data` ก่อน start, ชี้ SOLOCORP_DATA_DIR ไปที่นั่น
- พิสูจน์: รันเต็มชุด 2 รอบติดกันผ่านหมด (51 passed ทั้งคู่),
  fixture ใน repo สะอาด (git status เหลือเฉพาะไฟล์ fixture conversation ใหม่)

## Results

| ชุด | ผล |
|:---|:---|
| Playwright (5 viewports × 5 หน้า + functional) | **51 passed, 9 skipped, 0 failed** (2 รอบติด) |
| axe-core บน fixture server | **0 violations** |
| Python (runtime + ceo_loop) | **53 passed** |
| ภาพจริงตรวจด้วยตา | modules-mobile: การ์ด v2 เต็มจอพอดี · chat-mobile: task card + badge + audit line ครบ |

## หมายเหตุตรง ๆ

- สเปค §2 ระบุ bottom tabs 5 ปุ่ม (Home·Chat·MCP·Tools·Settings)
  แต่ของจริงใช้ 4 ปุ่ม (Home·MCP·Tasks·Settings) ตามการทบทวนของ Product
  review ก่อนหน้า (Chat คือ Home, Tools tab ถูกตัดใน MVP) — คงของเดิม
  ไม่เพิ่มปุ่มโดยไม่มีเหตุผล
- Legacy markup ใน modules.html ยังอยู่ใต้ `.modules-legacy{display:none}`
  ทุก breakpoint (JS poll [data-status] ใช้ร่วมกัน) — ลบออกได้ในงาน cleanup
  แยก ไม่ใช่ส่วนหนึ่งของ un-park นี้
