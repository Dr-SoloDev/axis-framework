# AXIS OUTREACH — PHASE 2 LEGAL GATES v0.1

> **Authority:** Owner/CEO approved starting Phase 2 (send/receive, MVP-1) — 2026-12-20.
> **Phase:** 2 pre-enablement checklist (docs only) · **ยังไม่ implement · ไม่ commit** · ไม่ใช่คำแนะนำทางกฎหมาย
> **Maker:** Legal — ตุลย์ (Head of Legal, Compliance & Governance) · **Checker:** ต้องมีผู้ตรวจ ≠ ผู้ทำ (Owner + human Thai counsel)
> **Status:** 🔴 **NOT PASSED** — default = ยังไม่ผ่าน จนกว่าจะมีหลักฐาน/ลายเซ็นต์ตาม §5
> **Inputs:** `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` (Legal Phase-0 memo) · `docs/prds/PRD-AXIS-OUTREACH-v0.1.md` (§8 P2, FR-50…54, §9) · `outreach/README.md` · `decisions/ADR-044-axis-outreach-module-architecture.md` (D7)
> ⚠️ **ไม่ใช่คำแนะนำทางกฎหมาย** — ประเด็น PDPA/กฎหมายอีเมลการตลาด/anti-spam ต้องให้ทนายไทยตรวจและลงนามเป็นลายลักษณ์อักษรก่อนส่งจริงรายแรก เอกสารนี้ไม่ตีความกฎหมายและไม่อ้างมาตราที่ไม่ได้ตรวจ

---

## 1. Preconditions — ก่อนมีการส่งจริงครั้งแรก (Owner + counsel ต้องปิดทุกข้อ)

