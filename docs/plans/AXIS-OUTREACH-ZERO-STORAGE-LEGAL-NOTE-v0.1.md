# AXIS OUTREACH — ZERO-STORAGE / STATELESS ASSISTIVE DESIGN — LEGAL NOTE v0.1

> **Date:** 2026-12-21 · **Status:** 🟡 DRAFT — docs only · **ไม่ implement · ไม่ commit** · **ไม่ใช่คำแนะนำทางกฎหมาย**
> **Authority:** Owner directive (2026-12-21): redesign AXIS Outreach as zero-storage/stateless assistive design · CEO request: concise honest memo
> **Maker:** Legal — ตุลย์ (Head of Legal, Compliance & Governance) · **Checker:** CEO / Owner + human Thai counsel (when required)
> **Parents:** `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` · `docs/plans/AXIS-OUTREACH-PHASE2-LEGAL-GATES-v0.1.md` · `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-TAINT-LIST.md` · `docs/prds/PRD-AXIS-OUTREACH-v0.1.md` · `outreach/README.md` · `decisions/ADR-044-axis-outreach-module-architecture.md` (D7)
> ⚠️ **ไม่ใช่คำแนะนำทางกฎหมาย** — เอกสารนี้ไม่ตีความ PDPA/กฎหมายอีเมลการตลาดและไม่อ้างมาตราที่ไม่ได้ตรวจ ประเด็นข้อกฎหมายต้องให้ทนายไทยยืนยัน (โดยเฉพาะก่อนมีการส่งอีเมลจริงถึงบุคคลภายนอก)

---

## 1. Honest scope — what changes, what does not

### 1.1 What the zero-storage design removes

Under the proposed redesign, AXIS Outreach becomes a **local, stateless, advisory-only text checker**:
- no contact / reply / suppression stores; no `outreach/` data files, no contacts/signals/outbox/approvals/events
- no send / inbox / mailbox adapter; no credentials; no account, server, or telemetry
- no persistence of input, subject, body, or recipient anywhere (disk, logs, errors, evidence)
- no network call and no LLM call inside the module; the human copies the output and sends from their own mail client

### 1.2 Does this remove PDPA / legal exposure?

- **Honest answer: it reduces the software vendor's exposure substantially, but it does not eliminate all legal duties.**
- Personal-data law generally governs **collection, use, and disclosure** — not only storage. A local checker that reads pasted text in memory, keeps nothing, discloses nothing to the vendor, and has no accounts/server/telemetry is **likely** to mean the software vendor (SoloCorp) does not itself act as a controller/processor of the user's contact data; it is a toolmaker. This is a reasoned expectation, **not a legal conclusion** — counsel must confirm.
- **Obligations still attach to the human sender.** If the Owner uses the checker and then sends direct marketing email to real people, email-marketing / anti-spam / PDPA obligations (sender identity, opt-out, lawful basis/notice questions, accuracy, rights handling) may still apply to the **Owner as sender/controller**, regardless of the tool's zero-storage design.
- The PDPA also applies to individuals (not only companies); a business email to a named person can still be personal data.

### 1.3 What risk remains (cannot be designed away)

| Residual risk | Why it remains |
|:--|:--|
| **Transient input in memory** | Text being checked exists in process memory for the duration of the check; Python cannot guarantee zeroization. |
| **Host / assistant session logs** | If used inside an AI assistant session, the **host** (e.g., OpenCode) may store messages, prompts, and tool inputs in its own session database/logs — outside the module's control. The "zero-storage" claim is about the module; it must not be marketed as "nothing anywhere is stored". |
| **Clipboard, shell history, terminal scrollback** | If pasted via CLI args or clipboard, the OS/shell may retain it. Design must read from stdin (no body in argv) and docs should warn. |
| **OS-level swap / hibernation / crash dumps** | Outside module control; avoid intentionally persisting, do not claim forensic zero-residue. |
| **Human copy + send outside the module** | The mail client / provider receives the message and recipient address under their terms; the human is the sender. |
| **Optional AI drafting via external provider** | If the Owner's agent session uses a remote model to draft text, the prompt/content may go to that provider — this is disclosure to a processor and must be disclosed/assessed. |
| **Accidental paste of extra personal data** | Users may paste contact lists/emails into the checker; UI/docs must instruct "text only; do not paste personal data you do not need". |
| **Reliance on advisory output** | Rules are deterministic but may have false positives/negatives; no legal guarantee; human decides. |

