# CCP-01 — Pilot Tracker

> Single source for status. Update weekly; do not duplicate status in chat. Dates are planned, not commitments.

## 1. Gate calendar

| Gate | Date | Owner | Status | Evidence |
|:--|:--|:--|:--|:--|
| G0 — Charter & readiness | 2026-12-05 | CEO | Open | [G0-CHECKLIST.md](G0-CHECKLIST.md) |
| G1 — MCP client + script + visual | 2026-12-19 | CTO | Not started | `bus/evidence/pilot-content-companion/G1/` |
| G2 — Gate + task + security/CI | 2027-01-02 | CTO + QA | Not started | `bus/evidence/pilot-content-companion/G2/` |
| G3 — User test + decision | 2027-01-09 | CEO | Not started | `bus/evidence/pilot-content-companion/G3/` |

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

L/I = likelihood/impact (H/M/L).

## 4. Decision log

| Date | Decision | Owner | Note |
|:--|:--|:--|:--|
| 2026-11-28 | Approve CCP-01 bounded pilot | Owner | Companion only; no merge |
| 2026-11-28 | Charter + ADR-041 + allowlist drafted | CEO | G0 prep |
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

## 6. Change log

| Date | Change | Approved by |
|:--|:--|:--|
| 2026-11-28 | Pilot folder created | CEO |
