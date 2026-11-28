# CCP-01 — QA Evidence Template (D2 + D3-style)

> QA is the independent checker. This file is **not** filled by the maker. No cherry-picking: every failure is recorded with root cause.

## 1. D2 evidence — it really runs

| Field | Value |
|:--|:--|
| Commit | |
| Branch | `pilot/content-companion` |
| Environment | OS / Electron / Node / Python |
| Command | |
| Exit code | |
| Demo | video/screenshot link |
| Logs | link (no secrets) |

## 2. D3-style evaluation — ≥20 cases

| # | Case | Expected | Actual | Pass? | Root cause if fail | Evidence |
|:--:|:--|:--|:--|:--:|:--|:--|
| 1 | Connect: valid sidecar | connected | | | | |
| 2 | Connect: sidecar missing | clear setup error | | | | |
| 3 | Connect: handshake timeout | retry, no partial state | | | | |
| 4 | Create script: valid | artifact + filename | | | | |
| 5 | Create script: empty title | validation error | | | | |
| 6 | Create script: duration 9 s | validation error | | | | |
| 7 | Create script: duration 3601 s | validation error | | | | |
| 8 | Save edit: first version | new version | | | | |
| 9 | Save edit: duplicate save | warning / no duplicate | | | | |
| 10 | Save edit: wrong source filename | tool error | | | | |
| 11 | Visual prompt: 3 sections | 3 artifacts | | | | |
| 12 | Visual prompt: empty theme | validation error | | | | |
| 13 | Gate: blocked campaign | blockers shown | | | | |
| 14 | Gate: clean campaign | status shown | | | | |
| 15 | Gate: no publish button | no publish action | | | | |
| 16 | Task: create | task id | | | | |
| 17 | Task: update status | status updated | | | | |
| 18 | Task: not found | clear error | | | | |
| 19 | Restart app | reconnect + latest version | | | | |
| 20 | Sidecar crash mid-edit | draft preserved; retry | | | | |
| 21 | Invalid campaign id | validation error | | | | |
| 22 | Long script (10k chars) | no crash; limit handled | | | | |

Add rows as needed. Minimum 20; 22+ preferred.

## 3. Security checklist

| Check | Pass? | Evidence |
|:--|:--:|:--|
| Import XSS payload rejected (id/url/thumb) | | |
| `hs://app` traversal blocked (`..%2f`) | | |
| No secrets in renderer/logs | | |
| IPC allowlist only (no generic call) | | |
| Sidecar command fixed; no shell | | |
| No publish/approval tool reachable | | |
| No finance/invoice/client scope | | |
| Electron EOL risk accepted in writing | | |
| Dependency audit: no new high/critical runtime | | |
| Content Vault not written directly | | |

## 4. CI evidence

| Check | Result |
|:--|:--|
| Build | |
| Tests with assertions | |
| CI run link | |
| Artifact manifest/provenance | |

## 5. User test

| User | Completed? | Time | Errors | Trust (1–5) | Quote |
|:--|:--:|:--:|:--:|:--:|:--|
| U1 | | | | | |
| U2 | | | | | |
| U3 | | | | | |

## 6. Sign-off

| Role | Name | Date | Result |
|:--|:--|:--|:--|
| Maker | | | |
| QA checker | | | |
| Security | | | |
| Legal | | | |
| CEO (G3) | | | |

**Default status = NOT PASSED** until all evidence is attached.
