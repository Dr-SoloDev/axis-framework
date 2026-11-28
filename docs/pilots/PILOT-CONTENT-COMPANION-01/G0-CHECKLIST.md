# CCP-01 — G0 Readiness Checklist

**Gate date:** 2026-12-05 · **Owner:** CEO · **Rule:** no implementation code before G0 is signed.
**Docs review:** Legal **GO WITH CONDITIONS** · Security **G0 GO WITH CONDITIONS / G2 NO-GO as-is** · QA **NEEDS WORK (revised)** · Content **NEEDS WORK (revised)**.

| # | Item | Owner | Status | Evidence |
|:--:|:--|:--|:--|:--|
| 1 | Owner approval recorded | Owner | ✅ Done 2026-11-28 | this charter |
| 2 | Pilot charter approved | CEO | 🟡 Drafted; sign at G0 | [CHARTER.md](CHARTER.md) |
| 3 | ADR-041 accepted (pilot only) | CEO | ✅ Drafted | `decisions/ADR-041-content-companion-pilot.md` |
| 4 | Tool allowlist approved + security preconditions | CTO/CyberSec | 🟡 Drafted; conditions open | [TOOL-ALLOWLIST.md](TOOL-ALLOWLIST.md), [SECURITY-CHECKLIST.md](SECURITY-CHECKLIST.md) |
| 5 | Student 1-page spec submitted | Student | ⬜ Open | [STUDENT-SPEC-TEMPLATE.md](STUDENT-SPEC-TEMPLATE.md) |
| 6 | User scenarios revised per Content review | Content Head | 🟡 Revised; sign at G0 | [USER-SCENARIOS.md](USER-SCENARIOS.md), [reviews/CONTENT-REVIEW-01.md](reviews/CONTENT-REVIEW-01.md) |
| 7 | QA evidence template revised; checker assigned | QA | 🟡 Revised; checker open | [QA-EVIDENCE-TEMPLATE.md](QA-EVIDENCE-TEMPLATE.md), [reviews/QA-REVIEW-01.md](reviews/QA-REVIEW-01.md) |
| 8 | Legal: CLA/license, redaction, notices, confidentiality, brand | Legal | 🟡 GO WITH CONDITIONS; blockers open | [LEGAL-CHECKLIST.md](LEGAL-CHECKLIST.md), [reviews/LEGAL-REVIEW-01.md](reviews/LEGAL-REVIEW-01.md) |
| 9 | Security: R1/R2/R3/R5 preconditions + negative tests accepted | CyberSec | 🟡 G0 conditional; open | [SECURITY-CHECKLIST.md](SECURITY-CHECKLIST.md), [reviews/SECURITY-REVIEW-01.md](reviews/SECURITY-REVIEW-01.md) |
| 10 | Private fork/branch created; no main merge | CTO | 🟡 Branch created; fork open | `pilot/content-companion` |
| 11 | Student contact, availability, stipend (if any) | CEO/Owner | ⬜ Open | — |
| 12 | Student acknowledges out-of-scope (finance/scheduling/publish) | Student | ⬜ Open | signed spec |
| 13 | G0 review meeting scheduled | CEO | 🟡 Agenda ready | [G0-AGENDA.md](G0-AGENDA.md) |
| 14 | No code written before G0 | All | ✅ | audit |
| 15 | Student legal questionnaire returned | Student/Legal | ⬜ Open | [STUDENT-LEGAL-QUESTIONNAIRE.md](STUDENT-LEGAL-QUESTIONNAIRE.md) |
| 16 | Redaction confirmed (brand id/artifact URLs/profile) | Student/Legal | ⬜ Open | redaction record |
| 17 | `THIRD-PARTY-NOTICES.md` committed | Legal/Student | ⬜ Open | notices file |
| 18 | Brand one-pager agreed | Legal/Content | ⬜ Open | brand memo |
| 19 | CLA signed (licence grant, not assignment) + confidentiality | Student/Legal | ⬜ Open | signed CLA |
| 20 | Student spec reflects security preconditions + engine truths | Student/CTO | ⬜ Open | spec review |

## G0 decision

| Result | Signature | Date |
|:--|:--|:--|
| ☐ GO · ☐ GO WITH CONDITIONS · ☐ NO-GO | CEO: | |
| Conditions/waivers: | | |

**If NO-GO:** record reason; do not start E1–E5; revisit at next gate.
