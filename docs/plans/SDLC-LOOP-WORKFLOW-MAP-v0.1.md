# WORKFLOW SPEC: SDLC Loop — as-is map → to-be sequence

> **Version:** 0.1 · **Status:** Draft (ยังไม่ผ่าน Reality Checker)
> **Author:** Workflow Architect (@workflow-architect) · **Date:** 2026-12-08
> **Input:** `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` (Product draft, ประตู G0–G8) + เทมเพลต `docs/templates/loop/`
> **Scope:** เอกสารแมปเท่านั้น — ไม่แก้โค้ด ไม่รันระบบ ไม่แตะ production ไม่ตัดสินคำถามเปิดแทน Owner
> **Owner of the loop (to-be):** CEO (intent/coordinate) · CTO (technical gates) · QA/CyberSec (checkers) · Owner (production gate)
> **สัญลักษณ์:** ✅ ยืนยันจาก repo/ดิสก์ · 🟡 มีบางส่วนหรือมีของแต่ไม่ผูกกับลูป · ❌ ไม่มี · ❓ ไม่มีหลักฐาน (ไม่เดา)

---

## 0. บทสรุปผู้บริหาร

วันนี้ AXIS **ยังไม่มีลูป SDLC ครบวง** — สิ่งที่มีคือ **ท่อส่งตรง (linear path) ที่มีประตูไม่เท่ากันแต่ละช่วง**: intake มี dispatch record, test มี CI gate, deploy มี SOP แต่ไม่มี gate บังคับ, review ไม่มีประตูเลย, monitor มีแค่ heartbeat ไม่มี baseline และไม่มีทางกลับมาเป็น intent ใหม่

หลักฐานสรุป:

- `intent.md`, `Axis.md`, `agent.md` และ audit trail ของลูป **ยังไม่มี instance จริงสักไฟล์** — มีแต่เทมเพลต (grep `INT-20` เจอแค่เทมเพลตและเอกสาร Product)
- coverage gate ขัดกันเอง 2 เกณฑ์ (CI ใช้ `--threshold=9`, SOP-04 ใช้ ≥80% + QA sign-off) — บันทึกไว้แล้วใน `decisions/ADR-029-rules-sop-logic-conflicts.md` X4/X5 แต่ยังไม่มีคำตัดสิน → **✅ ตัดสินแล้ว 2026-12-08:** X4 (Owner) = ยึด 9% เป็นพื้นบังคับก่อน ยกระดับทีละโมดูลผ่าน ADR; X5 (CEO) = `/deploy` ต้องเรียก QA gate มาตรฐานเดียวกับ CI (implement `23eedcc` แล้ว)
- deploy ของจริงคือ `git push` + restart process ในเครื่อง ไม่มี staging/production แยก ไม่มี human approval ที่บันทึกได้ และ rollback ยังไม่เคย rehearsal (ไม่มีหลักฐาน rehearsal ใน repo นอกจากข้อเสนอในเอกสาร Product)
- monitor มีของจริง (`bus/verdicts/*.jsonl`, watchdog model-health, `axis-status` MCP) แต่ไม่มี baseline/alert threshold และไม่เชื่อม incident → intent ใหม่
- automation ที่มีอยู่ (loop_runner 6+ loops, pipeline_executor L4, agent worker, auto-orchestrator, mirror hook) **ยังไม่ผูกกับประตู G ใด** และ pipeline_executor currently นับ task ที่ล้มเหลวเป็น PASS ใน verdict log (ดู §6 G1)

ข้อสรุปต่อ Owner ในเชิงลำดับ: **ห้ามเปิดให้ลูปวิ่งเอง** จนกว่า (1) เกณฑ์ coverage/QA จะเหลือมาตรฐานเดียว (2) rollback เคยรันจริงพร้อม RTO (3) มี audit trail ต่อ intent (4) มี baseline monitoring ที่ calibrate แล้ว → **✅ 2026-12-08:** ข้อ (1) มีคำตัดสินแล้ว (X4/X5); ข้อที่เหลือยังต้องสร้างหลักฐานต่อ

---

## 1. ขอบเขตและแหล่งหลักฐานที่อ่าน

| หมวด | ไฟล์/โฟลเดอร์ที่อ่าน |
|:--|:--|
| กฎ | `rules/INDEX.md`, `01-receive` … `06-certification` |
| SOP | `sop/INDEX.md`, `SOP-01-dispatch`, `SOP-02-escalation`, `SOP-03-handoff`, `SOP-04-deploy`, `SOP-05-incident`, `SOP-06-certification` |
| ตัวตนทีม | `AGENTS.md`, `CLAUDE.md`, `profiles/cto/cto.md` + ทีม CTO 8 specialist, `profiles/10-qa/SOUL.md`, `config/departments.json` |
| คอนฟิก | `opencode.jsonc` (agents, commands, permissions, mcp, certification block) |
| Automation | `loop_runner/` (`main`, `runner`, `verdict_log`, loops: `pipeline_executor`, `brain_merge`, …) |
| Workers | `workers/auto_qa_gate.py`, `workers/qa_signoff_gate.py`, `workers/sop_compliance_check.py`, `workers/aar_generator.py`, `workers/handoff_confirm.py`, `workers/token_ledger.py` |
| สคริปต์ | `scripts/restart-mcp.sh`, `scripts/start-services.sh`, `scripts/restart-solocorp.sh`, `scripts/validate-opencode-config.py`, `scripts/validate-soul-profiles.py`, `scripts/session-bootstrap.py` |
| CI/หลักฐาน | `.github/workflows/ci.yml`, `bus/evidence/`, `bus/verdicts/`, `bus/dispatch/`, `bus/queue/`, `docs/STATUS.md`, `docs/runbooks/registry-schema-rollback.md`, `decisions/ADR-029-rules-sop-logic-conflicts.md` |
| CTO MCP | `axis_mcp/cto/server.py`, `modules/qa_module.py`, `modules/engineering_module.py`, `modules/architect_module.py` |