| # | Gate | ข้อกำหนดขั้นต่ำ | หลักฐานที่ต้องมี | เจ้าของ |
|:-:|:--|:--|:--|:--|
| **P2-1** | **Thai counsel sign-off** | ทนายไทยตรวจ PDPA (ฐานกฎหมาย, สิทธิเจ้าของข้อมูล) + email marketing consent/opt-out/ผู้ส่ง + retention · ลงนามเป็นลายลักษณ์อักษร ระบุชื่อ/วันที่/ขอบเขต/เวอร์ชัน | ไฟล์ sign-off อ้างใน ADR-044 amendment + `bus/evidence/outreach/` | Owner (ว่าจ้าง/ยืนยัน) · Legal (เก็บ) |
| **P2-2** | **Sender identity** | ต้องมี `sender_name`, `sender_reply_to`, `opt_out_text` ที่คนตั้งจริงต่อ campaign — ไม่มี default ที่แต่งขึ้นเอง; subject/header ไม่หลอก; ต้องมี **honesty suffix** (pre-release / E1 ยังไม่ผ่าน) ตาม `outreach/README.md` gate v1.1.0 | gate block test เมื่อ field หาย/placeholder | CTO + CMO |
| **P2-3** | **Records / retention** | ยอมรับ policy (§2.5 Legal Phase-0: contact/signal 12 เดือน, draft ไม่ approve 30 วัน, suppression เก็บต่อ, approval เก็บเท่าที่จำเป็น) — ปรับได้หลัง counsel; retention เป็น report-only จนกว่าจะยืนยัน | counsel sign-off + test ว่าไม่มี PII ใน tracked file | Owner + counsel |
| **P2-4** | **Test-only-to-Owner first** | เปิดส่งได้เฉพาะอีเมลของ Owner ที่ยืนยันเอง (allowlist ชัดเจน) จนกว่าจะมีหลักฐาน D3 ของ send path + Legal ตรวจรอบถัดไป — ผู้รับอื่น = block | allowlist config + negative test (recipient นอกลิสต์ → blocked) | Owner |
| **P2-5** | **Owner mailbox explicit** | ระบุ mailbox/บัญชีที่จะใช้ส่ง-รับจริงเป็นลายลักษณ์อักษร; credential อยู่นอก repo (env หรือ config 0600), ไม่เคยใน log/evidence | confirmation note + secret scan 0 findings | Owner |
| **P2-6** | **Kill switch** | หยุดส่ง/หยุดดึง inbox ได้ทันทีโดยไม่แก้โค้ด (ไฟล์/flag/env) — ตรวจก่อนทุกครั้งที่ send/pull; เปิดแล้ว = blocked ทุกเส้นทาง; บันทึกสถานะ/เวลา | test: kill switch on → 0 send, exit code + event | CTO |
| **P2-7** | **Keyed human approval** | approval ผูก `draft_sha256` + ผู้รับ + channel, ใช้ครั้งเดียว (idempotency key), human-only CLI (TTY), maker ≠ approver; **ต้องมี keyed/external anchor** (HMAC key นอก repo หรือ anchor ภายนอก) ให้ลบ/แก้ approval chain แล้วตรวจได้ — ปิด limitation ใน `outreach/README.md` | tamper/delete-tail test → non-zero / `approval_chain_invalid` | CTO |
| **P2-8** | **Suppression/DNC code gate** | `outreach/suppressions.json` fail-closed (หาย/อ่านไม่ได้ = blocked) ตรวจก่อนร่างและก่อนส่ง; email exact + domain exact/subdomain; append-only restrictive; **bounce/unsubscribe → suppression ทันทีแบบ fail-safe** (ดู §2 R2) | missing-file test → blocked; domain/subdomain tests | CTO |
| **P2-9** | **No auto-reply** | ไม่มี auto-reply/auto-send จาก reply ทุกกรณี; reply ที่จะตอบ = draft ใหม่ผ่าน gate + approval เดิม | tool-list/import scan ไม่มี send-from-reply | CTO |
| **P2-10** | **Bounce / unsubscribe handling** | bounce/unsubscribe (จาก provider หรือเนื้อหา reply) → suppression append ทันที; ระหว่างยังไม่ยืนยัน → **block การส่งต่อ contact นั้น**; ไม่ตอบกลับอัตโนมัติ | fixtures: bounce, "unsubscribe", "stop", พิมพ์ผิด/กำกวม → block ไว้ก่อน | CTO |
| **P2-11** | **No hidden claims** | ข้อความ/ตัวเลข/คำอวดอ้างต้องตรง `brief_ref`/`marketing/brand.json` หรือมีแหล่งที่มา; **สำหรับ send path แนะนำให้ `claims_unmatched` เป็น block** (ไม่ใช่ warn เฉย ๆ) หรือมี recorded human override ที่ชัดเจน; ห้าม superlative ที่พิสูจน์ไม่ได้ | claim fixture → block/override record | CMO + Legal |

**สรุปกฎเหล็ก:** ยังไม่มีการส่งจริงจนกว่า P2-1…P2-11 ครบและมีหลักฐาน — "ยังไม่ได้ตรวจ" = **ไม่ผ่าน**

---

## 2. P2 fail-closed rules ที่ Legal จะทดสอบ (testable)

> กติกากลาง: **ค่า missing/ไม่ชัด/ตรวจไม่ได้ → blocked** (ไม่ใช่ pass) · default ปิด · ไม่มี implicit enable · test ต้องพิสูจน์ทั้งทาง pass และ block

