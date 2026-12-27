# SOLOCORP-MOBILE-A-PWA-D1 — เฟส ก: โมบายสะดวกบนแอปเดิม (responsive + PWA)

> **สถานะ:** D1 (เอกสาร 1 หน้า) — ยังไม่ผ่าน = ห้ามเริ่ม Build จนกว่า CEO ตรวจเอกสารนี้
> **ที่มา:** Owner อนุมัติทิศ "ข้อ ก" · ตรวจโค้ดจริง 2026-12-27 · เอกสารนี้ไม่แก้โค้ด ไม่ commit
> **ผู้ตรวจ D1:** CEO (≠ ผู้เขียน) · หลักฐาน: §2 อ้างไฟล์:บรรทัดที่ตรวจจริง

## 1. วัตถุประสงค์เฟส ก

แอปเดิม (`solocorp_app/`, server-rendered, `127.0.0.1:8766`) ใช้งานบนมือถือได้สะดวก
และ "ติดตั้งเป็นไอคอนหน้าโฮมได้" (installable PWA) โดยไม่เปลี่ยนสถาปัตยกรรม ไม่ทำ Native

เส้นชัยเฟส ก: เปิดผ่านเบราว์เซอร์มือถือบน **loopback เครื่องเดียวกัน** (รวมทดสอบผ่าน
`adb reverse` §6) แล้วใช้งาน Home/MCP/งาน/Settings ได้ด้วยนิ้วเดียว ไม่ล้นจอ ไม่ต้องซูม
ไม่เห็นข้อมูลเก่าค้างจากแคช และ Playwright/pytest เดิมผ่านครบ

## 2. สภาพปัจจุบัน (ตรวจจริง — อ้างอิงได้ ห้ามเดาเพิ่ม)

| มีแล้ว ✅ | หลักฐาน |
|:--|:--|
| viewport + breakpoint ≤720px, bottom-tab 56px+safe-area, tap tab/send/toggle/chevron ≥44px | `templates/base.html:5`, `static/mobile.css:18,28,45-46,274-300` |
| mobile header/tabs, `100dvh` fallback (home) | `_mobile_header.html`, `_mobile_tabs.html`, `static/home.css:88` |
| Playwright Chromium 320/390/768+desktop, snapshot mobile, axe; pytest mobile shell/home | `tests/ui/playwright.config.ts`, `tests/test_mobile_shell.py`, `tests/test_mobile_home.py` |
| loopback-only โดยตั้งใจ, ปฏิเสธ bind กว้าง, ไม่มี login | `solocorp_app/__main__.py:20-25,62-66` |

| ช่องว่าง ❌ | หลักฐาน / ผลกระทบ |
|:--|:--|
| ไม่มี PWA เลย: manifest, icons 192/512+maskable, apple-touch-icon, service worker, offline page | มีแค่ `static/favicon.svg` (318B) — ติดตั้งไม่ได้, ไม่มีไอคอนโฮม/splash |
| ไม่มี `theme-color`, `apple-mobile-web-app-*`, `mobile-web-app-capable` | โทนสีมี token แล้ว (`opencode.css:9-10` dark `#0a0a0a` / light `:77` `#fafafa`) แต่ไม่ประกาศให้ OS |
| `viewport` ขาด `viewport-fit=cover` → `env(safe-area-inset-*)` ใน mobile.css ไม่ทำงานบนเครื่องมี notch | `base.html:5` เทียบ `mobile.css:28-29,282` |
| SW ใต้ `/static/` คุมได้แค่ scope `/static/` — หน้า `/`, `/modules` อยู่นอก scope | mount ที่ `app.py:351-354` → Build ต้องเสิร์ฟ SW ที่ root path (§4 B2) |
| tap <44px: `.mh-panel` 40×40, `.model-chip`/`.suggestion` สูง ~23–32px | `mobile.css:184-188`, `home.css:764-791` (send-btn ถูกแก้เป็น 44 ที่ ≤720 แล้ว `mobile.css:274`) |
| keyboard: composer ไม่มี `enterkeyhint`/จัดการ `visualViewport`, `autofocus` อาจ pop คีย์บอร์ดตอนโหลด | `_composer.html` (`#brief`), `home.css:313,688`, `opencode.css:130` ยัง `100vh` |
| static ไม่มี `Cache-Control`, JS บางไฟล์ไม่มี `?v=` (CSS มี `?v=1`) | `base.html:16-20,72-74`, `app.py:351-354` — เสี่ยงแคชสกปรกทั้งที่ไม่มี SW |

## 3. ขอบเขต

**ทำ:** PWA manifest/icons/meta/splash, SW แคชเฉพาะ asset version แบบปลอดภัย (§7),
แก้ ergonomics: `viewport-fit`, tap ≥44, safe-area ทุกขอบ, keyboard/composer, h-scroll ที่ 320px
**ไม่ทำ (เฟสนี้เด็ดขาด):** Native Android/iOS · รีโมต QR/เข้าจากเครื่องอื่น (ข้อ ข) ·
ขยาย bind ออกจาก loopback · login/auth ใหม่ · เปลี่ยน API/route เดิม · offline-first เต็มรูปแบบ
(แคชหน้า/ข้อมูล) · push notification

