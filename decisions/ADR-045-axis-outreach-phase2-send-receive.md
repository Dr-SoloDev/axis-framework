# ADR-045: AXIS Outreach Phase 2 — send/receive, keyed approval anchor, mailbox boundary

**วันที่:** 2026-12-20
**สถานะ:** **Proposed** — docs only (branch `feat/axis-outreach-phase2`) · ยังไม่มีโค้ด/แก้ config/commit
**Maker:** Architect (พี่ทรงศักดิ์) — subagent · **Checker:** CEO / Owner (ยังไม่ตรวจ)
**เกี่ยวกับ:** ADR-044 (module รูปร่าง + D2 data contract + D7 evolution conditions) · PRD `docs/prds/PRD-AXIS-OUTREACH-v0.1.md` (M7 FR-50…54, J-8/J-9, P2 gates, OQ-2/OQ-6/OQ-8) · `outreach/README.md` (MVP-0 contract) · Legal memo `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` (R1/R3/R5) · Sales/CMO memos · `rules/06-certification.md`
**Detailed design:** [`docs/plans/AXIS-OUTREACH-PHASE2-DESIGN-v0.1.md`](../docs/plans/AXIS-OUTREACH-PHASE2-DESIGN-v0.1.md) (ทุก schema, reason codes, ตารางเทสต์)

> เอกสารนี้ **ไม่ใช่คำแนะนำทางกฎหมาย** และยังไม่มีการส่งอีเมลจริงเกิดขึ้น — Phase 2 ถูกออกแบบไว้เท่านั้น การเปิดใช้จริงต้องผ่าน gate ใน §D8

---

## บริบท

