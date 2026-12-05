# CAIO MCP — Certification Runbook (D1–D4)

> **Department:** CAIO (คิว / Q) · **MCP:** `axis_mcp/caio/` · **ADR:** `decisions/ADR-042-caio-department-2026-12-06.md`
> **Status:** D1 ✅ (documented) · D2 ✅ (harness) · D3 ✅ (41 cases) · **D4: pending independent checker**
> **Rule:** maker ≠ checker. This runbook exists so somebody else can replay and sign.

## 1. What is being certified

The CAIO standalone MCP server (`python -m axis_mcp.caio.server`, stdio) with 9 tools:

| Tool | Kind | What it answers |
|:--|:--|:--|
| `caio_department_info` | read | identity, phase, which data sources exist |
| `caio_route_optimal_model` | read | policy route for a task kind (never applies) |
| `caio_model_quota` | read | usage per source + deduped view + lock + limits |
| `caio_audit_token_usage` | read | token/cost audit per source and combined |
| `caio_provider_health` | read | provider config/credential state (network only with `probe=true`) |
| `caio_apply_route` | **write (guarded)** | short-lived override for workers/loop_runner |
| `caio_revert_route` | **write (guarded)** | revert the override chain |
| `caio_route_status` | read | active override, TTL, last switch events |
| `caio_publish_health` | **write (bus)** | AI-health fact → COO daily digest |

**Hard boundary:** it never touches the app's `config/provider.json` / `provider.credentials.json`
or `opencode.jsonc`; it never signs, sends money or publishes content; every answer requires human review.

## 2. Prerequisites

```bash
cd /data/projects/Lab-solocorp-os2.4
source .venv/bin/activate
export PYTHONPATH=.
mkdir -p /tmp/opencode
git rev-parse --short HEAD        # record the HEAD you certify
```

## 3. Replay

### 3.1 D2 harness (real stdio, 30 checks)

```bash
python scripts/verify-caio.py; echo "exit=$?"
```

- Expected: `30/30 checks passed` · `result: PASS` · `exit=0`
- Evidence: `bus/evidence/<date>/d2-caio/eval.json` + `eval.log`
- Uses a throwaway data root (`SOLOCORP_DATA_DIR` in `/tmp/opencode`); no service is needed.

### 3.2 D3 evaluation (41 cases, expected vs actual)

```bash
python scripts/d3_caio_eval.py; echo "exit=$?"
```

- Expected: `cases=41 pass=41 fail=0` · `result: PASS` · `exit=0`
- Evidence: `bus/evidence/<date>/d3-caio/eval.json` · `eval.log` · `table.md` · `sha256.txt`
- Doc: `docs/certification/D3-caio-<date>.md`

### 3.3 Reproducibility (replay against the recorded run)

```bash
python scripts/d3_caio_eval.py --verify-against bus/evidence/<date>/d3-caio/eval.json
```

- Expected: `VERIFY PASSED — 41 cases reproduced with the same verdicts and identical hashes`

### 3.4 Unit tests

```bash
python -m pytest tests/test_caio_mcp.py tests/test_caio_override.py tests/test_caio_health.py -q
```

- Expected: `35 passed`

## 4. What the evidence proves (and what it does not)

| Claim | Evidence |
|:--|:--|
| All 9 tools are reachable over real stdio | D2 `tools_advertised`, D3 `A1` |
| Usage is deduped only when provable; otherwise `null` | D2 `quota_dedupes_cross_source`, D3 `Q1`, `Q2`, `Q3` |
| A missing/corrupt input is reported, never guessed | D3 `R5`, `Q4`, `Q8`, `P1`, `P2` |
| Override guards hold (lock, TTL, thrash, active, allowlist) | D2 `apply_*`, D3 `O1`–`O5`, `O7` |
| Revert restores the chain and cleans up | D3 `O6`, `O8`, `X2` |
| The app provider config is untouched | D2 `provider_config_untouched`, D3 `X1` |
| The bus handoff works and fails loudly | D2 `publish_*`, D3 `B1`–`B5` (real HTTP server + dead port) |

Not proven by this evidence: live-provider quality (the MCP calls no model), multi-user
concurrency, and D4 (another person replaying this runbook).

## 5. Instructions for the independent checker

1. Do **not** edit `axis_mcp/caio/**` or the harness scripts while checking; findings go in a report.
2. Replay §3.1–§3.4 on the recorded HEAD. Paste the exit codes.
3. Read `docs/certification/D1-caio.md` and check all five D1 questions are actually answered.
4. For D3, do not trust the table: spot-check at least 8 rows against the actual output, including
   one no-guess case (`Q2`), one refusal (`O5`), one boundary (`X1`), and one bus case (`B3`).
5. Look for cherry-picking: a missing edge case is a finding even if every listed case passes.
6. Sign only when every finding is either fixed or explicitly waived by the Owner.
7. If the harness cannot run in your environment, report **blocked** with the error output — that is
   valid work; a made-up PASS is not.

### Known notes (do not re-report as new findings)

- `R6`: a null primary route is rejected as `invalid_data`; the `route["primary"] is None` branch in
  `caio_route_optimal_model` is therefore unreachable dead code. Noted, not blocking.
- `O6`: reverting an override that replaced an already-expired document restores that expired
  document (matching the revert docstring); a second revert removes it.
- D3 run #1 had two harness-side FAILs (A2 expectation about the routing asset fallback, P3 env
  handling) that were fixed in the harness, not in the product.

## 6. Sign-off

| Gate | Checker | Date | Verdict | Evidence |
|:--|:--|:--|:--|:--|
| D1 review |  |  |  |  |
| D2 replay |  |  |  |  |
| D3 review |  |  |  |  |
| D4 (other person runs this runbook) |  |  |  |  |

**Promotion rule:** CAIO becomes operational in `config/departments.json` only after D1–D3 pass with
an independent checker and the Owner-approved promotion is applied. The registry is updated by the
checker/CEO only (`profiles/CERTIFICATION-REGISTRY.md`).
