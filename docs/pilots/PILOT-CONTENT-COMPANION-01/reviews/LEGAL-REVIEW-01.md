# CCP-01 — Legal Review 01

**From:** Legal (ตุลย์) · **To:** CEO / Owner · **Date:** 2026-11-28
**Reviewed:** Charter, LEGAL-CHECKLIST, STUDENT-ONBOARDING, ADR-041, student repo clone (`8f2d827`)
**Verdict:** **GO WITH CONDITIONS** — paperwork gate only. **No code before the four hard blockers clear.**

## Hard blockers

| # | Risk | Evidence | Required |
|:--:|:--|:--|:--|
| R1 | **No inbound licence** — public repo has no LICENSE (all rights reserved); CLA not started | repo root; `git log` | Signed CLA (pilot) before first commit |
| R2 | **Personal/client data public** — AGENT.md profile, artifact URLs, Metricool brand id `8103063` (also in `tests/linktest.py`) | `AGENT.md:11,23,74,85`; `tests/linktest.py:8` | Redaction record + repo private/redacted |
| R3 | **AXIS confidentiality** — private branch/MCP/Vault exposed, no NDA/confidentiality clause | all docs | Confidentiality clause in CLA |
| R4 | **Third-party notices missing** — OFL fonts, jsPDF MIT, icon/logo provenance | `app/fonts/`, `app/jspdf.umd.min.js`, `app/*.ico` | `THIRD-PARTY-NOTICES.md` |
| R5 | **Contributor status & brand** — minor/AI provenance/credit/implied endorsement | ADR-041; AGENT.md | Questionnaire + brand one-pager |

## Required documents before code

1. **CLA — not assignment** for the pilot: copyright/patent licence, sublicense/relicense, moral-rights consent, confidentiality, ownership reps, no third-party code, credit wording, governing law. Assignment only at G3 if embed/acquire. Guardian signature if minor.
2. **Licence decision record** — inbound pilot licence scoped to `pilot/content-companion`; outbound licence deferred to G3 (ADR-030 open-core).
3. **Redaction record** — remove brand id from `tests/linktest.py` + AGENT.md, artifact URLs, user profile/OS notes, Dropbox links, client names; secret-scan evidence; student confirmation; repo private or redacted mirror.
4. **`THIRD-PARTY-NOTICES.md`** — OFL 1.1 texts (Anuphan, Chakra Petch, IBM Plex Mono, Kanit), jsPDF MIT, Electron/electron-builder/resedit; icon/logo provenance or replacement.
5. **Brand one-pager** — permitted name/logo use; no endorsement implication; post-pilot publication rules.

## Questions for the student

1. Who owns Hook Studio — you alone, or jointly with school/teacher/employer/client?
2. Are you 18+? If not, who signs; does the school require approval?
3. Which AI tools produced the code, under which accounts? Have you read their output-ownership terms?
4. Is the "user" in AGENT.md you, a client, or a third party?
5. Do you accept a CLA (licence grant) rather than assignment for the pilot?
6. Will you make the repo private or publish a redacted copy, and rotate the Metricool brand id?
7. Do you have consent records from the 3 user-test participants?
8. Exact credit wording, and consent to AXIS modifying/relicensing derivatives?
9. Was any code copied from a template/tutorial/other project? Who made the icon/logo?
10. Are you seeking academic credit or internship recognition?

## Deadlines

| Date | Requirement |
|:--|:--|
| 2026-12-03 | Questionnaire + ownership reps + redaction confirmed |
| 2026-12-05 (G0) | Signed CLA **or** code freeze; notices committed |
| 2026-12-19 (G1) | Confidentiality in force; zero personal/client data in evidence |
| 2027-01-02 (G2) | Third-party audit pass; no new dependency without licence check |
| 2027-01-09 (G3) | Outbound licence + brand/credit + assignment (if embed) before merge/distribution |

**Automatic NO-GO:** minor without guardian consent by G0 · CLA unsigned at first commit · brand id still public at fork.

**Legal signs:** this memo, a conditional clearance letter naming the four blockers, and `LEGAL-CHECKLIST.md` as control document. Legal does **not** sign the CLA (student signs) and does not authorise merge/distribution/publication — those return to Legal at G3.
