# X Kit — AXIS Founding Testers (closed beta, 12 testers · 2 waves)

**Status:** DRAFT — approved direction (Owner chose name A; CEO approved positioning,
proof points, honesty suffix, EN post + TH reply split, cadence, guardrails).
**Owner-approved copy (verbatim, 2026-12-20, via CEO):** P1 launch copy (272 chars),
P1 TH reply, and the DM script. P3 / P5 / P6 remain templates — fill only with
real findings. **Actual posting waits for Architect's Phase 0 clean-machine 3/3
confirmation and CEO go.** Nothing here is posted, scheduled or sent.

- Event name: **AXIS Founding Testers — ผู้ทดสอบรุ่นก่อตั้ง** (option A)
- Channel: X only · Budget: 0 THB (organic) · Track: OpenCode-first (App = pre-alpha, not in launch)
- Language: English-first main post + Thai reply (P1 and wave-2 invite)
- Cadence: 3 posts/week (Mon · Wed · Fri, ~20:00 ICT), 15–20 min/day replying
- Structure: Wave 1 = Day 1–7 (6 testers) · Wave 2 = Day 8–14 (6 testers)
- CTA: join the closed wave — reply or DM, 12 slots total
- Positioning source: `marketing/brand.json` (written 2026-12-20)

## Post sequence

| Day | Post | Purpose | Main-post chars (plain / X-weighted) | Hashtags |
|:--:|:--|:--|:--:|:--:|
| 1 (Mon) | P1 launch / invite | recruit wave 1 | 272 / 272 | 1 |
| 3 (Wed) | P2 demo / proof | show brief → file + SHA-256 | 269 / 273 | 1 |
| 5 (Fri) | P3 tester-talk 1 | real wave-1 findings only | 247 / 247 (template) | 1 |
| 8 (Mon) | P4 wave-2 invite | 6 slots left | 258 / 260 | 1 |
| 10 (Wed) | P5 build-in-public | what broke / Phase 0 status | 254 / 254 (template) | 1 |
| 12 (Fri) | P6 tester-talk 2 / recap | lessons + next step | 248 / 249 (template) | 2 |

X-weighted counts use the standard 1/2-char weighting (EN + Thai are weight 1).
P3/P5/P6 are templates: **recount after filling placeholders** and keep ≤280.
Every post carries the honesty suffix (short form inline, full form in reply 1).

**Full honesty suffix (reply 1 of every post, approved wording; setup line updated 2026-12-20 after Phase 0 clean-clone 3/3):**
> Pre-release. E1 (outside-human test) not passed yet — that's what this beta is for.
> App is pre-alpha and not in this launch. Setup: run python3 scripts/setup-outside.py
> after cloning (shipped 2026-12-20; verified on a clean clone on our team machine; no outside human test yet).

---

### P1 — Launch / invite (Day 1) · 272 chars plain / 272 weighted · 1 hashtag · **approved by Owner via CEO 2026-12-20** (posting waits for Architect Phase 0 clean-machine 3/3 + CEO go)

```
AXIS Founding Testers — 12 slots for devs running local coding agents.

AXIS Framework: a local-first AI org (CEO + Content/CFO/CTO/Legal agents) that turns briefs into real files you verify with SHA-256.

Pre-release: E1 outside test not passed yet. DM to join. #OpenCode
```

**Reply 1 — TH (for Thai builders):** 215 chars plain / X-weighted ~215 · **approved by Owner via CEO 2026-12-20**
```
หาคนนอก 12 คนทดสอบ AXIS Founding Testers — brief ออกเป็นไฟล์จริง ตรวจ SHA-256 ได้ ทำงานกับ OpenCode ข้อมูลอยู่บนเครื่องคุณ คีย์ของคุณเอง ยัง pre-release (E1 ยังไม่ผ่าน — beta นี้มีไว้เพื่อสิ่งนั้น) 0 บาท DM มาได้เลย
```
**Reply 2 —** full honesty suffix.

---

### P2 — Demo / proof (Day 3) · 269 chars plain / 273 weighted · 1 hashtag

Attach ONLY a real artifact (real output file or its SHA-256 / `verify.sh` output).
Never a mock, never a screenshot with keys, usernames or local paths.

```
Chatbots say "done". AXIS writes a file.

Brief → CEO → department agent (Content, CFO, CTO…) → real file + SHA-256 you can re-check with verify.sh. Data stays local; your key.

Pre-release; E1 outside test not passed yet. github.com/Dr-SoloDev/axis-framework #OpenCode
```

**Reply 1 —** full honesty suffix.

---

### P3 — Tester-talk 1 (Day 5) · template, 247 chars with placeholders · 1 hashtag

Fill ONLY with real Wave-1 findings (no invented quotes, no paraphrase presented as a quote).

```
Day 5, wave 1 testing.

What worked: [1 real finding, e.g. a brief became a real file + SHA-256].
What broke: [real issue, e.g. config paths still machine-specific].
6 slots left for wave 2 — reply or DM. Pre-release; E1 not passed. #BuildInPublic
```

**Reply 1 —** full honesty suffix.

---

### P4 — Wave-2 invite (Day 8) · 258 chars plain / 260 weighted · 1 hashtag

