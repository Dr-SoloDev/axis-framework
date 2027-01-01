# Task 4 Evidence: Retry + Exponential Backoff — 2026-12-26

## Problem found in existing code

- Timeout branch: `continue` immediately — **no sleep at all** between
  retries (3 attempts × 60s timeout hammering the same model).
- Generic-error branch: `await asyncio.sleep(attempt)` — linear 1s/2s,
  no jitter, no cap.
- HTTP wrapper (`think_http`): single attempt, then fallback.

Dead-model break and quota-stop-chain behavior were already correct
and are preserved unchanged.

## Fix (`workers/llm_provider.py`)

New shared helper `_backoff_delay(attempt, jitter=None)`:

```
delay = min(cap, base * 2**(attempt-1)) + U(0, jitter_frac * delay)
```

Env-tunable (read at call time):
- `SOLOCORP_LLM_RETRY_BASE_S` default 1.0
- `SOLOCORP_LLM_RETRY_MAX_S` default 30.0
- `SOLOCORP_LLM_RETRY_JITTER` default 0.25 (fraction)

Applied in all three retry paths: timeout branch, generic-error
branch, and HTTP wrapper (2 attempts before subprocess fallback).
Each retry logs the delay.

## Tests

New `tests/test_llm_retry_backoff.py` (7 tests, deterministic —
`random.uniform` patched to 0, ledger quota/budget/record mocked):

- backoff sequence jitter=0: 0.01 / 0.02 / 0.04 / 0.08 (base env 0.01)
- cap respected (attempt 30 → 30s)
- jitter within bounds over 50 samples
- invalid env value falls back to default
- generic error: 4 models × 3 attempts, sleeps [0.01, 0.02] per model
- timeout regression: sleeps now happen (previously zero)
- HTTP wrapper: 2 attempts, 1 sleep, then subprocess fallback

Results:
- `tests/test_llm_retry_backoff.py`: **7 passed**
- Related suites (`test_llm_fallback`, `test_llm_provider_cmd`,
  `test_mirror_llm_reliability`): **46 passed**
- Live smoke after change: `think()` → "Hello", `think_http()` → "Hello"
