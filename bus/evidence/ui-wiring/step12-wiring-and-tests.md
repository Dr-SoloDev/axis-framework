# UI Wiring + Test Infra — Evidence (2026-12-26)

## Step 1: Wire components into real pages (commit 069e5b0)

- `tasks.html`: status badge ใหม่ (icon+text) + empty state จริง
  (EN ตามภาษาหน้า — เทสต์เดิม `test_tasks_page_is_empty_without_records` ผ่าน)
- `home.html` chat task card: ใช้ badge เดียวกัน
- `modules.html`: **ไม่แตะ** status spans — JS poll ผ่าน `[data-status]`
  (app.js) การแทนที่จะทำ live update พัง
- ลบ `_chat_thread.html` + CSS block ของมัน: ซ้ำกับ thread ใน home.html
  ที่มีครบกว่า (turns/artifacts/args form) และเสี่ยงชน class กับ home.css

## Step 2: Playwright + axe + Lighthouse (รันจริงครั้งแรก)

ติดตั้ง: `tests/ui/package.json` (@playwright/test, playwright,
@axe-core/playwright, @lhci/cli) + `playwright install chromium`

ปัญหาที่เจอและแก้ระหว่างรัน:
1. webServer ใช้ `source` ใต้ `/bin/sh` ไม่ได้ → ใช้ `.venv/bin/python` ตรง ๆ
2. โปรเจกต์ mobile/tablet ใช้ WebKit ซึ่งติดตั้งไม่ได้ (ขาด system deps,
   ต้อง sudo) → เปลี่ยนเป็น Chromium ด้วย viewport เดิม 320/390/768
3. เทสต์ tap-targets รันทุก project → จำกัด mobile-only (desktop skip 3)
4. Tap targets <44px จริง 16 จุดบน mobile home (suggestions 35px,
   icon-btn 30px, model-chip 28px…) → เพิ่ม min 44px ใน opencode.css
   media query แล้วถ่าย baseline ใหม่
5. Baseline เดิมโดน onboarding overlay บังทุกหน้า → beforeEach ตั้ง
   `axis-onboarding-done=1` จำลองผู้ใช้เก่า แล้วถ่ายใหม่ให้เห็นหน้าจริง
6. axe เจอ 2 violations ทุกหน้า:
   - `aria-required-attr` (critical): resizer separator ขาด `aria-valuenow`
     → เติม min/max/now ใน base.html + อัปเดตตามค่าจริงทุกครั้งที่ resize
   - `color-contrast` (serious): `--faint #767676` = 4.35:1
     → เปลี่ยนเป็น `#8c8c8c` ทั้ง app.css/home.css (dark theme)

## ผลรันสุดท้าย

| ชุด | ผล |
|:---|:---|
| Playwright visual (5 viewports × 4 หน้า + functional) | **37 passed, 3 skipped, 0 failed** |
| axe-core (WCAG 2.0/2.1 A+AA, 4 หน้า × 3 viewports) | **0 violations** (จาก 16) |
| Lighthouse CI (median, 3 runs/หน้า) | **Performance 100 / Accessibility 100 / Best-practices 92 / SEO 90** ทุกหน้า |
| Lighthouse vitals | CLS median 0 (max 0.0206 ≤ 0.1), LCP ~542ms, FCP ~507ms, TBT 0 |
| Python tests (solocorp_app runtime/ceo_loop/provider) | **71 passed** (runtime อย่างเดียว 36) |

## ข้อจำกัดที่บันทึกตรง ๆ

- Baseline screenshots อิงข้อมูลจริงบนเครื่องนี้ (เช่น tasks 3 รายการจริง)
  — เครื่องอื่น/CI ที่ task store ว่างเปล่าจะ diff ต้องถ่าย baseline ใหม่
  หรือทำ fixture data แยก (งานต่อไปถ้าจะเอาเข้า CI)
- Lighthouse assertion-results.json ว่างในรอบนี้ แต่คะแนน median จาก LHR
  อยู่เหนือทุก threshold ที่ตั้งไว้ (perf ≥80, a11y ≥90 error-level, CLS ≤0.1)
- `tests/ui/node_modules`, `playwright-report/`, `.lighthouseci/` ใส่
  .gitignore แล้ว — commit เฉพาะ config/spec/baselines/package-lock