## 4. ไฟล์ที่จะแตะในเฟส Build (เสนอ — CEO อนุมัติก่อนแตะจริง)

| ไฟล์ | งาน |
|:--|:--|
| `templates/base.html` | `viewport-fit=cover`, theme-color (light/dark), apple/mobile meta, `<link rel=manifest>`, apple-touch-icon, ลงทะเบียน SW |
| `static/manifest.webmanifest` *(ใหม่)* | name/short_name, `display:standalone`, theme/background จาก token, icons 192/512/maskable, `start_url:"/"`, scope `"/"` |
| `static/icons/icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png` *(ใหม่)* | จาก `favicon.svg` — ห้ามใช้ SVG เดียวแทน PNG maskable |
| `static/sw.js` *(ใหม่)* + route root ใน `app.py` | SW ที่ `/sw.js` (scope `/`) พร้อม `Service-Worker-Allowed: /`; แคชเฉพาะ static versioned |
| `static/mobile.css` (+ `home.css`/`opencode.css` เฉพาะจุด) | tap ≥44 จุดที่ตกเกณฑ์, safe-area top/left/right, keyboard spacing |
| `static/offline.html` *(ใหม่, ทางเลือก B2)* | หน้า fallback เมื่อออฟไลน์/เซิร์ฟเวอร์ปิด — ต้องบอกชัดว่าเชื่อมต่อไม่ได้ ไม่แกล้งเป็นข้อมูลจริง |
| `tests/test_mobile_pwa.py` *(ใหม่)*, `tests/ui/specs/*` | contract test + Playwright/Lighthouse checks (§5) |
| `__main__.py`, การ bind/auth | **ห้ามแตะ** — loopback-only คงเดิม |

## 5. Acceptance criteria (วัดได้ — ผู้ตรวจ ≠ ผู้ทำ)

1. **จอ:** viewport 320/360/390/412/768 (+1280 regression) ทุกหน้า Home/MCP/งาน/Settings:
   ไม่มี h-scroll (`scrollWidth ≤ innerWidth`), bottom-tab ไม่บังเนื้อหา/ปุ่มล่าสุด
2. **Tap:** ทุก interactive element ที่มองเห็น ≥44×44px (วัด bounding-box ด้วย Playwright —
   ยกเว้นต้องระบุชื่อ+เหตุผล เช่น knob ใน toggle); ชิป composer และ `.mh-panel` ต้องผ่าน
   > **คำตัดสิน CEO (2026-12-27):** เกณฑ์ Tap ≥44×44px บังคับเฉพาะ layout มือถือ ≤720px ตาม
   > convention เดิมของ repo; ที่ 768/1280 (desktop layout) ให้ตรวจเฉพาะ h-scroll และ layout
   > regression เท่านั้น — ส่วน keyboard §5.5 ยัง blocked รออุปกรณ์จริง B5 ห้ามรายงานว่าผ่าน
3. **PWA installable (เท่าที่ local server ทำได้):** Lighthouse mobile ตรวจ: manifest valid,
   icon 192+512 (มี maskable), theme-color, display standalone, SW มี fetch handler,
   `start_url` โหลดได้ — บันทึกผล audit รายข้อ ไม่ใช่แค่คะแนนรวม
4. **แคชปลอดภัย:** หลังแก้โค้ดแล้วเปิดแอปใหม่ต้องเห็นเวอร์ชันใหม่ทันที (ทดสอบ: เปลี่ยนไฟล์
   static → ไม่มีของเก่าค้าง); HTML/API/POST ไม่ถูกเสิร์ฟจากแคช; ปิดเซิร์ฟเวอร์ → เห็น
   offline page ที่บอกความจริง ไม่ใช่หน้าเก่าแกล้งใช้ได้
5. **Keyboard:** เปิด composer บนมือถือ คีย์บอร์ดไม่บังช่องพิมพ์/ปุ่มส่ง, พับคีย์บอร์ดแล้ว
   layout กลับปกติ, ไม่ scroll กระโดดตอนโหลดหน้า Home
6. **Regression:** `tests/test_mobile_shell.py` + `test_mobile_home.py` + UI Playwright เดิม
   (visual/axe) ผ่าน; desktop >720px ภาพไม่เปลี่ยนโดยไม่ตั้งใจ (snapshot diff ต้องอธิบายได้)
7. **ความปลอดภัยคงเดิม:** bind `0.0.0.0`/LAN IP ยังถูกปฏิเสธเหมือนเดิม, ไม่มี route/endpoint ใหม่
   นอกเหนือ `/sw.js` + static ใหม่; SW ห้ามแคช `/api/*`, SSE (`live_events.py`), หน้า HTML

## 6. แผนทดสอบอุปกรณ์จริง (ข้อจำกัดต้องพูดตรง)