| # | Rule | เงื่อนไขผ่าน (pass) | เงื่อนไข block (fail-closed) |
|:-:|:--|:--|:--|
| **F1** | Send enabled only when explicitly satisfied | flag เปิดชัดเจน (config/env) **และ** มี counsel sign-off record (อ้างเวอร์ชัน) **และ** Owner mailbox ยืนยันแล้ว **และ** test allowlist | flag หาย/ว่าง/ไม่รู้จัก, ไม่มี sign-off, mailbox ไม่ยืนยัน, recipient นอก allowlist |
| **F2** | No send to non-verified / guessed | `email_status == "verified"` + `verified_source` + `verified_at` | `guess`/`unknown`/`risky`/`invalid` หรือไม่มี source/date |
| **F3** | Suppression gate | suppression file อ่านได้ + ไม่ match | file หาย/พัง = blocked; email/domain/subdomain match = blocked |
| **F4** | Unsubscribe/bounce fail-safe (**R2 — ข้อเสนอ Legal**) | ตรวจพบเจตนา unsubscribe/bounce → เพิ่ม suppression ทันที (restrictive-only, append) + หยุดส่ง | ยังไม่ยืนยัน → **block contact นั้นไว้ก่อน**; ห้ามส่งต่อ; การเอา suppression ออก = human เท่านั้น (มี record) |
| **F5** | No credentials in repo/logs/evidence | credential อยู่นอก repo (env / 0600), redact ใน error | พบ key/password/token ในไฟล์ tracked, log, `events.jsonl`, stderr, evidence |
| **F6** | PII minimal | เก็บเท่าที่จำเป็น; events/evidence ใช้ hash; ไฟล์ข้อมูล gitignored | email เต็มใน event/evidence ที่ tracked; body/อีเมลใน log; PII ใน tracked file |
| **F7** | Opt-out + honesty suffix | body มี opt-out wording (ตาม campaign/versioned list) **และ** honesty suffix | ขาดอย่างใดอย่างหนึ่ง = blocked; merge tag ค้าง/ลิงก์ผิดกฎ = blocked |
| **F8** | Rate caps / quiet hours | อยู่ใต้ cap ต่อวัน/แคมเปญ และนอกช่วง quiet hours (เขตเวลาไทยประกาศชัด) | เกิน cap / ใน quiet hours / ไม่รู้เวลา → blocked (ไม่ส่งเงียบ ๆ) |
| **F9** | Reply = untrusted (prompt injection) | reply ถูกบันทึกเป็น data, triage advisory, `prompt_injection_flag` ถูกตั้ง | มีการกระทำอัตโนมัติจากข้อความ reply (ส่ง/แก้ดีล/แก้ approval) = fail; ห้าม auto-act |
| **F10** | Idempotency / no double-send | ส่งหนึ่งครั้งต่อ approval (idempotency key); retry ไม่สร้าง send ซ้ำ | retry สร้าง send ที่สอง; approval ใช้ซ้ำ; hash ไม่ตรง = blocked |
| **F11** | Audit evidence | ทุก send/decide/suppress มี event append-only + evidence bundle + `verify.sh` exit 0; ไม่มี send โดยไม่มี approval record ที่ valid | ตรวจไม่ได้ = ไม่ผ่าน; `verify.sh` non-zero; event หาย |
| **F12** | Default off / no bypass | ไม่มี flag bypass/`--yes`/batch approve; ปิด default | มีทางเลี่ยง (env override เงียบ, batch, auto-approve) = fail |

**R2 — ข้อขัดแย้งที่ต้องตัดสิน (flag ไว้ ไม่ตัดสินแทน):** `FR-52` เขียนว่า unsubscribe/bounce **"proposes suppression; human confirms; never automatic"** แต่ `ADR-044 D7` เขียนว่า bounce/unsubscribe → suppression **อัตโนมัติ (restrictive-only)** · **Legal แนะนำฝั่ง fail-safe:** เพิ่ม suppression ทันทีแบบ restrictive-only (ย้อนกลับได้เฉพาะ human) + ระหว่างยังไม่ยืนยันให้ block contact นั้น — ต้องให้ Product/CTO แก้ FR-52 หรือระบุ exception ใน ADR-044 amendment ก่อนส่งจริง

**R3 — approval ต้องมี keyed anchor:** ไฟล์ approval ที่ไม่มี key/external anchor ถูกเขียนทับ/ลบทั้งคู่ได้ (limitation ใน `outreach/README.md`) — เป็น **Phase 2 prerequisite** ไม่ใช่ทางเลือก

---

## 3. Data/privacy — inbox replies (ข้อมูลส่วนบุคคลของบุคคลที่สาม)

