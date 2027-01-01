# AXIS Outreach — CMO Requirements v0.1 (CONSENT-FIRST / opt-in only)

> Phase 0 · CMO (มาร์ค) · 2026-12-21 · draft, no commit
> Authority: CEO/Owner direction 2026-12-21 — consent-first / opt-in only, no cold email; email only to people who allowed news
> Supersedes cold-outreach framing in REQS-CMO v0.1 and REQS-CMO-ZERO-STORAGE v0.1 (kept for history)
> Reads: PRD v0.2 · `AXIS-OUTREACH-ZERO-STORAGE-DESIGN-v0.1.md` · `marketing/brand.json`

**1. Consent-first CMO workflows (stateless, ephemeral, no lists stored in module)**
- Newsletter/update copy check (`outreach_check_message`): brand voice vs `brand.json` `voice.avoid`/`attributes`, honesty suffix for pre-release claims, claims/offer facts via `outreach_check_claims`, merge tags, links ≤1, opt-out/unsubscribe wording present (`opt_out_text` or versioned list), visible sender identity.
- Welcome / confirmation (double opt-in) copy check: same checks + must state what the reader signed up for and the unsubscribe path; checked as text only — the actual opt-in record lives in the ESP/human system.
- Reply triage suggestion (`outreach_reply_triage_suggest`): enum v1.0 as-is — `unsubscribe` (always top priority → human action in own ESP), `interested`, `objection`, `pricing_question`, `info_request`, `not_now`, `wrong_person`, `out_of_office`, `other`, `empty`. No enum fork; CMO "praise" maps to `other` + `needs_human_review`.
- Offer/claims pre-check before any newsletter: `outreach_check_claims(text, offer_facts)` — unmatched tokens get rewritten by the agent in its session; nothing stored.

**2. Channel caps & `outreach_consent_checklist`**
- X post/reply: ≤280 weighted; LINE: short copy, Thai-first, no link spam; opt-in email/newsletter: design z1.0 caps subject ≤80 normalized, body ≤1,200 chars / 220 words — **gap: a real newsletter runs longer** → propose `format: newsletter` flag/decision rather than bypassing the checker; never silently skip the gate.
- Proposed `outreach_consent_checklist` (text-only, pure): given email copy, return presence of sender identity, unsubscribe wording/link, privacy-notice reference, what-they-signed-up-for line, double opt-in confirmation wording, and absence of purchase-incentive/subscription-hijack wording (e.g. "คุณตกลงรับข้อเสนอจากพาร์ทเนอร์แล้ว"). No list reads, no storage.

**3. What CMO must NOT claim / promise**
- No cold-email, prospecting, discovery, scraped-lead or unsolicited LINE/FB DM copy; no "we found your business…".
- No claims of consent without ESP proof; no purchase incentives ("ให้ส่วนลดเพื่อสมัคร"), no bait-and-switch "guide → sales list", no "you agreed to partner offers" pre-ticked consent language.
- No guarantees/claims: "รับประกันผล", "รักษาโรค", "หายขาด", unmeasured numbers/10x, fake urgency, "one-click" unless ESP supports it.
- Brand positioning suggestion (honest, permission-first, one line EN + one line TH, for Owner to approve in `brand.json`): "AXIS writes only to people who asked to hear from it — consent first, unsubscribe one tap." / "AXIS ส่งเฉพาะคนที่สมัครรับข่าวสารเอง — ยินยอมก่อน ส่งถึงเฉพาะคนที่อยากรับ ยกเลิกได้ทุกครั้ง".

**4. Guardrails / AC**
- Module stores zero subscriber data: no email/contact/list fields in any tool input; unknown fields rejected; no files/logs/events; byte-identical output for identical input.
- Consent proof is owned by the ESP / Owner's systems; module is not the record and not in the send path; `verdict: pass` ≠ allowed to send.
- No auto-send/post; unsubscribe reply → human performs list removal in own ESP − module only suggests "remove in your ESP now".
- 0 invented stats, 0 invented subscription numbers; brand.json read-only, fail-closed on missing config; PRD v0.2 has no consent-first clause yet → needs an update next to this memo.
