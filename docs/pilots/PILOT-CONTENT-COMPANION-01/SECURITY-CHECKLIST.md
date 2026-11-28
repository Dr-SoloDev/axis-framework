# CCP-01 — Security Checklist (G0/G2)

**Status:** **G0 GO WITH CONDITIONS** · **G2 NO-GO as-is** per [reviews/SECURITY-REVIEW-01.md](reviews/SECURITY-REVIEW-01.md).
CyberSec owns this; veto power.

## 1. Top risks

| # | Risk | Evidence | Fix |
|:--:|:--|:--|:--|
| R1 | Stored import XSS | `importData` (`src/page.html:2020-2027`); raw `v.thumb`/`v.url`/`v.id`; `normalizeScript` accepts any `s.id` | ID regex `^[A-Za-z0-9_-]{1,64}$`; `thumb ^data:image/(jpeg|png);base64,` or `hs://media/<basename>`; `url ^hs://media/<basename>$`; escape attributes; reject unknown keys |
| R2 | `hs://app` traversal | `main.js:59-61` prefix check; sibling/symlink escape | `path.relative(root, realpath(file))`; reject `..`/absolute/outside; 403 |
| R3 | safeStorage plaintext fallback | `main.js:158,163` | Remove `ai:*`/`local:*`/`backup:*`/`file:*` from pilot build; hard-fail, never plaintext |
| R4 | Sidecar command injection | design risk: shell/env/python path | `execFile(fixedPython, [...], {shell:false, cwd:repoRoot, env:{PATH,PYTHONPATH:"."}})`; env allowlist; assert no `*_API_KEY` |
| R5 | Gate/publish integrity | XSS + string-keyed tool map; post buttons/Metricool | Literal tool map; server-side `campaign_id^hs-`; strip Metricool/post/approve from pilot build |
| R6 | EOL + no CSP + external net | Electron 33.2.1; remote CDN/fonts | Upgrade or written acceptance; CSP `default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; connect-src 'none'`; remove remote assets |

## 2. Pre-G0 hard preconditions

- [ ] R1/R2/R3/R5 appended as pre-conditions in the student spec and checklist.
- [ ] Student spec states the tool map is a **literal object**.
- [ ] Preload surface = **content channels only**; no `ai:*`, `local:*`, `backup:*`, `file:*`, `videos:drag`, generic bridge.
- [ ] Pilot build strips Metricool, post buttons, external upload links, any approve/publish affordance.
- [ ] No code before G0 signature.

## 3. Required controls before G2

| # | Control | Status | Evidence |
|:--:|:--|:--|:--|
| S1 | P1 import XSS fixed (ID/URL/thumb allowlist + escaping) | | |
| S2 | `hs://app` traversal fixed (relative + realpath + symlink) | | |
| S3 | safeStorage plaintext fallback removed or hard-fail | | |
| S4 | CSP hardened (`object-src 'none'`, `base-uri 'none'`, `connect-src 'none'`) | | |
| S5 | IPC allowlist only; literal map; schema validation | | |
| S6 | Sidecar fixed command; no shell; cwd/env allowlist | | |
| S7 | No publish/approval/finance tools reachable | | |
| S8 | No secrets in renderer/logs/artifacts; redaction tested | | |
| S9 | Electron upgrade or written EOL risk acceptance (expiry 2027-01-02) | | |
| S10 | `npm audit --omit=dev` clean; no new high/critical runtime | | |
| S11 | Audit log JSONL (tool, ts, campaign id, content SHA-256; no bodies) | | |
| S12 | Security review signed by CyberSec | | |

## 4. Negative tests (≥12)

1. `thumb='"><img src=x onerror=alert(1)>'` → no exec.
2. `id='x" data-x="<img onerror>'` → rejected.
3. `url='javascript:alert(1)'` / `file:///etc/passwd` → rejected.
4. `hs://app/%2e%2e%2fappX%2fsecret`, `..%2f`, `%252e%252e%252f` → 403.
5. Symlink `app/link→/etc` → 403.
6. Call `record_human_approval` from DevTools on every path → hard fail + logged.
7. 10 MB `edited_content`, 10k sections, 4k-char `campaign_id` → rejected, no OOM.
8. Sidecar missing/exit 1/hang 61 s → error UI, no fallback, no zombie.
9. Sidecar env dump → no `*_API_KEY`/`AWS_*`.
10. Gate DOM has zero approve/publish controls.
11. No-keyring launch → no plaintext key file.
12. Launch with `tcpdump` → 0 external connections.

## 5. Verification

- Code review of main/preload/IPC handlers and MCP adapter.
- Negative tests above in `bus/evidence/pilot-content-companion/G2/`.
- `tcpdump` proof; audit log review; dependency audit.
- Manual attempt to call a denied tool must fail.
- Gate panel has no publish/approval action.

## 6. Risk acceptance

- **Signed:** Electron 33.2.1 EOL — internal, single-user, non-distributed pilot only; `sandbox:true` + `contextIsolation:true`; **expires 2027-01-02**; void on external distribution.
- **Not signed:** plaintext secret fallback; any publish/approval-reachable channel; shipping `ai:*`/`local:*`/`backup:*`/Metricool; XSS/traversal open at G2.

## 7. Output

- Security memo at G0: threat model + pre-conditions.
- Security sign-off at G2 (or NO-GO).
- Any risk acceptance in writing, with expiry.

**Owner:** CyberSec (ซาย) · **Veto:** yes · **Deadline:** G0 pre-check; G2 sign-off.
