# Task 3 Evidence: Prompt Caching — 2026-12-26

## What was set

Provider-level cache TTL for `opencode-go` (the only level the V2 runner sends):

- Repo (tracked): `opencode.jsonc` → `providers.opencode-go.settings.cache.ttl = "30m"`
- Global (this machine): `~/.config/opencode/opencode.json` → same `"30m"`

Removed the earlier attempt at `agents.*.settings.cache.ttl` in the global
config: agent-level cache settings are not sent by the V2 session runner
(docs: configure cache on provider/model/variant instead).

## Critical finding (verified live, not guessed)

`beam-contributor` is served via an OpenAI Responses-style route whose
upstream accepts **only** `prompt_cache_options.ttl = "30m"`.

- `"5m"` → `provider.invalid-request` (400): `Invalid value for
  'prompt_cache_options.ttl': value is not one of the allowed values ["30m"]`
- `"1h"` → same rejection class (not tested; only `"30m"` is allowed)

So the earlier `"1h"`/`"5m"` values would have broken every opencode-go
request. `"30m"` is the only valid value for this route.

## Live test (HTTP API, 2 sequential sessions, identical long prefix)

| Call | input tokens | cache.read | output |
|------|-------------|-----------|--------|
| call1 | 2,032 | 49,152 | 1 |
| call2 | 48 | 51,136 | 2 |

Call 2 served ~51k tokens from cache (input dropped 2,032 → 48).
Both replies: `OK`. No 400 errors after the fix.

## Caveat

`cache.write` reports 0 on this subscription route (not billed/reported),
but `cache.read` hits are real and repeatable. First call still reads the
~49k-token baseline context (instructions + tools) from cache.