> ไม่มีหลักฐาน branch protection ของ GitHub ใน repo (ค้นแล้วไม่พบ) → ระบุว่า ❓ ไม่มีหลักฐาน ไม่เดาว่าเปิดหรือปิด

---

## 2. Actors จริงในระบบวันนี้

| บทบาท | ตัวจริงใน roster (หลักฐาน) | ทำอะไรในลูปวันนี้ |
|:--|:--|:--|
| Owner (Dr.solodev) | มนุษย์ — L5 (`rules/01-receive.md`) | brief, อนุมัติ production แบบ ad-hoc, publish approval ของ content |
| CEO (เทอโบ) | `axis-ceo` / `ceo-turbo` (`opencode.jsonc`) | รับ brief, dispatch, mirror check, อนุมัติ L4 |
| COO (กิจ) | `02-coo` + MCP `coo` (`config/departments.json`) — L3 gatekeeper | daily ops, handoff governance (rules enforced by busd) |
| Product (โปรดัค) | MCP `product`, D1–D3 (`docs/STATUS.md` §3) | เขียน PRD/plans — ไม่มีบันทึกว่าเป็น checker ของ intent |
| CTO (เวคเตอร์) | MCP `cto` D2 (`docs/STATUS.md` §3) | technical gate owner; ครอบ Engineering/QA/CyberSec/Design/NetEng (`config/departments.json`) |
| QA (คิวเอ) | function ใต้ CTO (`10-qa`), ทีมมี Reality Checker ฯลฯ (`profiles/10-qa/SOUL.md`) | รันเทสต์, D3 checker, ไม่มี gate ผูกใน deploy command |
| CyberSec (ซาย) | function ใต้ CTO (`17-cybersec`) | ไม่มีหลักฐาน security review ที่ประตูใดใน pipeline จริง |
| Engineering (ช่างฟูล) | function ใต้ CTO (`07-engineering`) | เขียนโค้ดผ่าน agent/subagent, commit, push |
| DevOps/SRE | ไม่มี head แยก — มี `sre`, `devops-automator`, `incident-response-commander` เป็น specialist ในทีม CTO (`profiles/cto/cto.md`) | restart script, rollback runbook บางส่วน → **✅ Q11 2026-12-08: CTO รับผิดชอบรวม · SRE นำ app/busd · DevOps นำ config/MCP · IC ประสานเมื่อเกิดเหตุ** |
| Loop Runner | cron ทุก 30 นาที (`docs/ARCHITECTURE.md`) | รัน loops L1–L4, เขียน verdict |
| Pipeline Executor | `loop_runner/loops/pipeline_executor.py` trust L4 | dequeue → ยิง hermes/claude CLI → เขียน artifact |
| busd | `central_bus/main:app` port 8099 | audit, handoff enforcement, queue |

---

## 3. As-is: เส้นทางที่เกิดขึ้นจริงวันนี้

```
[A] Session path (งานหลักจากแชท)
 Owner brief → CEO → /pipeline หรือ /workspace / dispatch → Head → specialist → code → pytest → commit/push
                                                                                  │
[B] Queue path (อัตโนมัติ)                                                          │
 bus/queue/{high,normal,low}.jsonl → pipeline_executor (ทุก 30 น.) → hermes/claude CLI → bus/projects/<id>/artifacts/<trace>.txt
                                                                                  │
[C] Loop path (cron)                                                               ▼
 loop_runner main (single-flight) → brain_auto_commit / brain_merge / media_daily / news_daily / subscription_audit / daily_brief → bus/verdicts/<date>.jsonl
                                                                                  
[D] Deploy path
 /deploy command = validate-soul-profiles → auto_qa_gate (threshold 9) → commit     (opencode.jsonc)
 SOP-04 = pull → pytest → QA sign-off gate → build → validate → smoke → commit/push → report   (ไม่ถูกเรียกโดย /deploy)

[E] Runtime path
 git push → restart scripts / restart-mcp.sh → host respawn (ต้อง reconnect MCP เองหลัง kill)

[F] Monitor / incident path
 watchdog (model health ทุก 5 น.) · axis-status (read-only 7 sources) · SOP-05 severity → fix → QA → deploy · ไม่มี postmortem artifact ใน bus
```

