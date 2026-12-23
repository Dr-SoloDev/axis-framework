# ADR-046 / ADR-047 — Owner Approval Record (2026-12-23)

- **Owner (L5):** Dr.solodev — ✅ อนุมัติตามข้อเสนอ A1–A8 (2026-12-23, ผ่าน CEO question)
- **Checker (maker ≠ checker):** CEO (เทอโบ) — ✅ ตรวจ + บันทึก (2026-12-23)
- **Maker:** Architect (พี่ทรงศักดิ์) — subagent (docs only, ไม่มี code/config)
- **Status:** ADR-046 → **Accepted** · ADR-047 → **Accepted**
- **Branch:** `feat/axis-outreach-phase2` @ `7993128` — commit docs only, **ไม่ merge `main`** (baseline window: ห้ามแตะ head/runtime/config จนถึง `2026-12-28T00:00Z`)

## เอกสารที่อนุมัติ (sha256 หลังแก้ไข)

| ไฟล์ | sha256 |
|:--|:--|
| `decisions/ADR-046-axis-outreach-zero-storage.md` | `a41026ae35654eada4f14d8a140c78046374b6d9c6d9faf0c80c201832535b59` |
| `decisions/ADR-047-axis-outreach-consent-first.md` | `0475313704d0f10a7f06608739c45ac8100f08aba0010bf315cc020050602e09` |

## Owner dispositions (A1–A8)

| # | เรื่อง | คำตัดสิน |
|:-:|:--|:--|
| **A1** | ทิศทาง ADR-046 (stateless zero-storage) + ADR-047 (consent-first / opt-in only) | ✅ รับทิศทาง |
| **A2** | 5th tool `outreach_consent_checklist()` — static no-input/no-storage | ✅ อนุมัติ (-static no-input) · consent labels `consent_record_not_checked` / `consent_verification:"outside_module"` ทุก response · attestation keys (`consent=true`, `subscribed=true`) → reject `invalid_data` |
| **A3** | ชื่อ tools prefix `outreach_` | ✅ `outreach_module_info`, `outreach_check_message`, `outreach_check_claims`, `outreach_reply_triage_suggest`, `outreach_consent_checklist` |
| **A4** | `sales/reply_intents.json` | ✅ ฝัง enum constant ใน module + drift test (ไม่มีไฟล์ tracked ใหม่) |
| **A5** | กฎตรวจข้อความ (caps/links) | ✅ คงเหมือน gate v1.1.0 (body ≤220 words · links ≤1 · claims = warn) · bump `check_version` → 1.2.0 (consent flags) |
| **A6** | README path · `shared_services` · disabled by default | ✅ คง `outreach/README.md` (เขียนใหม่) · คง `shared_services` · คง disabled จนกว่า QA + Owner ตรวจ |
| **A7** | PR #261 | ✅ ปิดเป็น superseded (ไม่ merge, ไม่ cherry-pick) + removal PR บน `main` แยก หลัง window |
| **A8** | ตรวจรับ ADR (maker ≠ checker) | ✅ CEO ตรวจ + Owner ลงนาม = Accepted · ไม่อนุมัติ enable จนกว่าจะมี D2/D3 evidence |

## เงื่อนไขแนบ (มีผลต่อขั้นถัดไป)

1. **Zero code/config change now** — ทุกการแก้โค้ด/config (ปิด PR #261, removal PR, tests, module registry) ทำ **หลัง `2026-12-28T00:00Z`** (baseline window; runtime pinned `412f4ab`, repo head ต้องไม่ขยับ)
2. **ไม่ enable module** หลัง merge จนกว่าจะผ่าน D2/D3 evidence (maker ≠ checker)
3. Owner/CEO sign-off นี้ **ไม่ใช่ legal advice** — human Thai counsel review ยังแนะนำก่อนส่งแคมเปญจริงครั้งแรก (ตาม ADR-047 D4)
4. เอกสารประกอบ (PRD v0.2/v0.3 + plans/notes ที่อ้างใน ADR) commit ไปพร้อมกันเป็น docs package เดียวกัน — PRD v0.3 ยังคงสถานะ draft (ยังไม่ใช่ release plan)

## Next (หลัง 2026-12-28T00:00Z)

- ปิด PR #261 (superseded) · เปิด docs PR ไป `main` (ADR-046/047 Accepted + เอกสารประกอบ)
- CTO removal PR estimate ~2–3 focused days: ลบ storage/CLI, `gate.py` pure, 5 tools, tests + zero-storage test, doc counts
- E1 baseline report flow ตามเดิม (ไม่กระทบ)

---
*CEO (เทอโบ) · 2026-12-23 · Owner approval per A1–A8*