CEO/Owner อนุมัติเริ่ม Phase 2 (send/receive) ต่อจาก MVP-0 ที่ merge แล้ว (merged MVP-0, PR #260 pending CI) โดย Phase 2 ต้องปิด **residual limitation** ของ Phase 1 (`outreach/README.md` "Honest limits": approval chain เป็นไฟล์ local ที่ไม่มี key — ผู้เขียนไฟล์คนเดียวกันลบ/เขียนใหม่ทั้ง record + event ได้) และต้องทำตาม ADR-044 D7: approval record ต้อง valid + revalidate ตอนส่ง, cap ต่อวัน, idempotency, kill switch, suppression fail-closed, inbox แยก + triage, bounce/unsubscribe → suppression, consent/counsel R5 ก่อนเปิด.

## ข้อเท็จจริงที่ใช้ตัดสิน (ตรวจ 2026-12-20)

| # | ข้อเท็จจริง | ที่มา |
|:-:|:--|:--|
| 1 | MVP-0 tool list = 14 tools, ไม่มี send/approve/fetch/network/LLM; `outreach_module_info` → `sends: false`; approval decisions เขียนได้เฉพาะ human CLI `axis_mcp/outreach/cli.py` (TTY + typed confirm) | `axis_mcp/outreach/tools.py`, `server.py`, `cli.py` |
| 2 | Approval decisions = append-only `approvals/<id>.<decision>.<seq>.json`, cross-check กับ `approval_decided` events; ผูก `draft_sha256`, `record_sha256`, `previous_decision_sha256` — แต่ **unkeyed** | `axis_mcp/outreach/store.py:1186-1475`, `outreach/README.md:232-238` |
| 3 | Gate deterministic stdlib-only, `gate_version = "1.1.0"` + bump-guard test; fail-closed; `outreach_pre_send_gate` คืน `send: false` | `axis_mcp/outreach/gate.py:21`, `tests/test_outreach_gate.py` |
| 4 | `outreach/*` gitignored ยกเว้น `README.md`; `sales/` tracked (pipeline/signals/targets/README); `sales/suppressions.json` ยังไม่มีใน repo | `.gitignore:240-241`, `ls sales/` |
| 5 | `approvals/` chain, events enum (`approval_decided` เพิ่มแล้ว) — event ห้ามมี body/email/secret | `store.py:51,138,1497`, `outreach/README.md:168-179` |
| 6 | `cryptography` ไม่ใช่ runtime dependency ของ repo (pyproject pins 7 deps; stdlib เท่านั้นสำหรับ MIT core) | `pyproject.toml:19-27` |
| 7 | Legal R5: การส่งจริงต้องมี human Thai counsel ตรวจ PDPA/email marketing + approval flow ก่อน; §2.3 opt-out → suppress ทันที; §2.5 retention เป็นข้อเสนอ | `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` §2.3, §2.5, §2.6, §4 R5 |
| 8 | PRD FR-52 เขียน unsubscribe/bounce → "proposes suppression; human confirms; never automatic"; FR-51 enum วันนี้ = `unsubscribe, objection, pricing_question, interested, info_request, other, empty` (จาก `sales_reply_triage`, external `sales-new`); OQ-6 ยังเปิด; Sales memo ระบุ enum ขาด `wrong_person`/`ooo` | `docs/prds/PRD-AXIS-OUTREACH-v0.1.md:181-187,290-292`, `REQS-SALES` §1, §3 |
| 9 | `sales-new` เป็น external pilot (`/home/drsolodev/axis-sales-mcp`), ยังไม่อยู่ registry | ADR-044 ข้อเท็จจริง 2 |
| 10 | `approval_decided` events + decision files ตรวจ tamper ได้เฉพาะ local; ไม่มี keyed/external anchor | `store.py:1200-1282`, `outreach/README.md` |

---

## การตัดสินใจ

### D1 — Keyed approval anchor: `hmac-sha256-v1` (stdlib) · key นอก repo · CLI เท่านั้นที่เซ็น

- ทุก human decision record ใหม่มี anchor line ใน `approvals/anchors.jsonl` (append-only): `alg, key_id, chain_seq, prev_anchor_sha256, approval_id, decision, decision_seq, draft_sha256, record_sha256, decision_file_sha256, mac` — `mac = HMAC-SHA256(key, canonical_json(anchor without mac))`; มี signed head `approvals/anchor-head.json` + สำเนาที่ `bus/evidence/outreach/anchor-head.json`
- Key: ไฟล์ `0600` ที่ `~/.config/solocorp/outreach/approval-keys.json` (นอก repo/นอก `outreach/`) หรือ env `OUTREACH_APPROVAL_KEY` + `_KEY_ID`; ≥32 bytes; path ใน repo / mode หลวม / key ขาด / key_id ไม่รู้จัก / key_id ใช้ซ้ำกับ material ต่าง → **fail-closed**
- **เฉพาะ human-only CLI** (`scripts/outreach_approve.py` → `anchor.py`) อ่าน key และเซ็น; MCP module (`tools.py`/`server.py`/`gate.py`/`store.py`) ห้าม import anchor/signing หรืออ่าน key (AST/import guard test) — tools never sign
- Rotate ได้ (`scripts/outreach_anchor.py`): key เก่าคงไว้ verify จน approval หมดอายุ/ถูก revoke; key หาย = approval ที่ผูก key นั้นส่งไม่ได้จน Owner re-approve
- **ไม่มี grandfathering:** approval ของ MVP-0 (unanchored) ส่งไม่ได้ (`approval_unanchored`); ต้อง request approval ใหม่ + human-keyed approve
- ทางเลือกที่ตัดออก: Ed25519 ผ่าน `cryptography` (เพิ่ม runtime dep ให้ MIT core — เก็บเป็น `alg` ในอนาคตได้), external KMS/HSM (นอกขอบเขต local-first)
- **ข้อจำกัดที่ยอมรับตรง ๆ:** same-OS-user rolling back *ทุก* ไฟล์ local (รวม evidence copy) ยังตรวจจับไม่ได้หากไม่มี external anchor — keyed chain ตรวจจับ fabrication/alteration/tail deletion เมื่อ head หรือ evidence copy อยู่; การ push head ไป Central Bus เป็น follow-up ไม่ใช่ claim ของ MVP-1

### D2 — Send path: human-triggered TTY CLI เท่านั้น (`scripts/outreach_send.py`) · ไม่มี MCP tool · ไม่มี daemon/loop

- **MCP tools คง 14 ตัวเท่าเดิม** — ไม่มี send/fetch/triage tool; agent session สั่งส่งไม่ได้
- `outreach_send.py` รับ **ทีละ approval** (ไม่มี `--all`/batch/`--yes`/env bypass), TTY + typed confirm, operator ต้องอยู่ใน `phase2.allowed_operators`
- State machine (derived จาก `sends.jsonl` append-only, ไม่แก้ draft): `approved → queued → sending → sent | failed` (+ `unknown` สำหรับ stale/ambiguous → human `resolve`); events/rows เก็บ ids/hashes เท่านั้น ไม่เก็บ body/email เต็ม
- **Revalidation ทุกครั้งก่อนส่ง** ตามลำดับ: config/flags/kill switch → anchor verify + approval valid (5 เงื่อนไข ADR-044) + ไม่ expired (72h ❓) → draft hash ตรง/ไม่ superseded/campaign ไม่ archived → gate re-run `pass` (current `gate_version`) → email_status verified → suppression fail-closed → caps → quiet hours → idempotency (`sha256(approval_id:draft_sha256:decision_seq)`) → human confirm
- **Caps/quiet hours** ใน `outreach/send-config.json`: วันละ 10 total, โดเมนละ 1, 1 attempt ต่อ approval, soft bounce limit 2 (❓proposals ทั้งหมด) · quiet hours 18:00–09:00 `Asia/Bangkok` + weekdays only (❓proposal)
- **Kill switch:** `outreach/KILL_SWITCH` marker file (มีไฟล์ = engage เสมอ, stat error = engaged) + `kill_switch.engaged` ใน config; engage ได้ทันที disengage ต้อง TTY + operator
- **Idempotency/at-most-once:** 1 accepted send ต่อ approval; `sent`/`queued`/`sending`/`unknown` → refuse; ไม่มี auto-retry; `failed` ต้อง resolve/ให้ Owner ตัดสิน; ส่ง body/subject **ตรงตาม bytes ที่ hash อนุมัติ** ไม่มี tracking pixel/link rewrite
- **Bounce/unsubscribe → suppression** §D5

### D3 — Mailbox adapter boundary: interface เดียว send + fetch · fake สำหรับเทสต์ · live เฉพาะ Owner's mailbox หลัง counsel + opt-in

- `MailboxAdapter` protocol: `preflight()`, `send(OutboundMessage) → SendReceipt`, `fetch(cursor, limit) → FetchPage`
- Adapters: `none` (default, refuse ทุกอย่าง) · `fake` (local/tests, no network) · `imap_smtp` (live; IMAP4-SSL + SMTP-SSL, app password/OAuth token จาก env หรือไฟล์ 0600 นอก repo) · `gmail_api` (OAuth) เลื่อนรอ Owner/counsel
- Secrets: **ไม่อยู่ใน repo / `outreach/` / config / logs / evidence** — env `OUTREACH_SMTP_*` / `OUTREACH_IMAP_*` หรือ `~/.config/solocorp/outreach/mailbox.env` (0600); config เก็บแค่ `adapter`, `credential_source`, `from_address`
- Live imports (`smtplib`/`imaplib`) อยู่เฉพาะ CLI modules; MCP module import graph ต้องไม่มี network libs (AST/import test); live tests หลัง `SOLOCORP_OUTREACH_LIVE=1` และ **ทดสอบส่งเฉพาะอีเมล Owner เองก่อน** (G6 self-test, บันทึกใน `sends.jsonl` + evidence, นับใน cap)
- Privacy: provider เห็น recipient/subject/body — ต้องตรงกับ privacy wording §2.7; error text กรอง secret ทิ้ง

### D4 — Reply ingest แบบ explicit pull + immutable store + deterministic triage (ไม่มี LLM/ไม่ auto-reply)

- `scripts/outreach_fetch.py pull` เท่านั้น (human-triggered, `receive_enabled` + gates; ไม่มี IDLE/webhook/schedule); IMAP read-only `BODY.PEEK[]` (ไม่ mark seen/ไม่ลบ/ไม่ย้าย); **attachments ไม่โหลด/ไม่เก็บ** (นับอย่างเดียว)
- `inbox/sync-state.json` เก็บ cursor + `UIDVALIDITY`; เปลี่ยน/พัง → `cursor_invalid` หยุดรอ human reset; `inbox/replies.jsonl` append-only, dedupe ด้วย `Message-ID` (ไม่มี → synthetic `sha256:` + flag), schema เก็บ sanitized text ≤4000 chars + `text_sha256`/`raw_sha256` + headers ที่ใช้ correlate; HTML→text, quoted/signature ตัดออก
- Thread correlation: `In-Reply-To` → `References` → เจอ `rfc_message_id`/`provider_message_id` ใน `sends.jsonl`; ambiguous/unmatched เก็บโดย `matched_send_id: null` (ไม่เดา contact)
- Triage: `scripts/outreach_triage.py` — deterministic rule table versioned + bump-guard, **ไม่มี LLM ใน module**; `prompt_injection_flag` + `injection_markers` (rule ids เท่านั้น); ข้อความ reply เป็น data ไม่ใช่คำสั่ง; no auto-reply (ตอบกลับ = draft ใหม่ผ่าน gate + approval เดิมทุกขั้น)
- **Classification enum (OQ-6) — ข้อเสนอ:** single home = `sales/reply_intents.json` (tracked, Sales-owned, read-only ต่อ outreach — แพตเทิร์นเดียวกับ `sales/signals.json` ADR-044 D2), v1.0 = ของเดิม 7 ค่า + `not_now`, `wrong_person`, `out_of_office`; `sales-new` ต้องอ่านไฟล์เดียวกันก่อนเปิดใช้; outreach **ห้ามมี hardcoded list** — ไฟล์หาย/พัง = refuse (`missing_data`) ไม่เดา; ไม่สร้างสองไฟล์ (ถ้า Sales/CTO เลือก `outreach/reply_intents.json` ก็ได้แต่ต้องเลือกทางเดียวใน PR ที่สร้างไฟล์)
- **Sales integration:** triage เขียนเฉพาะ proposal `outreach/proposals/activity-<id>.json` ที่มี payload พร้อมเรียก `sales_log_activity` (human/Sales MCP เป็นคนเรียก, `deal_ref: null` เพราะ outreach ไม่แตะ `sales/pipeline.json`); **outreach ไม่เขียน `sales/` หรือ `marketing/` เลย**

### D5 — Suppression fail-safe (reconcile PRD FR-52 กับ Legal §2.3) — ต้องให้ Owner ack

- **Decision:** deterministic opt-out (`unsubscribe` จาก rule table ของ CLI, หรือ provider hard bounce) → **append suppression ทันที** (`restrictive-only`, reason `unsubscribe_reply`/`hard_bounce`, source + message-id hash) โดย human-triggered CLI process — ไม่ใช่ MCP tool และไม่ใช่ background job; ถอนได้เฉพาะ human
- Ambiguous negative wording → `suppression_proposed` รอ human `suppress` (TTY confirm)
- เหตุผล: suppression ลดการติดต่อได้อย่างเดียวและ fail-safe ไปทางหยุด; การรอ confirm หลังมีคำขอ opt-out ชัดเจน = ยังติดต่อคนที่ขอหยุด
- **Delta จาก PRD FR-52** ("proposes; human confirms; never automatic") — ต้องให้ Owner acknowledge; ถ้า Owner ไม่รับ ให้ fallback เป็น propose-only (จะช้ากว่า Legal §2.3 — บันทึกความเสี่ยง)
- `outreach_add_suppression` tool เดิมยังอยู่ (restrictive-only, agents add ได้ ลบไม่ได้)

### D6 — Enablement gates & flags: ปิดโดย default · refuse จนครบทุกข้อ

- `outreach/send-config.json` (runtime, gitignored, human-edited, ไม่มี secret) — หาย/พัง/อ่านไม่ได้ = `send_enabled` false, `receive_enabled` false, kill switch engaged (fail-closed)
- Gates ที่ต้องมีและ CLI re-check ทุกครั้ง: **G1** legal counsel sign-off (R5 checklist §2.6), **G2** Owner-attested verified email source (OQ-2), **G3** mailbox auth (Owner mailbox เท่านั้น), **G4** clean-room sign-offs + taint list (OQ-8), **G5** approval key, **G6** Owner self-test send (ไปอีเมล Owner เองก่อน), **G7** explicit Owner opt-in + `allowed_operators`
- `outreach_send.py status --gates` / `outreach_fetch.py status` รายงาน ✅/❌ ต่อข้อพร้อม reason code แรกที่ fail; gate check ที่ error = refuse ไม่ใช่ pass
- ไม่มี auto-enable จาก env/config บางส่วน; `send_enabled: true` อย่างเดียวไม่พอถ้า gate อื่นขาด

### D7 — Data contract additions (ทั้งหมด gitignored ใต้ `outreach/*` ยกเว้น contract; ไม่มี PII tracked)

| ไฟล์ | บทบาท |
|:--|:--|
| `outreach/send-config.json` + `outreach/KILL_SWITCH` | flags/caps/gates/kill switch (ไม่มี secret) |
| `outreach/approvals/anchors.jsonl`, `anchor-head.json` | keyed anchor chain + signed head (สำเนาใน `bus/evidence/outreach/`) |
| `outreach/sends.jsonl` | send state rows (append-only): queued/started/accepted/failed/unknown/resolved + bounce markers — ids/hashes เท่านั้น |
| `outreach/inbox/replies.jsonl`, `sync-state.json`, `triage.jsonl` | reply store (sanitized), cursor, triage records |
| `outreach/proposals/activity-<id>.json` | Sales activity proposal (payload สำหรับ `sales_log_activity`) |
| `sales/reply_intents.json` (ข้อเสนอ, tracked) | canonical reply enum (Sales-owned; D4) |

- Events enum เพิ่ม: `send_refused, send_queued, send_started, send_accepted, send_failed, send_unknown, send_resolved, reply_imported, reply_triaged, suppression_proposed, activity_proposed` — events ยัง ids/hashes เท่านั้น; event เดิม `approval_decided` เพิ่ม id `anchor_sha256` ได้
- Schema/reason codes เต็มอยู่ใน spec §5, §6; retention proposal §7 (replies 12 เดือน, sends/events 24 เดือน, anchors/suppression เก็บ — ❓รอ Owner+counsel; report-only)

### D8 — CLI inventory (ไม่มี code ใน ADR นี้)

| CLI | หน้าที่ | เงื่อนไข |
|:--|:--|:--|
| `scripts/outreach_approve.py` (เดิม + `verify-anchor`) | decision + sign anchor | TTY + typed confirm + key |
| `scripts/outreach_anchor.py` (ใหม่) | `keygen/rotate/status/verify` | TTY, key นอก repo |
| `scripts/outreach_send.py` (ใหม่) | `plan/send/status/resolve/kill/gates` | TTY + typed confirm ต่อข้อความ, operator allowlist, 1 approval/ครั้ง |
| `scripts/outreach_fetch.py` (ใหม่) | `pull/status/reset-cursor` | explicit command, `receive_enabled` + gates |
| `scripts/outreach_triage.py` (ใหม่) | `run/classify/suppress/propose-activity/list` | local deterministic, `triage_enabled` |

- ไม่มี `--yes`, batch, env bypass, หรือ loop/cron/automation registration ใน MVP-1

### D9 — Tool surface unchanged

- MCP tools คง 14 ตัว; `sends: false` ยังจริงสำหรับ MCP; Phase-2 capability อยู่หลัง human CLI boundary เท่านั้น (guard test: tool list ต้องไม่มี send/approve/reject/fetch/resume/pause)

---

## ผลกระทบ (Consequences)

- **Positive:** ปิด residual limitation ด้วย keyed anchor; send path มี revalidation/caps/quiet hours/kill switch/idempotency ครบ; tools ยัง no-send/no-network; PII/secrets อยู่นอก repo; reply flow แยก inbox + proposal → ไม่มีสองความจริงกับ Sales
- **Cost/limits:** Owner ต้องทำ manual verification ของอีเมล (ไม่มี paid verifier); ส่งได้ทีละข้อความด้วยมือ; ต้องมี counsel ก่อนเปิด; key หาย = หยุดส่งจน rotate; same-user full rollback ยังตรวจจับไม่ได้หากไม่มี external anchor
- **กระทบไฟล์:** implementation PR จะแตะ `axis_mcp/outreach/{cli,anchor,tools,store,...}.py`, `scripts/outreach_*.py`, `.gitignore` (ถ้าเพิ่ม tracked contract), `sales/reply_intents.json` (ข้อเสนอ; รอ Sales/CTO), tests ใหม่, `outreach/README.md` (contract additions); **Phase 2 design นี้ไม่แตะอะไรนอกจาก docs**
- **Dependency:** เปิดใช้จริง blocked จน G1 counsel + G2 OQ-2 + G4 OQ-8 + `sales-new` อ่าน enum ไฟล์เดียวกัน
- **Downstream:** `sales-new` ต้องอ่าน `sales/reply_intents.json` (Owner/CTO follow-up); `loop_runner`/automation ไม่ถูกแตะ (ไม่มี loop ใหม่)

## ทางเลือกที่ถูกพิจารณา

| ทาง | ผล |
|:--|:--|
| **HMAC-SHA256 stdlib + CLI-only key (เลือก)** | ✅ ไม่เพิ่ม dep, MIT core สะอาด, ตรวจจับ tamper/forgery; key อยู่ 0600 นอก repo |
| Ed25519 (`cryptography`) | ❌ เพิ่ม runtime dependency; เก็บเป็น `alg` อนาคต |
| External KMS/HSM | ❌ เกิน local-first MVP-1 |
| MCP send tool | ❌ agent สั่งส่งได้ — ขัด invariant / ADR-044 / PRD |
| Send daemon/queue worker | ❌ ต้องมี scheduler/credential ใน process อัตโนมัติ; MVP-1 ใช้ human TTY CLI |
| Gmail API OAuth ก่อน | ❌ ต้องตั้ง OAuth app; IMAP/SMTP app password ง่ายกว่า — เลื่อน Gmail API |
| Enum ใน outreach (second list) | ❌ สองความจริง; เลือก `sales/reply_intents.json` เป็น home เดียว |
| Suppression propose-only ตาม FR-52 | ⚠️ ขัด Legal §2.3 (opt-out ควรหยุดทันที) — ใช้ fail-safe immediate + Owner ack |

## สิ่งที่ ADR นี้ไม่ครอบคลุม

- โค้ดจริง/การแก้ `opencode.jsonc`/config/gitignore/commit (Phase 2 implementation PR)
- App UI approve/send button (P3), LINE/Thai channels, warmup/deliverability, paid verifier, multi-sender, hosted
- การแก้ `sales-new` (external repo) และการย้าย `integrations/sellbird-thai/` (R2)
- คำแนะนำทางกฎหมาย (counsel เป็นผู้อนุมัติ R5)

## Open questions — ต้องให้ Owner/CEO ตัดสิน (ดู spec §9)

1. **OQ-2:** ยืนยัน Owner-attested manual verified source (ไม่มี paid verifier) หรือจะซื้อ external verifier?
2. **OQ-6:** ยืนยัน home ของ enum = `sales/reply_intents.json` (Sales-owned) + ค่า v1.0 10 ค่า; และให้ `sales-new` อ่านไฟล์เดียวกันก่อนเปิดใช้?
3. **OQ-8:** Owner/Legal ประกาศรายชื่อ tainted (ผู้เขียน `SELLBIRD-ANALYSIS-v0.1` + `integrations/sellbird-thai/**` + ใครก็ตามที่อ่าน Sellbird source) ก่อนเริ่ม implementation — Lead/implementer/checker ต้องไม่ tainted + เซ็น clean-room trailer
4. **Δ FR-52:** ยอมรับ suppression ทันทีเมื่อ deterministic unsubscribe/hard bounce (fail-safe) แทน propose-only?
5. **Defaults:** caps 10/วัน, 1/โดเมน/วัน, 1 attempt/approval, soft-bounce 2, quiet hours 18:00–09:00 Asia/Bangkok + weekdays, approval expiry 72h, `allowed_operators` — Owner ปรับได้ใน config
6. **Mailbox:** เริ่ม `imap_smtp` (app password) หลัง counsel + self-test ไปอีเมล Owner เอง — หรือรอ Gmail API OAuth?
7. **Retention:** replies 12 เดือน, sends/events 24 เดือน, anchors/suppressions เก็บต่อ (report-only จนกว่า Owner+counsel ยืนยัน)?

---

*ADR-045 (Proposed, docs only) — Architect; ยังไม่ผ่านการตรวจของผู้ตรวจ (maker ≠ checker) — ห้ามถือว่า Phase 2 พร้อมส่งจนกว่า gate G1–G7 + D2/D3 evidence จะครบ*