---

## 4. ตาราง as-is mapping: กิจกรรมจริง → ประตู G0–G8

| ประตู | กิจกรรมจริงวันนี้ (หลักฐาน) | เจ้าของจริง | ผู้ตรวจจริง | หลักฐานที่มี | สถานะ |
|:--:|:--|:--|:--|:--|:--:|
| **G0** Intake | Owner brief ผ่าน CEO session; `/pipeline` (`opencode.jsonc` commands) ส่งต่อ Product; `SOP-01` dispatch เขียน `bus/dispatch/YYYY-MM-DD/CMD-NNN-*.json` + queue | CEO | Product (ตามสเปก) — ไม่พบ record ว่า Product อ่านกลับ | dispatch CMD JSON, queue JSONL, `bus/dispatch/confirmations/` | 🟡 ไม่มี `intent.md` |
| **G1** Intent | `/triage` → `auto_triage_agent.py`; `auto_orchestrator` plugin; handoff confirmation (SOP-03, `workers/handoff_confirm.py`, busd `/v1/handoff`) | CEO / orchestrator function | ไม่มีผู้ตรวจ intent จริง | confirmation records `bus/dispatch/confirmations/` | 🟡 ไม่มี success signal gate |
| **G2** Spec | PRD 11 ไฟล์ใน `docs/prds/`; Product MCP (D1–D3) | Product | CTO + CyberSec (ตามสเปก) — ไม่พบ sign-off record | PRD ไฟล์ `.md` | 🟡 ไม่มี spec template/version approval |
| **G3** Plan | 36 ไฟล์ใน `docs/plans/`; `architect_pipeline_define` persist phase sequence ใน `cto.db` (`axis_mcp/cto/server.py:103–116`) | Engineering / CTO | Product traceability + CTO feasibility (ตามสเปก) — ไม่พบ record | plan `.md`, pipeline definition ใน cto.db | 🟡 ไม่มี AC→test mapping gate |
| **G4** Build | OpenCode agent/subagent เขียนโค้ดบน feature branch (ปัจจุบัน `feat/sellbird-thai-dashboard`); `build` agent มีสิทธิ์เต็มยกเว้น deny list (`opencode.jsonc`) | Engineering | QA (รับเข้า test) — ไม่บังคับ | commits, working tree, `engineering_register_artifact` (T MCP) | 🟡 ไม่มี PR/self-test gate |
| **G5** Test | `pytest tests/ central_bus/tests/`; CI 3 jobs (`.github/workflows/ci.yml`); `auto_qa_gate --threshold=9` เขียน `bus/evidence/<date>/qa-gate-*.json`; `qa_run_test` (allowlisted suite จริง) | Engineering/QA | QA + CI | CI artifact, qa-gate JSON, `.coverage.json`, `central_bus/content/qa_results/` | 🟡 gate มีแต่เกณฑ์ขัดกัน |
| **G6** Review | ไม่มีประตู code review ในเส้นทาง deploy; `engineering_code_review` เป็น stub (`not_implemented`); Reality Checker ใช้เฉพาะ D3 certification | QA (ตามสเปก) | Reviewer engineer + CyberSec — ไม่มีกลไก | ไม่มีหลักฐาน review record | ❌ ไม่มีประตู |
| **G7** Deploy | `/deploy` (3 ขั้น) หรือ SOP-04 แบบ manual; production = เครื่องนี้ (`solocorp`, busd :8099, MCP ผ่าน host); restart ด้วย `scripts/restart-mcp.sh` / `start-services.sh` | Engineering | Owner/CEO (ประตู production ตามสเปก) — ไม่มี approval record | `bus/evidence/qa-signoff/` (2 record จาก 2026-07-20 เท่านั้น), git history | 🟡 SOP มี command ไม่ทำตาม |
| **G8** Monitor | `loop_runner` verdicts รายวัน; watchdog model-health ทุก 5 นาที; `axis-status` read-only; SOP-05 severity/response | SRE/monitor | CEO (รายงาน) · Owner (หนักมาก) | `bus/verdicts/*.jsonl` (ล่าสุด 2026-12-08), model-health log | 🟡 ไม่มี baseline/alert |

**กิจกรรมที่ไม่อยู่ในลูป (แยกออกมา ไม่รวมเข้าลูป):**

| กิจกรรม | หลักฐาน | เหตุผลที่ไม่อยู่ในลูป |
|:--|:--|:--|
| brain_auto_commit / brain_merge | `loop_runner/loops/brain_*.py` | บำรุงหน่วยความจำ ไม่ใช่ deliverable ของ intent |
| Content publish + human approval | publish gate + approval record SHA (ARCHITECTURE.md, `central_bus/content/`) | ลูปของ content แยก มี gate ของตัวเอง |
| Certification D1–D4 | `rules/06-certification.md`, `profiles/CERTIFICATION-REGISTRY.md` | คุณภาพของ agent ไม่ใช่ของ intent หนึ่งใบ |
| Session bootstrap/summary | `scripts/session-bootstrap.py`, `session-summary.py`, `/bootstrap`, `/summary` | ความจำ session |
| Department ops (sales/finance/web3/sellbird ฯลฯ) | MCP servers ตาม `opencode.jsonc` | งานปฏิบัติการของแผนก ไม่ผ่าน SDLC loop |
| agent_worker_service | `docs/STATUS.md` §5 | cron ปิดอยู่ (4,429 รอบไม่มีงาน vs 1 รอบมีงาน) |

