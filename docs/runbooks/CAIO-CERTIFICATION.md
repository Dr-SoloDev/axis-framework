# CAIO MCP — Certification Runbook (D1–D4)

> **Department:** CAIO (คิว / Q) · **MCP:** `axis_mcp/caio/` · **ADR:** `decisions/ADR-042-caio-department-2026-12-06.md`
> **Status:** D1 ✅ · D2 ✅ · D3 ✅ (46 cases) · **D4: pending independent checker round 2**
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

The harness needs **Python 3.12** with the project dependencies (the repo
`.venv` already has them) and a writable `/tmp/opencode`.

```bash
cd /data/projects/Lab-solocorp-os2.4
source .venv/bin/activate          # or: pip install -e .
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

### 3.2 D3 evaluation (46 cases, expected vs actual)

```bash
python scripts/d3_caio_eval.py; echo "exit=$?"
```

- Expected: `cases=46 pass=46 fail=0` · `result: PASS` · `exit=0`
- Evidence: `bus/evidence/<date>/d3-caio/eval.json` · `eval.log` · `table.md` · `sha256.txt`
- Doc: `docs/certification/D3-caio-<date>.md`
- **Do not pass `--update-doc`**: only the maker rewrites the tracked D3 doc; a checker replay must not.

### 3.3 Reproducibility (replay against the recorded run)

The recorded evidence is also committed as a durable copy, because `bus/evidence/` is
gitignored and a replay rewrites it:

```bash
cp docs/certification/evidence/d3-caio-2026-12-06-eval.json /tmp/opencode/d3-caio-recorded.json
python scripts/d3_caio_eval.py --verify-against /tmp/opencode/d3-caio-recorded.json; echo "exit=$?"
```

- Expected: `VERIFY PASSED — 46 cases reproduced with the same verdicts and identical hashes`
- Comparing against the live `bus/evidence/...` file is **not** valid after a replay: the
  replay overwrites it (checker finding F1). Always copy the recorded file first.
- `--verify-against` compares verdicts, expectation text and product hashes; the harness
  file itself (`scripts/d3_caio_eval.py`) is **excluded** from hash comparison, so harness
  drift is not detected by it (checker round-3 note N3). Re-read the harness when in doubt.

### 3.4 Unit tests

```bash
python -m pytest tests/test_caio_mcp.py tests/test_caio_override.py tests/test_caio_health.py -q; echo "exit=$?"
```

- Expected: `35 passed` · `exit=0`

## 4. What the evidence proves (and what it does not)

| Claim | Evidence |
|:--|:--|
| All 9 tools are reachable over real stdio | D2 `tools_advertised`, D3 `A1` |
| Usage is deduped only when provable; otherwise `null` | D2 `quota_dedupes_cross_source`, D3 `Q1`, `Q2`, `Q3` |
| A missing/corrupt input is reported, never guessed | D3 `R5`, `Q4`, `Q8`, `P1`, `P2` |
| Override guards hold (lock, TTL, thrash, active, allowlist) | D2 `apply_*`, D3 `O1`–`O5`, `O7` |
| A forced apply bypasses the lock and is audited | D3 `O3b` |
| The provider probe really calls the network when asked | D3 `P5` (local HTTP server) |
| The real busd accepts the fact | D3 `B6` (uvicorn subprocess, isolated DB) |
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
- `X1` hashes `provider.json` and `model-routing.json` only; `provider.credentials.json` and
  `opencode.jsonc` are read-only by design but not hash-asserted yet (checker D4 finding F4,
  non-blocking).
- Checker round 1 (2026-12-06): F1–F8 were non-blocking and are addressed in this revision
  (F3 `O3b`, F4 `P5`, F5 `B6`, F6 `O2`/`O8`, F8 `--update-doc`, F1 durable copy, F7 D1 metadata,
  F2 regenerated D3 doc). The checker should confirm them in round 2.
- Checker round 2 left N1–N3; they are now addressed: `P6` (probe 401), `P7` (probe connection
  failure), `B6` (real busd refuses a wrong key with 401), and the D3 doc method wording.
  The case count moved 44 → 46; the current durable copy is `d3-caio-2026-12-06-eval.json`.

## 6. Sign-off

| Gate | Checker | Date | Verdict | Evidence |
|:--|:--|:--|:--|:--|
| D1 review | Reality Checker (round 1) | 2026-12-06 | PASS | all five questions answered; F7 metadata fixed |
| D2 replay | Reality Checker (round 1) | 2026-12-06 | PASS | 30/30 · exit 0 on `6e7020e` |
| D3 review | Reality Checker (round 1) | 2026-12-06 | PASS (evidence) | 41/41 spot-checked; F2–F6 addressed → round 2 |
| D4 (other person runs this runbook) | Reality Checker (independent, fresh context) | 2026-12-06 | **PASS** | replay at `11beb14`: §3.1 30/30 exit 0 · §3.2 44/44 exit 0 · §3.3 VERIFY PASSED (identical hashes) · §3.4 35 passed exit 0 · 11 D3 rows spot-checked (incl. Q2/O5/X1/B3/B5/B6/P5/O3b) · non-blocking F1–F4 |

**Promotion rule:** CAIO becomes operational in `config/departments.json` only after D1–D3 pass with
an independent checker and the Owner-approved promotion is applied (done: `170c922`, D4 signed 2026-12-06). The registry is updated by the
checker/CEO only (`profiles/CERTIFICATION-REGISTRY.md`).