---

## 2. Design hard rules Legal requires for any "zero-storage" claim

> Claiming "stores nothing / sends nothing" is only allowed if **all** of these hold and are evidenced by tests/code review. Missing evidence = claim blocked.

1. **No persistence of input, subject, body, or recipient** — not in files, databases, logs, error messages, stack traces, events, evidence bundles, temp files, or shell history. Return findings/reason codes only; never echo the input text.
2. **No PII fields requested or stored** — text-only checks; do not ask for or accept contact imports/CSV/recipient lists. If an email/domain is passed for syntax/domain checking, handle it in memory only and never persist. Tests must prove no output/log contains it.
3. **No network, no LLM, no telemetry inside the module** — no socket/HTTP/urllib/requests/subprocess/provider imports; no update-check/crash reporting; stdlib-only deterministic checks.
4. **No accounts, no server, no authentication, no credential handling** — no API keys, SMTP/IMAP passwords, tokens, cookies; module never reads/writes secret config.
5. **Advisory-only surface** — output states `advisory: true`, `stores: false`, `sends: false`, `network: false`, `version`; no "approved/authorized/sent" state, no approval records, no send helper, no auto-reply. The human is the sender and decision-maker.
6. **Deterministic, versioned rules** — same input → same output; `rule_version` / `gate_version` in every result; changing a rule without version bump fails a test; no model calls.
7. **Safe I/O** — read text from stdin/prompt (not command-line args), no output file option, generic error strings (`invalid_input`, `check_error`) that never include the input; disable verbose/debug payload logging; no crash-dump hook that serializes content.
8. **No background work** — no cron/daemon/watch loop; nothing runs unless the human invokes it.
9. **Honest labels** — "advisory, not legal advice"; "no data stored by this tool"; "you send from your own mailbox"; state residual host/mail-client caveats (§1.3) in README/help.
10. **Evidence** — static import/secret/PII scans + tests proving: no file writes, no socket, no logging of input, no PII in outputs, deterministic repeat, version bump guard. D2/D3 per `rules/06-certification.md`; maker ≠ checker.

**Clean-room carryover (unchanged):** `AXIS-OUTREACH-CLEAN-ROOM-TAINT-LIST.md` still applies — tainted handles remain walled to advisory/license/observed-behaviour only; per-contributor Clean-Room Sign-off (incl. Phase-2 `Clean-Room-No-Taint` addendum) required in PR + first commit trailer; repo remains **MIT**; `integrations/sellbird-thai/` stays AGPL and separate; no Sellbird code/prompts/fixtures.

---

## 3. Counsel gate G1 / P2-1 under zero-storage — recommendation

**Recommendation: the Phase 2 counsel gate (G1 / P2-1) is NOT required to release the zero-storage assistive module itself; keep it as a documented, recommended review before any real campaign by the Owner.**

| Question | Legal recommendation |
|:--|:--|
| Release a local, stateless text checker (no storage/send/network/accounts)? | **No prior counsel sign-off required as a release gate** — G1/P2-1 were preconditions for a **send path** (P2). With send/receive/storage removed, the module does not collect, use, or disclose third-party personal data; risk is low and comparable to a local spellchecker. Mark it advisory-only and "not legal advice". |
| Before the Owner sends **any real marketing email** to third parties? | **Human Thai counsel review still recommended (strongly), and Owner remains responsible as sender.** The obligations follow the act of sending, not the tool's storage. This is advisory, not a blocked gate on the module. |
| If marketing the tool/compliance checks as legally sufficient? | Have counsel review claims/wording; never state or imply guaranteed legal compliance. |
| Responsibility labels to keep in output/README | "Tool = assistive, rule-based, not legal advice; Owner = sender and data controller for anything they send; SoloCorp/vendor = software provider, receives no data by default; mail provider receives what the Owner sends." |