---

## 5. Handoff contracts ที่มีจริง (as-is)

| จุดส่งต่อ | Payload | Success/failure response | Error handling | Timeout | Recovery | สถานะสัญญา |
|:--|:--|:--|:--|:--|:--|:--:|
| CEO → Head | SOP-01 dispatch JSON (`bus/dispatch/`), queue `high/normal/low` | confirmation `acknowledged / need_clarify / rejected` (SOP-03) | reject = ส่ง payload ใหม่; clarify = ตอบเพิ่ม | deadline → auto-escalate (SOP-01 §5) | re-dispatch | 🟡 มี contract แต่ `rules/01-receive.md` §4 ยังขัดกับ SOP-03 (ADR-029 X12) |
| Head → Specialist | subagent tool (permission `ask`) หรือ `/workspace` | ไม่มี schema มาตรฐาน | ไม่มี | ไม่มี | ไม่มี | ❌ ไม่มี contract |
| pipeline_executor → CLI | prompt string → `hermes chat -q … --yolo` หรือ `claude --dangerously-skip-permissions -p` | output string; **ถ้า CLI ล้มจะคืนสตริง `ERROR: …` แล้วถูกนับเป็น PASS** | fallback hermes → claude | 300 s / 120 s | ไม่มี retry | ❌ fail-open (ดู §6) |
| MCP → busd | HTTP JSON + `X-API-Key` | HTTP status; dept keys scoped (send as self, read own mailbox, ack as recipient) | 401/403 | ไม่ระบุในเอกสาร | retry โดย caller | ✅ `central_bus/tests/test_handoff_auth.py` |
| Loop → verdict log | JSONL (`bus/verdicts/<date>.jsonl`) | PASS/FAIL/SKIP/NOT_DUE | telemetry write fail = stderr ไม่ทำ loop พัง (`verdict_log.py`) | ไม่มี | ไม่มี | ✅ append-only |

---

## 6. ช่องว่าง (Gaps) แยกตามประตู

### G0–G1 (Intake/Intent)
- ❌ ไม่มี `intent.md` จริงสักใบ (ค้น `INT-20` พบแค่เทมเพลต/เอกสาร Product) → ลูปไม่มีกุญแจหลัก (intent id) ให้ผูกทุกอย่าง
- ❌ ไม่มีผู้ตรวจ intent (Product ถูกกำหนดในสเปกแต่ไม่มีกลไก/บันทึก)
- ❌ ไม่มี success signal ที่วัดได้บังคับใช้ (SOP-01 กล่าวถึง acceptance criteria แต่ไม่มี validator)
- 🟡 `pipeline_executor` trust L4 ยิง CLI ด้วย `--yolo` / `--dangerously-skip-permissions` โดยไม่มี maker≠checker ใด ๆ
- ❌ **Fail-open:** ถ้าไม่มี CLI หรือ CLI ล้ม `_dispatch()` คืนสตริง `ERROR: …`; `run()` ห่อเป็น `"✅ pipeline_executor ran N tasks"` → `runner.execute()` บันทึก `success=True` และ `infer_verdict()` (ขึ้นต้น ✅) คืน `PASS` ใน `bus/verdicts` (หลักฐาน: `pipeline_executor.py:60–105`, `runner.py:21–33`, `verdict_log.py:49–57`)

### G2 (Spec)
- ❌ ไม่มี spec template/version/approval ref (Product เขียน PRD แบบอิสระ; ไม่มี Change Log มาตรฐาน)
- ❌ ไม่มี security section บังคับและไม่มี CyberSec sign-off record
- ❌ PR ไม่ได้อ้าง spec version (ไม่มีกลไก)

### G3 (Plan)
- ❌ ไม่มีแผนเทสต์ที่ผูก AC→test ก่อน fix
- ❌ ไม่มี rollback note บังคับใน plan
- 🟡 `architect_pipeline_define` persist ได้จริงแต่ไม่มีใครใช้ขับลูป (ไม่ใช่ gate)

### G4 (Build)
- 🟡 CTO MCP `engineering_build_backend/frontend` และ `engineering_code_review` คืน `not_implemented` (`docs/STATUS.md` §4, `axis_mcp/cto/modules/engineering_module.py`) → build gate ฝั่ง MCP ยังเป็น stub (งาน build จริงเกิดจาก agent ในแชท)
- ❌ ไม่มี PR/evidence bundle บังคับ; working tree มัก dirty จาก session ก่อน
- ❌ ไม่มี self-test ก่อนส่ง QA

