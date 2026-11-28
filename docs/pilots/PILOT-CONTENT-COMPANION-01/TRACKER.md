# CCP-01 — Pilot Tracker

> Single source for status. Update weekly; do not duplicate status in chat. Dates are planned, not commitments.

## 1. Gate calendar

| Gate | Date | Owner | Status | Evidence |
|:--|:--|:--|:--|:--|
| G0 — Charter & readiness | 2026-12-05 | CEO | **Conditional GO — hard blockers open** | [G0-CHECKLIST.md](G0-CHECKLIST.md) |
| G1 — MCP client + script + visual | 2026-12-19 | CTO | Blocked (G0) | `bus/evidence/pilot-content-companion/G1/` |
| G2 — Gate + task + security/CI | 2027-01-02 | CTO + QA | Blocked (G0) | `bus/evidence/pilot-content-companion/G2/` |
| G3 — User test + decision | 2027-01-09 | CEO | Blocked (G0) | `bus/evidence/pilot-content-companion/G3/` |

## 2. Epics

| Epic | Work | Owner | Status | Planned | Evidence |
|:--|:--|:--|:--|:--|:--|
| E0 | Charter, ADR, allowlist, legal/security pre-check, branch | CEO/CTO | **In progress** | Dec 1–5 | this folder |
| E1 | MCP client + IPC allowlist | Student/CTO | Not started | Dec 8–12 | |
| E2 | Script create/save mapping | Student/Content | Not started | Dec 8–16 | |
| E3 | Visual prompts per section | Student/Content | Not started | Dec 15–19 | |
| E4 | Gate status panel | Student/Content | Not started | Dec 22–29 | |
| E5 | Task create/update | Student/Content | Not started | Dec 24–31 | |
| E6 | P1 security + Electron risk | Student/CyberSec | Not started | Dec 22–Jan 2 | |
| E7 | Tests + CI + runbook | Student/QA | Not started | Dec 29–Jan 6 | |
| E8 | User test + decision memo | Content/QA | Not started | Jan 5–9 | |

Status values: `Not started` · `In progress` · `Blocked` · `Done` · `Dropped (reason)`.

## 3. Risk register

| # | Risk | L | I | Mitigation | Owner | Status |
|:--:|:--|:--:|:--:|:--|:--|:--|
| R1 | Python sidecar / Windows path | H | H | Fixed command + runbook; app-bridge fallback later | CTO | Open |
| R2 | Structured script vs Markdown mismatch | H | H | Mapping spec; Phase 2 structured artifact | Content | Open |
| R3 | Scope creep (finance/scheduling) | H | H | Charter non-goals; CEO change control | CEO | Open |
| R4 | Publish bypass | M | Critical | Remove Metricool; gate read-only; security veto | Content/Legal | Open |
| R5 | Security debt (XSS, Electron EOL) | H | H | P1 fixes before G2; CyberSec sign-off | CyberSec | Open |
| R6 | Legal/IP unclear | M | H | CLA before code; Legal at G0 | Legal | Open |
| R7 | Student availability | M | M | Weekly milestones + buffer | CTO | Open |
| R8 | MCP SDK compatibility | M | M | Spike week 1; minimal JSON-RPC fallback | Student/CTO | Open |
| R9 | Import XSS / `hs://app` traversal | H | H | ID/URL/thumb allowlist; escaping; relative+realpath; P1 before G2 | CyberSec | Open |
| R10 | No inbound licence / public personal data | H | H | CLA before code; redaction; repo private | Legal | Open |
| R11 | Version/source-filename/gate semantics | H | M | Content review rules; one head; gate `review_required`; parity test | Content | Open |
| R12 | QA matrix not assertion-grade | M | M | Revised template; seal expected values; clean-clone checks | QA | Revised |

L/I = likelihood/impact (H/M/L).

## 4. Decision log

| Date | Decision | Owner | Note |
|:--|:--|:--|:--|
| 2026-11-28 | Approve CCP-01 bounded pilot | Owner | Companion only; no merge |
| 2026-11-28 | Charter + ADR-041 + allowlist drafted | CEO | G0 prep |
| 2026-11-28 | Legal review: GO WITH CONDITIONS | Legal | CLA/redaction/notices/NDA before code |
| 2026-11-28 | Security review: G0 conditional; G2 NO-GO as-is | CyberSec | R1–R6 conditions; EOL acceptance expires 2027-01-02 |
| 2026-11-28 | QA review: NEEDS WORK | QA | Template revised to assertion-grade |
| 2026-11-28 | Content review: NEEDS WORK | Content | Version/source-filename/gate rules corrected |
| | | | |

## 5. Weekly dashboard (5 lines)

```
CCP-01 — week N
Status: 🟢/🟡/🔴
Done: ...
Next: ...
Blockers: ...
Next gate: Gx — date
```

## 6. Reviews

| Review | Verdict | Link |
|:--|:--|:--|
| Legal 01 | GO WITH CONDITIONS | [reviews/LEGAL-REVIEW-01.md](reviews/LEGAL-REVIEW-01.md) |
| Security 01 | G0 conditional; G2 NO-GO as-is | [reviews/SECURITY-REVIEW-01.md](reviews/SECURITY-REVIEW-01.md) |
| QA 01 | NEEDS WORK → revised | [reviews/QA-REVIEW-01.md](reviews/QA-REVIEW-01.md) |
| Content 01 | NEEDS WORK → revised | [reviews/CONTENT-REVIEW-01.md](reviews/CONTENT-REVIEW-01.md) |

## 7. Change log

| Date | Change | Approved by |
|:--|:--|:--|
| 2026-11-28 | Pilot folder created | CEO |
| 2026-11-28 | Legal/Security/QA/Content reviews recorded; templates revised | CEO |
