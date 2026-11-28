# CCP-01 — Security Checklist (G0/G2)

> CyberSec owns this. Veto power. Objective: ensure the companion cannot bypass the Content gate, cannot leak secrets, and cannot become a new attack surface for the Content Vault.

## 1. Threat model (pilot)

| # | Threat | Impact | Control |
|:--:|:--|:--|:--|
| T1 | Imported backup / XSS in renderer → IPC abuse | High | Validate IDs/URLs/thumbs; escape attributes; no generic IPC |
| T2 | `hs://app` path traversal reads sibling files | Medium | `path.relative` check; reject `..`/absolute |
| T3 | Sidecar command injection / user-supplied command | High | Fixed command; no shell; fixed args |
| T4 | Secret leakage (API key in renderer/logs/artifacts) | High | Main-process only; redact logs; safeStorage |
| T5 | Publish/approval bypass | Critical | No publish/approval tools; gate read-only; no Metricool |
| T6 | Direct write to `central_bus/content` | High | MCP tools only; filesystem permissions review |
| T7 | Data exfiltration via external URLs | Medium | No external network; allowlist https open only for docs |
| T8 | Electron/Chromium EOL vulnerabilities | High | Upgrade or written risk acceptance by CyberSec |
| T9 | Dependency supply chain | Medium | `npm audit`; pin versions; no new high/critical |
| T10 | Crafted artifact content in UI | Medium | Escape all rendered content; CSP |

## 2. Required controls before G2

| # | Control | Status | Evidence |
|:--:|:--|:--|:--|
| S1 | P1 import XSS fixed (ID/URL/thumb allowlist + escaping) | | |
| S2 | `hs://app` traversal fixed | | |
| S3 | `safeStorage` plaintext fallback removed or warned | | |
| S4 | CSP hardened (`object-src 'none'`, `base-uri 'none'`) | | |
| S5 | IPC allowlist only; one channel per tool; schema validation | | |
| S6 | Sidecar fixed command; no shell; cwd/env allowlist | | |
| S7 | No publish/approval/finance tools reachable | | |
| S8 | No secrets in renderer/logs/artifacts; redaction tested | | |
| S9 | Electron upgrade or written EOL risk acceptance | | |
| S10 | Dependency audit: no new high/critical runtime | | |
| S11 | Audit log of tool calls (no secrets) | | |
| S12 | Security review signed by CyberSec | | |

## 3. Verification

- Code review of `main`/preload/IPC handlers and MCP adapter.
- Negative tests: XSS payload, traversal, invalid campaign id, oversized input, sidecar failure.
- Manual attempt to call a denied tool must fail.
- Confirm no network calls outside the local sidecar.
- Confirm gate panel has no publish/approval action.

## 4. Output

- Security memo at G0: threat model + pre-conditions.
- Security sign-off at G2 (or NO-GO).
- Any risk acceptance in writing, with expiry.

**Owner:** CyberSec (ซาย) · **Veto:** yes · **Deadline:** G0 pre-check; G2 sign-off.