### G5 (Test)
- 🚩 **เกณฑ์ขัดกัน:** CI `/deploy` ใช้ `auto_qa_gate --threshold=9`; SOP-04 บังคับ QA sign-off ที่ ≥80% (CONDITIONAL 70–79%) — `ADR-029` X4 ระบุเป็น L5 รอ Owner → **✅ Owner ตัดสิน 2026-12-08: ยึด 9% เป็นพื้นบังคับก่อน ยกระดับทีละโมดูลผ่าน ADR; วันนี้ยังไม่ขึ้น 80%**
- ❌ `qa_signoff_gate.py` มีจริงแต่ไม่ถูกเรียกใน `/deploy` (ADR-029 X5) และมีหลักฐานแค่ 2 record (2026-07-20) → **✅ CEO ตัดสิน 2026-12-08: `/deploy` ต้องเรียก QA gate มาตรฐานเดียวกับ CI ไม่ข้ามเงียบ ๆ (implement `23eedcc` แล้ว)**
- ❌ ไม่มีข้อบังคับ red→green และไม่มี locked-test policy / flaky quarantine
- 🟡 CI test step เป็น `continue-on-error: true`; ด่านตัดสินจริงคือ auto_qa_gate ที่รัน pytest ซ้ำ (ยัง fail-closed ผ่านตัว gate)
- ✅ CI matrix มี app-smoke 3 OS + config-lint strict

### G6 (Review)
- ❌ ไม่มีประตู review เลยในเส้นทางหลัก (ไม่ใช่แค่ไม่มี automation)
- ❌ `engineering_code_review` ไม่รีวิวอะไร (stub)
- ❌ CyberSec ไม่มีจุดเข้าร่วมใน G5/G6

### G7 (Deploy)
- 🟡 SOP-04 ครบในกระดาษ แต่ `/deploy` command ทำแค่ validate + coverage 9% + commit
- ❌ ไม่มี human approval ที่บันทึกได้สำหรับ production (precedent มีเฉพาะ content publish approval)
- ❌ ไม่มี artifact hash verification ตอน deploy
- ❌ ไม่มี post-deploy smoke ใน command
- ❌ rollback มีแค่ `git revert HEAD` ใน SOP-04 + runbook `registry-schema-rollback.md`; **ไม่เคย rehearsal** (ไม่มีหลักฐานบันทึก RTO)
- 🟡 MCP restart ไม่ auto-reconnect: หลัง `restart-mcp.sh --yes` ต้อง `opencode api post …/connect` เอง (`docs/STATUS.md` §5)
- ❌ ไม่มี staging/production แยก → deploy คือ push ขึ้น main ของเครื่องตัวเอง

### G8 (Monitor)
- 🟡 มี heartbeat/verdict แต่ไม่มี baseline metric ต่อ service, ไม่มี alert threshold, ไม่มี error budget/SLO ที่ผูกกับลูป
- ❌ ไม่มี postmortem artifact ใน `bus/` (ค้นแล้วไม่พบ) แม้ SOP-05 กำหนด
- ❌ ไม่มี incident → intent ใหม่ (ลูปไม่ปิด)
- ✅ watchdog model-health + `axis-status` 7-source เป็นฐาน observability ที่ใช้ได้

### ช่องว่างระดับระบบ (ไม่ใช่รายประตู)
- ❌ ไม่มี audit trail ต่อ intent (`bus/evidence/sdlc-loop/` ไม่มีอยู่จริง)
- ❌ ไม่มี per-intent cost ledger (มีแค่ daily cap `SOLOCORP_LLM_DAILY_*` ใน `workers/token_ledger.py`)
- ❌ ไม่มี retention policy ของ evidence/verdicts (Q12 เปิดอยู่) → **✅ Q12 Owner ตัดสิน 2026-12-08: เก็บ 90 วัน + ระบบแจ้งเตือนก่อนลบ (7 วัน/1 วัน, จำนวน/ขนาด, เลือกเก็บต่อหรือลบ) — implement report-only tool 2026-12-15 (`scripts/evidence-retention.py`); การลบจริงยังเปิด ❓**
- 🟡 automation 6+ ตัว (loop_runner, agent worker, auto-orchestrator, mirror hook, handoff confirm, CTO MCP qa/pipeline tools) ทำงานแยกกัน **ไม่มีจุดใดรู้จัก intent id**
- ❌ ไม่มี workflow registry 4 มุมมองใน repo (เอกสารนี้เป็นเอกสารแมปใบแรก)

**Failure classes ที่ as-is ครอบจริง:**

| ชั้น | มีหลักฐาน | ช่องว่าง |
|:--|:--|:--|
| validation | ✅ permission model, registry validate, config-lint | ไม่มี validator ของ intent/spec/plan |
| timeout | ✅ subprocess timeout ใน executor (300/120 s) | timeout ไม่ถูกนับเป็น FAIL ใน verdict |
| transient | 🟡 fallback hermes→claude | ไม่มี retry policy กลาง |
| permanent | ✅ brain_merge raise, registry downgrade refusal | executor กลืน error เป็นสตริงสำเร็จ |
| partial | ❌ | ไม่มีแนวคิดงานบางส่วน/completed-with-issues |
| concurrent | ✅ single-flight lock ของ loop_runner, flock | ไม่มี lock ต่อ intent |
| (ชั้นที่ 7 ไม่ได้ระบุชื่อใน SOUL ของบทบาทนี้) | ❓ | ระบุ "ไม่มีหลักฐาน/ไม่ระบุ" แทนการเดา |

