# Task 6 Evidence: Prompt Versioning + A/B Framework — 2026-12-26

## Built

- `prompts/registry.json` — versions with sha256 (source of truth).
  Seed: `ceo@v1` = `profiles/ceo/SOUL-COMPACT.md`
  sha256 `72718abe…db894`, status stable, active.
- `workers/prompt_registry.py`:
  - `resolve_prompt()` — verify sha256 ก่อนใช้เสมอ, mismatch = fail-closed
  - `register_version()` — คำนวณ sha จากไฟล์จริง, ห้าม overwrite version เดิม
  - `activate()` — verify ปลายทางก่อนสลับ active
  - `verify_all()` — ตรวจทุก version + active ต้องลงทะเบียนอยู่จริง
  - `assign_variant()` — deterministic bucket `sha256(exp:session) % 100`,
    weights ต้องรวม 100, session เดิมได้ variant เดิมเสมอ
- `scripts/prompt-admin.py` — list / verify / register / activate / assign
  (activate เตือนให้เปลี่ยน `{file:}` ใน opencode.jsonc ให้ตรงกัน —
  ฝั่ง OpenCode agents ไม่ได้อ่าน registry โดยตรง)
- Measurement wiring:
  - `llm_provider.think(..., prompt_version=...)` → บันทึกใน token-ledger
    ทุก path (success/timeout/generic) ผ่าน `_record_call`
  - `llm_metrics` เพิ่ม `by_prompt_version` (แยก A/B จากข้อมูลจริง)
  - ข้อจำกัดที่บันทึกตรง ๆ: เส้นทาง HTTP สำเร็จ (`think_http` ผ่าน
    opencode_http_client) ไม่เขียน token-ledger อยู่แล้วตั้งแต่ต้น —
    การวัด A/B จึง completeness สูงสุดบนเส้นทาง subprocess/loop-runner

## Live end-to-end proof

```
resolve_prompt("ceo")            → v1, sha 72718abe4039…
assign_variant(ceo-ab-1, ses_task6_smoke, 50/50) → v1 (deterministic)
think(..., prompt_version="ceo@v1") → "OK"
ledger ล่าสุด: prompt_version=ceo@v1, agent=ceo-smoke, ok=True
llm-monitor --days 1 → by prompt version: ceo@v1 1 call 0.0% |
                       unversioned 7 calls 28.6%
prompt-admin verify  → VERIFY OK
```

## Tests

`tests/test_prompt_registry.py` (+ metrics tests เดิม):
- register คำนวณ sha จริง, duplicate version ถูกปฏิเสธ
- ไฟล์ถูกแก้หลังลงทะเบียน → resolve/activate fail-closed ทันที
- activate สลับ active ได้, verify_all สะอาดเมื่อถูกต้อง
- assignment: deterministic, สัดส่วน 1,000 sessions อยู่ใน 400–600 ต่อ variant,
  weights รวมไม่เท่า 100 ถูกปฏิเสธ
- metrics: by_prompt_version แยก v1/v2/unversioned ถูกต้อง,
  `_record_call` บันทึก prompt_version จริง

ผลรวม: **22 passed** (registry 13 + metrics 9)

## Production Prompt Hardening — ทั้ง 6 tasks

| # | Task | Status |
|---|------|--------|
| 1 | Fix binary path + remove disabled models | done |
| 2 | Compact CEO prompt (86% smaller) | done |
| 3 | Prompt caching ttl=30m (live verified) | done |
| 4 | Retry + exponential backoff | done |
| 5 | Monitoring dashboard (CLI/HTML/API) | done |
| 6 | Prompt versioning + A/B framework | done |