```
6 of 12 slots left — AXIS Founding Testers, wave 2.

Local-first AI org on your machine: CEO agent → departments → real files you verify with SHA-256. OpenCode + your own key. 0 THB.

Pre-release; E1 (outside-human test) not passed yet. DM to join. #OpenCode
```

**Reply 1 — TH wave-2 line:**
```
เหลือ 6 ที่นั่งสำหรับ wave 2 ของ AXIS Founding Testers — ทดสอบออร์ก AI บนเครื่องคุณ với OpenCode 0 บาท ยัง pre-release (E1 ยังไม่ผ่าน) DM มาได้เลย
```
**Reply 2 —** full honesty suffix.

---

### P5 — Build-in-public (Day 10) · template, 254 chars with placeholders · 1 hashtag

State only what Architect actually confirmed (Phase 0 path fix). No ETA promises.

```
Build-in-public, day 10.

What broke: [real issue, e.g. config had machine-specific paths].
Fix in progress: [Phase 0 status, only what Architect confirmed].
Nothing claimed until it runs on an outside machine.

Pre-release; E1 not passed. #BuildInPublic
```

**Reply 1 —** full honesty suffix.

---

### P6 — Tester-talk 2 / recap (Day 12) · template, 248 chars with placeholders · 2 hashtags

Count only what really happened (files, hashes, testers who actually ran a brief).

```
Day 12 — wave 2 closing.

What 12 testers did: [real count only, e.g. N briefs → N files + SHA-256].
What's next: [real next step, e.g. E1 write-up + fixes].

Pre-release; E1 not passed until the outside test is written up. #OpenCode #BuildInPublic
```

**Reply 1 —** full honesty suffix.

---

## DM script (qualified testers) — **approved by Owner via CEO 2026-12-20** · sent manually by a human only after Phase 0 clean-machine 3/3 + CEO go (no auto-send)

**Qualify (3 questions, no more):**
1. Which OS are you on? (Linux / macOS / Windows)
2. Do you already have OpenCode installed, and do you run a local coding agent?
3. What brief would you want to test? (e.g. a content piece, a budget check, a legal review)

**Slot confirm (only after all 3 answered and a slot is open):**
> You're in — AXIS Founding Testers, Wave [1/2], slot [n]/12.
> 14 days, 0 THB, OpenCode only. It's pre-release: E1 (outside-human test) isn't
> passed yet, the App is pre-alpha and not part of this. Config setup: after cloning,
> run python3 scripts/setup-outside.py (shipped 2026-12-20; verified on a clean clone
> on our team machine — still no outside human test).
> What you get: a short runbook, 1:1 support in DM, and your findings go into the
> E1 write-up (your name only with written consent).
> Are you OK with those terms? If yes I'll send the runbook next.

**Not a match (no slot, keep it short):**
> Thanks — this wave needs people already on OpenCode on their own machine.
> I've noted you for the next wave when the App is out of pre-alpha. Nothing to
> do now; I won't message again unless you ask.

**Opt-out / stop (immediate):**
> Understood — you're out, no follow-up. Thanks for the time.

**Rules for DMs:** never ask for or accept API keys in DM; never share another
tester's logs or paths; never promise E1 will pass, a timeline, or a price;
stop contact the moment someone opts out.

## Five guardrails (from the approved proposal)

1. **Launch gate** — Wave 1 cannot truly run until Architect confirms the Phase 0
   path fix. If it isn't confirmed, move Day 1; don't recruit people who can't test.
2. **Honesty suffix on every post** (inline + reply 1). The OpenCode path is the
   "explorer track" = qualitative feedback that does **not** close E1; never imply
   E1 closes. App stays out of this launch.
3. **No tester quote/screenshot without written consent**; never show keys,
   usernames or local paths.
4. **12 slots only** — no waitlist or overbooking; DM script states pre-release,
   no warranty, 0 THB.
5. **No post goes out without Owner approval**; nothing is auto-posted or scheduled.

## Reply triage notes (maps to `cmo_reply_triage` categories)

| Category | Human action on X |
|:--|:--|
| `interested` | Run the 3-question DM qualify; offer a slot only if open (12 max). |
| `question` | Answer plainly first (what it is, what it is not); then the CTA. |
| `objection` | Answer with evidence (repo, real hash, honest limits); never overclaim. |
| `not_now` | Note for wave 2 / later; no follow-up unless they ask. |
| `opt_out` | Stop contact immediately; record do-not-contact. |
| `complaint` | Escalate to CMO/Head before replying; short apology + fix. |
| `auto_reply` | No reply needed. |
| `other` | Read fully; classify or escalate. |

## Before Wave 1 (still needed)

- ~~Owner/CEO: `brand.json` name~~ → resolved 2026-12-20: name = "AXIS Framework".
- ~~Owner/CEO: approve P1 copy + TH reply + DM script~~ → resolved 2026-12-20;
  posting still waits for Architect Phase 0 clean-machine 3/3 + CEO go.
- Architect: confirm Phase 0 path fix (clean-machine 3/3) → sets the real Day 1 date.
- P4–P6 copy (P4 is written, not yet approved; P5/P6 are templates) need Owner/CEO
  review before their days; P3/P5/P6 filled only with real findings, recounted ≤280.
- Content/copywriter: confirm P3/P5/P6 placeholder owners (who fills them, from
  which evidence) and recount after fill.
- Metrics after launch go to `marketing/metrics.json` (X channel) — real numbers only.