---

## 7. To-be: ลำดับที่ปลอดภัยที่สุด 5 ระยะ

> หลัก: **ลูปวิ่งเองไม่ได้จนกว่าเทสต์ hook rollback และ audit จะเชื่อถือได้** ระยะ 1–3 ไม่เปลี่ยนพฤติกรรมระบบ (manual + เอกสาร + rehearsal) ระยะ 4 automate ทีละ transition ระยะ 5 จึงเปิด production loop
> ไม่ตอบคำถามเปิดแทน Owner; ระยะใด зависитจากคำถามข้อไหนดูคอลัมน์สุดท้าย

| ระยะ | ชื่อ | ทำอะไร (อิง as-is) | ยังไม่ทำ | Exit criteria (หลักฐานขั้นต่ำ) | ประตูที่ปิดได้ | คำถามที่กระทบ |
|:--:|:--|:--|:--|:--|:--|:--|
| **1** | Baseline + intent skeleton | รับเทมเพลต `intent/spec/plan/axis-memory` เป็น artifacts ของงานใหม่; ตั้ง `bus/evidence/sdlc-loop/<intent-id>/transitions.jsonl` (append-only, เขียนด้วยมือ); ผูก intent id กับ dispatch CMD เดิม | automation ใด ๆ; ไม่แตะ loop_runner | intent จริง 1 ใบ G0→G8 เขียนด้วยมือ มี transition ครบ 9 ประตู + dispatch/PR/evidence อ้างอิงทุกใบ; diff ระบบ = 0 | G0, G1 (artifact), audit | **Q4** (ที่เก็บ), **Q8** (repo ไหนก่อน) |
| **2** | Test trust | ตัดสินเกณฑ์ coverage เดียว (ปิด ADR-029 X4/X5 ก่อน); ประกาศ test-lock + red→green; ผูก `qa_signoff_gate` หรือ `auto_qa_gate` เข้า `/deploy` ตามที่ตัดสิน; เก็บ evidence bundle มาตรฐาน | ยังไม่ deploy เอง; ยังไม่แตะ production | bug จริง 1 ตัวแก้แบบ red→green พร้อม locked test; `/deploy` เรียก gate เดียวสอดคล้อง SOP-04; ADR ที่ปิด X4/X5 อัปเดตสถานะ | G5 เต็มขึ้น | **Q4**, **Q5** (ถ้าให้ CyberSec block), Q9 (path ย่อ) |
| **3** | Rollback trust | เขียน runbook rollback ใน `docs/runbooks/` 3 เส้น: (a) profiles/config deploy (b) MCP restart+reconnect (c) app/busd restart; **rehearse บนงานทดลอง** จด RTO + exit code; มอบหมาย DevOps/SRE owner ชัด | ยังไม่ให้ลูป deploy เอง | rehearsal ≥1 ครั้งต่อเส้น มี output จริง เวลาที่ใช้ และหลักฐานว่า state กลับได้; ทุกเส้นมี owner ที่ชื่อได้ | G7 (rollback พร้อม) | **Q2** (ใครสั่งฉุกเฉิน), **Q11** (DevOps/SRE สังกัด) |
| **4** | Manual loop + automate ทีละ transition | วิ่ง G0→G8 ด้วยมือบน 1 intent จริง พร้อม human ที่ G7; แล้ว automate เฉพาะ transition ที่มี (a) hook test (b) maker≠checker (c) audit entry (d) วิธี rollback ของ automation นั้น | ยังไม่ปล่อยทั้งลูป; ยังไม่เปิด G7/G8 อัตโนมัติ | 1 รอบ manual ครบวงปิดด้วย intent ใหม่จาก monitor (หรือปิดพร้อมเหตุผล); ต่อ transition ที่ automate: test ของ hook แดงก่อน เขียวก่อนเปิด; จำนวน transition ที่ automate = N โดย N เพิ่มทีละ 1 | G2–G6 ตาม transition | **Q9** (small change path), **Q10** (reviewer pool), **Q7** (Axis.md cadence) |
| **5** | Production loop | เปิด baseline monitoring 7 วัน + alert threshold ต่อ service; G7 เป็นประตู human เสมอ; incident → intent ใหม่เป็นเส้นทางเดียว | ไม่มีข้อยกเว้นให้ hotfix bypass โดยไม่ postmortem | baseline 7 วันมีตัวเลข, alert ยิงจริง 1 ครั้ง, incident จริง 1 ครั้ง → intent ใหม่ผูกกับใบเก่า; Owner+CEO อนุมัติเปิด | G8 ปิดลูป | **Q1** (baseline), **Q3** (cost/intent), **Q6** (hotfix), **Q12** (retention) |

