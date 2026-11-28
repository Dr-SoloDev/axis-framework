# CCP-01 — Legal Checklist (G0)

> Legal owns this. Objective: clear ownership, license, privacy and third-party obligations **before any code is contributed**. This is a checklist, not legal advice.

## 1. Ownership & contribution

| # | Question | Answer | Evidence |
|:--:|:--|:--|:--|
| L1 | Who owns the Hook Studio code? (student / school / employer / joint) | | |
| L2 | Did the student use AI tools with terms that affect ownership? | | |
| L3 | Will the student contribute under a **CLA** (retain ownership, license grant) or **assignment** (transfer)? | | |
| L4 | Is the student a minor? If yes, guardian consent? | | |
| L5 | Credit/attribution wording agreed? | | |

**Decision options:** MIT/Apache-2.0 license + CLA · proprietary license + CLA · assignment · no integration.

## 2. Public repo & privacy

| # | Check | Status | Evidence |
|:--:|:--|:--|:--|
| L6 | Make repo private or redact personal data | | |
| L7 | Remove/rotate exposed artifact URLs and Metricool brand id | | |
| L8 | Remove user-specific notes (OS, no credit card, workflow) from public docs | | |
| L9 | Secret scan clean (no `.env`, keys, tokens) | | |
| L10 | No customer/client personal data in repo or evidence | | |

## 3. Third-party licenses

| # | Item | Obligation | Status |
|:--:|:--|:--|:--|
| L11 | Fonts: Anuphan, Chakra Petch, IBM Plex Mono, Kanit | OFL notices + license text | |
| L12 | jsPDF | MIT notice | |
| L13 | Electron / electron-builder | MIT/BSD notices | |
| L14 | Any stock icons/images/audio | license proof | |
| L15 | `THIRD-PARTY-NOTICES.md` created | | |

## 4. Brand & trademark

| # | Check | Status |
|:--:|:--|:--|
| L16 | "Hook Studio" name/logo use in AXIS pilot agreed | |
| L17 | No implication of endorsement/partnership beyond pilot | |
| L18 | AXIS brand guidelines respected in screenshots/demos | |

## 5. User testing & data

| # | Check | Status |
|:--:|:--|:--|
| L19 | 3 user-test participants give informed consent | |
| L20 | No personal data in recordings/notes; initials/IDs only | |
| L21 | Test data is synthetic or consented; no client content | |
| L22 | Pilot telemetry off; no external upload | |

## 6. Output

- Legal memo signed at G0: **GO / GO WITH CONDITIONS / NO-GO**.
- CLA/assignment signed before the first code commit.
- Conditions recorded in [TRACKER.md](TRACKER.md).

**Owner:** Legal (ตุลย์) · **Veto:** yes · **Deadline:** G0 2026-12-05.