- **ข้อจำกัดจริง:** มือถือเครื่องอื่นเปิด `127.0.0.1:8766` ของเครื่องนี้ไม่ได้ (คนละเครื่อง)
  และเฟสนี้ห้ามขยาย bind — ดังนั้น "เครื่องจริง" ในเฟส ก ทำได้ 2 ทางเท่านั้น:
  (ก) เบราว์เซอร์บนเครื่อง/host เดียวกับแอป (แท็บเล็ต/มือถือจำลองบน host, Android emulator)
  (ข) **`adb reverse tcp:8766`** จากมือถือ Android จริง → มือถือเปิด `127.0.0.1:8766`
  ผ่านสาย USB — ยังเป็น loopback, เป็น secure context (SW/PWA ใช้ได้), ไม่เปิดเครือข่าย
- iOS จริง: ไม่มีทางในเฟส ก โดยไม่ขยาย bind/QR — บันทึกเป็นข้อจำกัด, รอเฟส ข;
  ใช้ Playwright/WebKit emulation แทนและระบุว่า "ยังไม่เทสต์เครื่องจริง" ห้ามเคลมเกินจริง
- ขั้นตอน: ลงทะเบียน SW → Add to Home Screen/install prompt → เปิดจากไอคอน →
  ทดสอบข้อ 1–5 → ถ่าย screenshot/video แนบหลักฐานทุกจอหลัก

## 7. ความเสี่ยงและมาตรการ

| ความเสี่ยง | มาตรการใน Build |
|:--|:--|
| แคช HTML/ข้อมูลเก่า (สถานะงาน, token CSRF) — อันตรายสุดของ SW กับ server-rendered | **Network-first หรือห้ามแคช HTML/API/POST เสมอ; แคชเฉพาะ `/static/*` ที่ versioned;** ชื่อแคชผูกเวอร์ชัน (`?v=`/STATIC_VERSION) + ลบแคชเก่าตอน activate |
| SW เก่าคุมหน้าใหม่อยู่ (skipWaiting พลาด) | ห้าม `skipWaiting`+`clients.claim` แบบดื้อ ๆ โดยไม่มีแผน rollback — ต้องทดสอบข้อ 5.4 |
| Google Fonts (cross-origin) | ไม่แคชแบบ opportunistic; ปล่อย network หรือ font-display fallback — ห้ามดึงข้อมูลผู้ใช้เข้าแคช |
| ออฟไลน์แล้วเข้าใจผิดว่าข้อมูลจริง | offline page พูดตรง + ปิดเซิร์ฟเวอร์ต้องไม่แสดงหน้าเก่า (§5.4) |
| iOS ไม่รองรับ install prompt/manifest ครบแบบ Android | apple meta + touch icon แยก; เกณฑ์ iOS แยกจาก Android (§6) ห้ามรวมเป็นผ่านข้อเดียว |

## 8. แตกงาน Build ให้ specialist (เริ่มได้หลัง D1 ผ่าน)

| รหัส | งาน | ผู้รับผิดชอบเสนอ | ขึ้นกับ |
|:--|:--|:--|:--|
| **B3-วัด** | harness วัด baseline: tap ทุกตัว, h-scroll ทุก viewport, keyboard — เก็บตัวเลขก่อนแก้ | `qa` (API Tester/Test Results Analyzer) | — เริ่มก่อน |
| **B1-PWA** | meta/theme-color, manifest, icons PNG, apple meta ใน `base.html` | `frontend-developer` + `ui-designer` | B3-วัด |
| **B3-แก้** | `viewport-fit=cover`, tap ≥44, safe-area, keyboard/composer | `ui-designer` + `frontend-developer` | B3-วัด |
| **B2-SW** | `/sw.js` root route ใน `app.py` + `sw.js` + cache policy §7 + offline page | `senior-developer` (Backend Architect รีวิว cache policy) | B1-PWA |
| **B4-เทสต์** | `test_mobile_pwa.py`, Playwright tap/h-scroll, Lighthouse installable รายข้อ, regression เดิม | `qa` (ผู้ตรวจ ≠ ผู้ทำ B1–B3) | B1–B3 |
| **B5-เครื่องจริง** | `adb reverse` + มือถือจริง: install/เปิดจากไอคอน/keyboard/แคช (§6) | `qa` + Owner เป็นผู้ยืนยันเครื่องจริง | B2-SW, B4 |

**ข้อเสนอเริ่มก่อน:** B3-วัด (baseline ตัวเลข) → B1-PWA + B3-แก้ ขนานกัน → B2-SW ทีหลังสุด
เพราะ SW คือความเสี่ยงข้อมูลเก่า (§7) และต้องมี harness จาก B3/B4 คอยจับ

## 9. หมายเหตุรอบ D1 นี้

ตรวจ `git status` ก่อนเขียน: branch `work/phase5-baseline-v2`, working tree dirty อยู่ก่อน
(แก้ 6 ไฟล์: `.gitignore`, `AGENTS.md`, `brain/*`, `config/model-prices.json`,
`config/module-registry.json` + untracked จำนวนหนึ่งรวม `solocorp_app/src/`) —
**รอบนี้แตะเฉพาะไฟล์เอกสารนี้ ไม่แก้โค้ดแอป ไม่ commit** · Build ควรเริ่มบน branch สะอาดที่ CEO กำหนด