> **✅ 2026-12-08:** X4, X5 และ Q1–Q12 มีคำตัดสินแล้ว (รายละเอียดต่อท้ายแถวใน §8 · ฉบับเต็ม `SDLC-LOOP-FOUNDATION-v0.1.md` §11 และ `SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` §2.2/§6) · แผน 5 ระยะยังคงเดิม; ข้อที่ยังเปิด (การเข้าถึง audit trail/สำเนา git, RTO ขั้นต่ำ, target coverage ต่อโมดูล ฯลฯ) คงเป็น ❓

**แผนภาพสั้น as-is → to-be:**

```
as-is (วันนี้)                      to-be (หลัง 5 ระยะ)
─────────────────────────────      ─────────────────────────────────────────────
idea ──► chat/dispatch              idea ──► intent.md ──► spec ──► plan
         │                                                    │
         ▼                                                    ▼
      build ──► pytest ──► push   build ──► test(locked) ──► review ──► G7 human
                (threshold 9)        │                                 │
                                     ▼                                 ▼
      monitor (heartbeat)          rollback ที่ rehearsal แล้ว   monitor(baseline/alert)
         │ ไม่มีทางกลับ                                              │
         ✗                                                          ▼
                                                              intent ใหม่
ระยะ:  1 baseline/intent   2 test trust   3 rollback trust   4 manual loop→automate ทีละ transition   5 production
```

---

## 8. ธงที่ยกถึง Owner (ไม่ตัดสินแทน)

เฉพาะคำถามจาก `SDLC-LOOP-FOUNDATION-v0.1.md` §11 ที่กระทบลำดับทำ (คำตัดสิน 2026-12-08 บันทึกต่อท้ายแต่ละแถว; ข้อที่ยังเปิดคง ❓):

| # | คำถาม | กระทบระยะ | ถ้าไม่ตอบทัน |
|:-:|:--|:--|:--|
| **Q4** | Audit trail เก็บที่ไหน (git vs Central Bus) | 1, 2 | ระยะ 1 เขียน transitions ผิดที่ แล้วต้องย้าย = หลักฐานขาดความต่อเนื่อง → ✅ Owner 2026-12-08: Central Bus ก่อน (JSONL append-only, ไม่ผลัก git; retention/ย้าย git ภายหลังยังเปิด ❓) |
| **Q8** | ใช้ลูปกับ repo/service ไหนก่อน | 1 | intent แรกไม่มีขอบเขต → หลักฐาน D-loop ใช้กับของอื่นไม่ได้ → ✅ Owner 2026-12-08: เริ่มกับ SoloCorp App ใน repo นี้ |
| **Q2** | ใครสั่ง rollback ตอนฉุกเฉิน | 3 | rehearsal ไม่มีผู้อนุมัติชัด → ยืนยันไม่ได้ว่ากลับได้ → ✅ Owner 2026-12-08: hybrid (CEO on-call สั่งได้เฉพาะเส้นทางที่ซ้อมแล้ว+ไม่ทำลายข้อมูล; กระทบข้อมูล = Owner; บันทึกหลักฐาน+ผู้สั่ง) |
| **Q11** | DevOps/SRE สังกัดไหน | 3 | rollback runbook ไม่มี owner ที่รับผิดชอบจริง → ✅ Owner 2026-12-08: CTO รับผิดชอบรวม · SRE นำ app/busd · DevOps นำ config/MCP · IC ประสานเมื่อเกิดเหตุ |
| **Q5** | CyberSec veto หรือ advisory | 2, 4 | G5/G6 จะ block หรือไม่ block ไม่ชัด → ✅ Owner 2026-12-08: veto เฉพาะ High–Critical; ระดับกลางรายกรณีตามเกณฑ์ที่รับได้ |
| **Q9** | ทุก intent ต้อง spec เต็มไหม | 4 | automate transition ไม่ได้เพราะ path ย่อไม่มีนิยาม → ✅ Owner 2026-12-08: CEO ประเมินรายใบ; งานเล็กมากข้ามได้ กระทบส่วนสำคัญใช้กระบวนการเต็ม |
| **Q10** | Reviewer pool ที่ G6 | 4 | G6 ยังไม่มีคนให้หมุน → ✅ Owner 2026-12-08: ข้อเสนอเดิม (ไม่ใช่ผู้ทำ, หมุน CTO+QA+CyberSec, เสี่ยงสูง 2 คน); แผนกผู้ตรวจอิสระ = อนาคต |
| Q1, Q3, Q7, Q12 | baseline / cost / memory cadence / retention | 5 | เลื่อนได้ถึงระยะ 5 โดยไม่block 1–4 → ✅ Owner 2026-12-08: Q1 = 30% ต้องแก้ไข / 50% วิกฤตเรียก Owner+CEO · Q3 = เพดานชั่วคราวก่อน เพดานจริงเมื่อใช้จริงจัง · Q7 = CTO+CEO ทบทวน `Axis.md` รายเดือน (+automation รอ implement) · Q12 = retention 90 วัน + แจ้งเตือนก่อนลบ (report-only tool 2026-12-15; การลบจริง/การเข้าถึงยังเปิด ❓) |
| Q6 | Hotfix bypass | 5 | เลื่อนได้ → ✅ Owner 2026-12-08: ไม่ตั้ง bypass ล่วงหน้า; ยกมาหารือเมื่อเกิดเหตุจริง |

