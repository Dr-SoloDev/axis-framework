# CCP-01 — Security Review 01

**From:** CyberSec (ซาย) · **To:** CEO / Owner · **Date:** 2026-11-28
**Reviewed:** Charter, SECURITY-CHECKLIST, TOOL-ALLOWLIST, ADR-041, Hook Studio code
**Verdict:**
- **G0:** **GO WITH CONDITIONS** — docs-only; append conditions to `SECURITY-CHECKLIST.md`.
- **G2:** **NO-GO as-is** — conditional GO only if R1–R6 closed with evidence.

## Top risks

| # | Risk | Exploit path | Fix |
|:--:|:--|:--|:--|
| R1 | **Stored import XSS** | `importData` (`src/page.html:2020-2027`) trusts `videos[]`; `v.thumb`/`v.url`/`v.id` raw in attributes (`videoCard`, `videoDetailHTML`); `normalizeScript` accepts any string `s.id` | Allowlist `id ^[A-Za-z0-9_-]{1,64}$`; `thumb ^data:image/(jpeg|png);base64,` or `hs://media/<basename>`; `url ^hs://media/<basename>$`; `esc()` attributes; reject unknown keys |
| R2 | **`hs://app` traversal** | `main.js:59-61` decode → join/normalize → `startsWith(APP_FILES)`; no trailing sep/realpath; sibling prefix and symlinks pass | `path.relative(root, realpath(file))`; reject `..`/absolute; 403 |
| R3 | **safeStorage plaintext fallback** | `main.js:158,163`; no keyring → UTF-8 key file | Remove `ai:*`, `local:*`, `backup:*`, `file:*` from pilot build/preload; or hard-fail, never plaintext |
| R4 | **Sidecar command injection (design)** | `exec`/`shell:true`, settings-supplied python path, inherited env keys, writable cwd | `execFile(fixedPython, ["-m","axis_mcp.departments.content_mcp"], {shell:false, cwd:repoRoot, env:{PATH,PYTHONPATH:"."}})`; env allowlist; assert no `*_API_KEY` |
| R5 | **Gate/publish integrity** | Renderer XSS + string-keyed tool map could reach `record_human_approval`; UI ships publish-adjacent post buttons/Metricool | Main-process **literal** tool map; no `callTool(name)`; server-side `campaign_id^hs-`; strip Metricool/post buttons from pilot build |
| R6 | **EOL + no CSP + external net** | Electron 33.2.1 (EOL), no CSP, remote cdnjs no SRI, Google Fonts preconnect | Upgrade or written acceptance; CSP `default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; connect-src 'none'`; remove remote fonts/CDN |

## Controls

**Before G0 (hard pre-conditions):**
- R1/R2/R3/R5 added as checklist pre-conditions.
- Allowlist gains protocol-handler rules and “preload surface = content channels only”.
- Student spec must state the tool map is a **literal object**.

**Before G2:**
- S1–S11 fixed with evidence; negative-test output in `bus/evidence/pilot-content-companion/G2/`.
- `npm audit --omit=dev` clean.
- `tcpdump` proves zero external sockets.
- Audit log JSONL: tool, timestamp, campaign id, content SHA-256 — no bodies.

## Negative tests (add ≥12)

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

## Risk acceptance

- **Would sign:** Electron 33.2.1 EOL for internal, single-user, non-distributed pilot only, with `sandbox:true` + `contextIsolation:true`, **expires 2027-01-02**, void on external distribution.
- **Would not sign:** plaintext secret fallback; any publish/approval-reachable channel; shipping `ai:*`/`local:*`/`backup:*`/Metricool in the pilot build; XSS/traversal open at G2.
