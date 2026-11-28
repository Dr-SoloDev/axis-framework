# CCP-01 — Legal Checklist (G0)

**Status:** **GO WITH CONDITIONS** per [reviews/LEGAL-REVIEW-01.md](reviews/LEGAL-REVIEW-01.md). **No code before the hard blockers clear.**
This is a checklist and control document, not legal advice.

## Hard blockers (must clear before first commit)

| # | Blocker | Required |
|:--:|:--|:--|
| L0-1 | No inbound licence (repo has no LICENSE) | Signed **CLA** (pilot) or code freeze |
| L0-2 | Personal/client data public in AGENT.md + `tests/linktest.py` (Metricool brand id `8103063`, artifact URLs, profile) | Redaction record + repo private/redacted |
| L0-3 | No AXIS confidentiality/NDA | Confidentiality clause in CLA |
| L0-4 | No third-party notices (OFL fonts, jsPDF MIT, icon/logo provenance) | `THIRD-PARTY-NOTICES.md` |
| L0-5 | Contributor status/brand unclear (minor? school? AI provenance? credit?) | Questionnaire + brand one-pager |

## 1. Ownership & contribution

| # | Question | Answer | Evidence |
|:--:|:--|:--|:--|
| L1 | Who owns Hook Studio — student alone, or jointly with school/employer/client? | | |
| L2 | AI tools used; output-ownership terms reviewed? | | |
| L3 | **CLA, not assignment**, for the pilot (assignment only at G3 if embed/acquire) | | |
| L4 | Minor? Guardian consent if yes | | |
| L5 | Credit/attribution wording agreed | | |

**Licence decision:** inbound pilot licence scoped to `pilot/content-companion`; outbound licence deferred to G3 (ADR-030 open-core).

## 2. Public repo & privacy

| # | Check | Status | Evidence |
|:--:|:--|:--|:--|
| L6 | Make repo private or redacted mirror | | |
| L7 | Remove brand id `8103063` from `tests/linktest.py` + AGENT.md; rotate if needed | | |
| L8 | Remove artifact URLs, user profile/OS notes, Dropbox links, client names | | |
| L9 | Secret scan clean (no `.env`, keys, tokens) | | |
| L10 | Written student confirmation of redaction | | |

## 3. Third-party licenses

| # | Item | Obligation | Status |
|:--:|:--|:--|:--|
| L11 | Anuphan, Chakra Petch, IBM Plex Mono, Kanit | OFL 1.1 text + copyright | |
| L12 | jsPDF | MIT notice | |
| L13 | Electron / electron-builder / resedit | licence notices | |
| L14 | Icon/tray/logo provenance | provenance statement or replace | |
| L15 | `THIRD-PARTY-NOTICES.md` committed | | |

## 4. Brand & trademark

| # | Check | Status |
|:--:|:--|:--|
| L16 | “Hook Studio” name/logo use in pilot agreed | |
| L17 | No implied endorsement/partnership beyond pilot | |
| L18 | AXIS brand guidelines respected in demos/screenshots | |

## 5. Confidentiality

| # | Check | Status |
|:--:|:--|:--|
| L19 | CLA includes confidentiality of AXIS internals (branch, MCP surface, Vault) | |
| L20 | Post-pilot portfolio/publication rules agreed | |
| L21 | Evidence contains zero personal/client data | |

## 6. User testing & data

| # | Check | Status |
|:--:|:--|:--|
| L22 | 3 participants give informed consent | |
| L23 | No personal data; initials/IDs only | |
| L24 | Synthetic/consented test data; no client content | |
| L25 | Telemetry off; no external upload | |

## 7. Required documents & deadlines

| Date | Requirement |
|:--|:--|
| 2026-12-03 | Questionnaire + ownership reps + redaction confirmed |
| 2026-12-05 (G0) | Signed CLA **or** code freeze; notices committed |
| 2026-12-19 (G1) | Confidentiality in force; zero personal/client data in evidence |
| 2027-01-02 (G2) | Third-party audit pass; no new dependency without licence check |
| 2027-01-09 (G3) | Outbound licence + brand/credit + assignment (if embed) before merge/distribution |

**Automatic NO-GO:** minor without guardian consent by G0 · CLA unsigned at first commit · brand id still public at fork.

## 8. Output

- Legal signs this checklist + conditional clearance letter at G0.
- Legal does **not** sign the CLA (student signs) and does not authorise merge/distribution/publication — those return to Legal at G3.

**Owner:** Legal (ตุลย์) · **Veto:** yes · **Deadline:** G0 2026-12-05.