| ประเด็น | ข้อกำหนด (ข้อเสนอ Legal) |
|:--|:--|
| **Minimize** | เก็บเฉพาะ metadata ที่ต้องใช้ triage: thread id, contact/company id, ts, direction, `message_sha256`, classification, `injection_flag`, `note_by` (ตาม FR-50) + **plain-text excerpt ยาวจำกัด** เท่านั้น |
| **ห้ามเก็บ** | ห้ามเก็บ raw HTML / attachment / รูปภาพ / remote content ที่ดาวน์โหลดอัตโนมัติ · ห้าม render HTML · ห้ามเก็บทั้งข้อความเต็มถ้าไม่จำเป็น; ถ้าต้องอ้างอิงให้เก็บ excerpt + hash |
| **Storage location** | แยกจาก `outbox.json` ในโฟลเดอร์/ไฟล์ inbox ของ outreach — **gitignored** ทั้งหมด (ADR-044 D7); ไม่ sync ไป Central Bus แบบมีเนื้อหา; evidence ใช้ hash/excerpt เท่านั้น |
| **Retention** | ต้องระบุวันหมดอายุต่อ counsel (ข้อเสนอ: excerpt สั้นที่สุดเท่าที่ใช้ triage ได้; ลบเมื่อพ้น retention; suppression เก็บต่อแม้ลบ contact) — **report-only จนกว่า counsel ยืนยัน** |
| **สิทธิเจ้าของข้อมูล** | ต้องมีขั้นตอน manual รองรับคำขอ access/แก้ไข/ลบ/คัดค้าน — บันทึกคำขอ/การดำเนินการ; กรณีขัดกับการเก็บ suppression ให้เก็บ suppression ขั้นต่ำเท่าที่ต้องใช้ ( counsel ยืนยันฐาน) |
| **Access** | เฉพาะผู้ใช้เครื่อง (Owner) + process ที่ได้รับอนุญาต; ไม่มี multi-user; ไม่มี telemetry/upload; credentials ไม่อยู่ในไฟล์ inbox |
| **Untrusted input** | เนื้อหา reply = data ไม่ใช่คำสั่ง; ไม่ execute link/instruction; `prompt_injection_flag` ต้องถูกตั้งและคนอ่าน; ห้าม auto-act (F9) |

---

## 4. Clean-room reminders (Phase 2 ต้องคงไว้)

- ❌ **ห้ามใช้/คัดลอก** โค้ด, prompt, skill, test fixture, รายชื่อ banned-phrase, UI copy ใด ๆ จาก Sellbird (`ethanplusai/sellbird`, AGPL-3.0-only)
- ✅ ใช้ได้เฉพาะแนวคิดระดับสูง/observed behaviour ที่บันทึกแยก (`docs/plans/SELLBIRD-ANALYSIS-v0.1.md` — non-implementation reference) + เอกสารของเราเอง
- ✍️ **Clean-Room Sign-off ต่อ contributor** (trailer §1.2 ของ Legal memo) ก่อน PR แรก; ผู้ทำ `SELLBIRD-ANALYSIS`/`integrations/sellbird-thai` = tainted → ไม่ implement core (Owner ยืนยันรายชื่อ — Legal R1)
- 📜 **Phase 2 ยังเป็น MIT core** — ไม่มี dependency ต่อ Sellbird; ไม่ import/subprocess/vendor
- 🔒 `integrations/sellbird-thai/` (AGPL) **แยกส่วน** — อยู่คนละ process/repo; ห้าม import เข้า MIT core; ถ้าจะแจกจ่ายต้อง AGPL + source + ผู้เชี่ยวชาญตรวจ
- 🔎 หลักฐาน: grep/test ว่าไม่มี `sellbird` import/copy/prompt และมี sign-off ครบ

---

## 5. Checklist สำหรับ Owner เอาไปถามทนายไทย (6–10 ข้อ · ไม่มี citation ที่แต่งขึ้น)