> หมายเหตุ Q11: roster วันนี้วาง NetEng และ specialist `sre`/`devops-automator`/`incident-response-commander` ไว้ในทีม CTO แล้ว (`config/departments.json`, `profiles/cto/cto.md`) — เป็นข้อเท็จจริงประกอบการตัดสิน ไม่ใช่คำตอบแทน Owner

---

## 9. Assumptions

| # | Assumption | หลักฐาน / วิธีตรวจ |
|:-:|:--|:--|
| A1 | loop_runner ยังถูกรันโดย cron บน host | `docs/ARCHITECTURE.md` + มี verdict ถึง 2026-12-08; ไม่ได้ตรวจ crontab ในงานนี้ (งานเอกสาร) |
| A2 | production ของ AXIS = เครื่องนี้ (local-first app/busd/MCP) ไม่มี staging/prod แยก | PRD local-first + `scripts/start-services.sh`; ไม่พบ deployment workflow ใน `.github/workflows/` |
| A3 | "deploy" ใน SOP-04 หมายถึง profiles/config + git push ไม่ใช่ service deployment | `sop/SOP-04-deploy.md` §3–6 |
| A4 | GitHub branch protection ไม่ทราบสถานะ | ค้น repo ไม่พบ → ❓ ไม่มีหลักฐาน |
| A5 | `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` และ `docs/templates/loop/` เป็น draft ที่ยังไม่ commit | `git status` แสดง `??` ทั้งสองอย่าง |
| A6 | งานนี้เพิ่มไฟล์เดียว (`docs/plans/SDLC-LOOP-WORKFLOW-MAP-v0.1.md`) ไม่แตะ working tree เดิม | git status ก่อน/หลัง |

---

## 10. Open questions ของเอกสารแมปนี้

| # | คำถาม | ใครตอบ | สถานะ |
|:-:|:--|:--|:--|
| OQ1 | intent id รูปแบบใด (`INT-YYYYMMDD-NN` ของเทมเพลต) และใครออกเลข? | CEO/Product | เปิด |
| OQ2 | transitions.jsonl เขียนด้วยเครื่องมือใดในระยะ 1 (สคริปต์เล็ก vs มือ) — ต้องมี writer ที่ validate schema | CTO | เปิด |
| OQ3 | ใครเป็น checker ของ intent ในเชิงปฏิบัติ (Product ไม่มีกลไกวันนี้)? | CEO | เปิด |
| OQ4 | SOP-05 postmortem ควรอยู่ path ใด เพื่อให้ incident → intent ใหม่เชื่อมกันได้? | COO/CEO | เปิด |

---

## Change Log

| version | date | change | by |
|:--|:--|:--|:--|
| v0.1 | 2026-12-08 | ฉบับแรก — as-is map, gaps, to-be 5 ระยะ (เอกสารอย่างเดียว) | @workflow-architect |
| v0.2 | 2026-12-08 | ซิงก์คำตัดสิน Owner/CEO 2026-12-08: X4, X5 และ Q1–Q12 (ต่อท้ายข้อความเดิมด้วย ✅ ไม่ลบของเดิม) · คงข้อที่ยังเปิดเป็น ❓ (การเข้าถึง audit trail/สำเนา git, EX-7/EX-9/EX-10, OQ1–OQ4, RTO ขั้นต่ำ, target coverage ต่อโมดูล) · อัปเดต §0, §2 (Actors), §6 (G5/ช่องว่างระดับระบบ), §7 (หมายเหตุ), §8, สรุป SPEC (เอกสารเท่านั้น) | @workflow-architect |

---

## WORKFLOW SPEC summary

- **Trigger:** Owner/CEO brief หรือ incident หรือ idea → เริ่ม intent
- **Actors:** Owner · CEO · COO · Product · CTO (ครอบ Engineering/QA/CyberSec/SRE function) · Loop Runner
- **Steps:** 9 ประตู (G0–G8) เทียบกับ 6 เส้นทางจริง (A–F)
- **Failure classes:** ครอบจริงบางส่วน — validation/concurrent/permanent มีหลักฐาน; partial ไม่มี; timeout มีแต่ไม่ fail-closed
- **Handoff contracts:** 5 จุดหลัก — 2 มีสัญญาชัด (MCP→busd, loop→verdict), 1 ขัดกัน (`rules/01` vs SOP-03), 1 ไม่มีสัญญา (Head→Specialist), 1 fail-open (executor→CLI)
- **Cleanup inventory:** `bus/evidence/` (ตามวัน), `bus/verdicts/` (JSONL รายวัน), `bus/queue` archive/dead_letter, `bus/projects/*/artifacts/`, `central_bus/content/` (gitignored) — เครื่องมือมี `scripts/purge-stale-queue.py`, `scripts/cleanup-test-residue.py`; retention policy ยังไม่มี → ✅ Q12 2026-12-08: นโยบาย retention = 90 วัน + แจ้งเตือนก่อนลบ (report-only tool 2026-12-15; การลบจริง/การเข้าถึงยังเปิด ❓)
- **Reality Checker:** ยังไม่ผ่าน
