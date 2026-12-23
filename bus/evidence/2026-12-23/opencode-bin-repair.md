# OpenCode binary path repair — 2026-12-23 (CEO)

## Symptom (tooling gap found while building the benchmark)
- `workers/llm_provider._CMD` default = `~/.opencode/bin/opencode` → **dangling symlink** to `/opt/OpenCode/resources/opencode-cli` (target missing).
- `opencode` on PATH (nvm, v1.19.5) fails on `run`: `no such column: project_id` (DB schema vs CLI mismatch).
- Consequence: `workers.llm_provider.think()` broken; token-ledger rows at 05:30Z show `Errno 2: ... /.opencode/bin/opencode` (ok:false).
- Working binary present: `/home/drsolodev/.local/share/rune-opencode.stable/cli/2.6.6-x64-5328c4344c27/opencode-cli` (opencode v2.6.6 — the CLI the running OpenCode service uses).

## Repair
1. `mv ~/.opencode/bin/opencode ~/.opencode/bin/opencode.broken-symlink-20261223` (kept for audit)
2. Wrote a POSIX sh wrapper at `~/.opencode/bin/opencode` that execs the newest `rune-opencode.stable/cli/*/opencode-cli` (sorted -V); exits 127 with a message if none.
3. `chmod +x ~/.opencode/bin/opencode`

## Verification (commands + outputs)
```
$ ~/.opencode/bin/opencode --version
opencode v2.6.6
$ ~/.opencode/bin/opencode run --agent plan --model opencode-go/deepseek-v4.1-flash "Reply with the single word: OK"
OK
$ python -c "asyncio.run(think(\"Reply with the single word: OK\", model=\"opencode-go/deepseek-v4.1-flash\"))"
result: 'OK'   exit=0
$ tail -1 bus/system/token-ledger.jsonl
{"agent": "unknown", "model": "opencode-go/deepseek-v4.1-flash", "session_id": "ses_llm1072d8d97a3949f5b692", "ok": true, "duration_ms": 4610, "prompt_chars": 30, "result_chars": 2, "error": "", "requests": 1, "input": 34699, "output": 3, "reasoning": 0, "cache_read": 1536, "cache_write": 0, "cost": 0.0, "ts": "2026-12-23T14:28:52+07:00"}
$ python (harness _find_opencode)
found: /home/drsolodev/.opencode/bin/opencode
version: opencode v2.6.6
```

## Notes
- No repo code changed for this fix (external tooling path only; within allowed ~/.opencode/**).
- Harness resolves: OPENCODE_BIN → ~/.opencode/bin/opencode → rune CLI glob → PATH; records binary + version in benchmark JSON.
- MCP restart history from earlier the same day: 9 stale generations restarted (commit cd3849e).