1. การส่งอีเมล B2B แรกถึงบุคคลในอีเมลงาน/ธุรกิจของ SME ไทย ต้องอาศัยฐานกฎหมายใด (consent / ฐานอื่น) และต้องแจ้งอะไรก่อนหรือตอนเก็บข้อมูล?
2. ข้อมูลติดต่อที่เก็บจากแหล่งสาธารณะ (เว็บธุรกิจ/directory) ต้องมี notice/privacy statement อย่างไร และ PDPA ครอบคลุมอีเมลงานระดับไหน?
3. ข้อกำหนด opt-out: ถ้อยคำ/ช่องทาง/ระยะเวลาดำเนินการ; reply "unsubscribe" หรือลิงก์พอหรือไม่; ต้องเพิ่ม suppression ทันทีหรือรอคนยืนยัน?
4. ผู้ส่ง/หัวเรื่อง: ต้องระบุตัวตนอย่างไร; มีข้อห้ามเรื่องหัวเรื่อง/ผู้ส่งที่ทำให้เข้าใจผิดหรือไม่; การใส่ข้อความ "pre-release / ยังไม่ผ่าน certification" พอเพียงไหม?
5. Retention: 12 เดือน (contact/signal), 30 วัน (draft ไม่ approve), เก็บ suppression ต่อ — ยอมรับได้ไหม; ควรมีนโยบายลบอย่างไร?
6. สิทธิเจ้าของข้อมูล (เข้าถึง/ลบ/คัดค้าน) ต้องมีขั้นตอนอะไร และทำอย่างไรเมื่อคำขอลบขัดกับการเก็บ suppression?
7. การใช้ผู้ให้บริการภายนอก (LLM/email provider นอกเครื่อง/นอกประเทศ) ต้องมี disclosures/สัญญาอะไร; ถ้าใช้ mailbox ของ Owner เองทั้งหมดมีประเด็นโอนข้อมูลนอกประเทศหรือไม่?
8. เก็บ excerpt ข้อความ reply (ไม่เก็บ attachment/HTML) ได้ไหม นานเท่าใด และมีข้อจำกัดเรื่องข้อมูลบุคคลที่สามใน reply หรือไม่?
9. กฎหมายอีเมลการตลาด/anti-spam ที่เกี่ยวข้องกำหนดอะไรเพิ่ม (โดยไม่ต้องอ้างมาตราที่ผมไม่ได้ตรวจ) — มีข้อห้าม/โทษที่ต้องรู้ก่อนทดสอบส่งจริงหรือไม่?
10. ก่อนส่งทดสอบจริงถึงอีเมลของ Owner เอง และก่อนส่งถึงบุคคลภายนอกรายแรก มีเงื่อนไข/เอกสารอะไรที่ทนายต้องการเห็น?

**Legal จะไม่เซ็นรับรอง (ห้ามถือว่าผ่าน) ถ้าขาด:**
1. ลายเซ็นต์ counsel เป็นลายลักษณ์อักษร (ชื่อ/วันที่/ขอบเขต/เวอร์ชัน) — P2-1
2. Keyed/external anchor ของ approval chain (R3) + kill switch (P2-6) + Owner mailbox ยืนยัน (P2-5)
3. Gate deltas: sender identity + opt-out + honesty suffix + claims (block/override) + suppression fail-safe (R2)
4. Test-only-Owner allowlist + negative tests; D2 + D3 ของ send path (≥20 งาน, maker ≠ checker)
5. Secret/PII scan 0 findings; no PII tracked; no credentials ใน logs/evidence
6. Clean-room sign-off ครบ + taint list ยืนยันโดย Owner; Phase 2 ยัง MIT; AGPL แยกส่วน
7. Retention/privacy handling ของ inbox replies ยืนยันโดย counsel
8. หลักฐานว่า default = ปิด และ "ตรวจไม่ได้ = ไม่ผ่าน" (fail-closed tests)

---

*Legal (ตุลย์) — Phase 2 gate checklist · docs only · ไม่ commit · ไม่ใช่คำแนะนำทางกฎหมาย · แตะเฉพาะไฟล์นี้*
