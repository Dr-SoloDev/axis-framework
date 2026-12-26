# Task 5 Evidence: LLM Monitoring Dashboard — 2026-12-26

## Built

Single aggregation source `workers/llm_metrics.py`:
- `load_ledger()` — missing file / malformed lines → skip, never raise
- `summarize()` — windowed aggregates: overall + by_model + by_agent
  (calls, ok/failed, error_rate, latency avg/p50/p95, tokens, cost),
  top-5 errors. ts ที่อ่านไม่ออกนับว่าอยู่ใน window (ไม่ทิ้งเงียบ)
- `format_text()` / `render_html()` — terminal report + standalone HTML

Surfaces:
- CLI: `python scripts/llm-monitor.py --days 7 [--format json|html --out f]`
- App: `GET /live/llm-metrics?days=7` ใน `solocorp_app/live_events.py`
  (aggregation เดียวกับ CLI — ตัวเลขตรงกัน)

## Live result (last 7d, workers ledger)

- calls=134 ok=6 failed=128 **error_rate=95.5%** — สะท้อนช่วงก่อนแก้
  binary path / disabled models (Task #1) เป็นหลัก ไม่ใช่ช่วงปัจจุบัน
- `beam-contributor` (ตัวใหม่): 5 calls, 0% error, p95=2220ms
- Top error: `[Errno 2] No such file or directory: opencode` ×120
  → ปิดแล้วด้วย `shutil.which` ใน Task #1
- by_agent เป็น `unknown` ทั้งหมดในข้อมูลเก่า: loop runner ไม่เคยส่ง
  `agent=` (BaseAgent ส่งอยู่แล้ว). แก้ call sites แล้วใน working tree
  (daily_brief, subscription_audit, creator_daily, media_pipeline) —
  **ยังไม่ commit** เพราะไฟล์เหล่านั้นมี diff งานขนานอื่นปนอยู่
  (ตรวจด้วย `git diff -w` แล้ว: 243 insertions ไม่ใช่ของงานนี้ทั้งหมด)
  → commit แยกหลังตรวจ diff โดยเจ้าของไฟล์

## Tests

- `tests/test_llm_metrics.py`: **9 passed** (overall math, by-model/agent,
  top errors, window filter, missing ts, missing file, malformed lines,
  text/html rendering)
- `tests/test_llm_fallback.py` ร่วมด้วย: รวม **13 passed**
- Endpoint จริงผ่าน TestClient: `GET /live/llm-metrics?days=7` → 200,
  calls=134 ตรงกับ CLI เป๊ะ
- HTML dashboard generate ได้: `/tmp/opencode/llm-dashboard.html` (2.6K)

## Committed

`workers/llm_metrics.py`, `scripts/llm-monitor.py`,
`tests/test_llm_metrics.py`, `solocorp_app/live_events.py` (+ endpoint),
evidence ฉบับนี้ (force-added ตามกฎ evidence ใน AGENTS.md)