**Why:** gating a pure local linter behind a send-path legal sign-off adds friction without a matching processing activity; the real legal exposure shifts to the Owner's sending act, which is outside the module. Counsel sign-off is retained as the precondition **the moment** any storage, send/inbox, or network/LLM disclosure returns (§4).

---

## 4. If storage or sending returns — gates that kick back in

| If the design adds… | Legal gates that re-activate |
|:--|:--|
| **Any persistence** (contacts, emails, subject/body, reply text, logs/events with PII, raw or hashed) | Phase-1 storage contract (FR-01…FR-12, FR-55…FR-59), PII gitignored + scans, retention decision (OQ-3 / P2-3), privacy notice/rights process; **G1 / P2-1 counsel sign-off** returns before real use. **Suppression hashes** are still pseudonymous identifiers of individuals — treat as personal data until counsel says otherwise; suppression/DNC gate + minimal-record rules (P2-8, R3) apply. |
| **Send helper / mailbox / send button anything** | Full Phase 2 gates: **P2-1…P2-11** (counsel sign-off, sender identity, test-to-Owner-only first, kill switch, keyed hash-bound human approval, suppression/DNC code gate fail-closed, no auto-reply, bounce/unsubscribe fail-safe, rate caps/quiet hours, audit evidence) + ADR-044 D7 conditions + G1–G7. |
| **Inbox/reply ingest** | Phase 2 + FR-50…FR-54 (thread log, shared enum, injection flag, proposal-only triage, no auto-reply) + inbox privacy rules (plain-text excerpt only, gitignored, retention, rights). |
| **External LLM / provider / telemetry** | Disclosure to processor/cross-border assessment; privacy wording update; counsel review recommended; if it sends content or PII, treat as processing and apply G1/P2-1 + transparency. |
| **Secret handling / credentials** | Secrets outside repo (env/0600), never in logs/evidence/errors; secret scans; P2 ownership gates. |

---

## 5. Plain-language privacy wording Owner can safely say

**TH:**
> "AXIS Outreach เป็นตัวตรวจข้อความแบบรันในเครื่อง: อ่านข้อความที่คุณวางเข้าไปในหน่วยความจำ ตรวจตามกฎที่กำหนดไว้ แล้วแสดงคำเตือน — ไม่บันทึกไฟล์ ไม่เก็บ log ไม่มีบัญชีผู้ใช้ ไม่มีเซิร์ฟเวอร์ และไม่ส่งข้อมูลออก เครื่องมือนี้ไม่ส่งอีเมล คุณส่งอีเมลเองจากกล่องจดหมายของคุณ (ผู้ให้บริการอีเมลของคุณได้รับข้อความตามเงื่อนไขของเขา) ข้อความที่คุณวางควรเป็นข้อความเท่านั้น—อย่าวางรายชื่อหรือข้อมูลส่วนบุคคลที่ไม่จำเป็น ผลลัพธ์เป็นคำแนะนำ ไม่ใช่คำแนะนำทางกฎหมาย"

**EN:**
> "AXIS Outreach is a local text checker: it reads the text you paste in memory, runs fixed rules, and shows advisories — it saves no files, keeps no logs, has no accounts, no server, and sends no data out. It does not send email; you send from your own mailbox (your email provider handles what you send under their terms). Paste text only — not contact lists or personal data you don't need. Output is advisory, not legal advice."

**Do not say:** "stores nothing anywhere / 100% zero data / legally compliant / guaranteed PDPA-safe" — host/session logs, clipboard, OS, and the mail provider are outside the module. Add the caveat sentence when speaking to users: *"The checker itself keeps nothing; your chat app/host may keep session history and your email provider handles anything you send."*

---

*Legal (ตุลย์) — zero-storage legal note v0.1 · docs only · ไม่ commit · ไม่ใช่คำแนะนำทางกฎหมาย · แตะเฉพาะไฟล์นี้*
