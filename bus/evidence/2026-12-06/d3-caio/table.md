| # | Case | Tool | Expected | Actual | Verdict |
|:--|:--|:--|:--|:--|:--:|
| A1 | department info advertises all 9 tools and its phase | `caio_department_info` | tools=9 · head=คิว (Q) · planned=true · phase starts 2B | tools=9 head=คิว (Q) phase=2B — Apply (workers only) | **PASS** |
| A2 | missing data sources are unavailable; shipped policy assets stay readable | `caio_department_info` | data sources false when absent · routing/prices stay available via the repo asset | unavailable=['app_usage', 'provider_config', 'quota', 'token_ledger'] available=['model_prices', 'model_routing'] | **PASS** |
| R1 | a known kind returns the policy route without applying it | `caio_route_optimal_model` | primary=prov/alpha · fallbacks=[prov/beta] · applied=false | primary=prov/alpha applied=False | **PASS** |
| R2 | an unknown kind is refused, not guessed | `caio_route_optimal_model` | status=unknown · applied=false · supported=[coding, reasoning] | status=unknown supported=['coding', 'reasoning'] | **PASS** |
| R3 | a mixed brief follows the documented keyword priority | `caio_route_optimal_model` | brief with code + สรุป → coding (coding is checked first) | task_kind=coding | **PASS** |
| R4 | an empty request returns unknown with an empty kind | `caio_route_optimal_model` | status=unknown · task_kind='' | status=unknown kind='' | **PASS** |
| R5 | a corrupt routing policy is invalid_data | `caio_route_optimal_model` | error=invalid_data | error=invalid_data | **PASS** |
| R6 | a null primary is invalid policy, not a guess | `caio_route_optimal_model` | error=invalid_data (the unknown branch is unreachable dead code) | error=invalid_data | **PASS** |
| Q1 | cross-source usage is deduped only when provable | `caio_model_quota` | requests=2 · tokens=165 · cost=0.75 · duplicates=1 · no overlap risk | today={'cost_complete': True, 'requests': 2, 'tokens': 165, 'total_cost_usd': 0.75, 'unknown_cost_entries': 0} dupes=1 | **PASS** |
| Q2 | unprovable overlap returns null, never a wrong sum | `caio_model_quota` | overlap_risk=true · usage.today=null | risk=True today=None | **PASS** |
| Q3 | a single source is summed without fake dedupe | `caio_model_quota` | ledger only → requests=2 · tokens=165 · reason mentions single source | today={'cost_complete': True, 'requests': 2, 'tokens': 165, 'total_cost_usd': 0.75, 'unknown_cost_entries': 0} reason=single source in window: token-ledger | **PASS** |
| Q4 | a bad JSONL line is counted, not fatal | `caio_model_quota` | status=ok · token-ledger bad_lines=1 | status=ok bad=1 | **PASS** |
| Q5 | a model filter normalises the provider prefix | `caio_model_quota` | model=prov/m1 matches m1 → ledger today requests=1 · tokens=150 | requests=1 tokens=150 | **PASS** |
| Q6 | an expired quota lock is not reported as locked | `caio_model_quota` | lock.locked=false | locked=False | **PASS** |
| Q7 | unset limits are null, never invented | `caio_model_quota` | limits=null · limits_source=unset | limits=None source=unset | **PASS** |
| Q8 | no usage source at all is missing_data | `caio_model_quota` | error=missing_data | error=missing_data | **PASS** |
| Q9 | an entry without cost keeps the total honest | `caio_audit_token_usage` | cost=0.75 known · cost_complete=false · unknown=1 | cost=0.75 complete=False | **PASS** |
| Q10 | a negative cost is treated as unknown, not subtracted | `caio_audit_token_usage` | cost stays 0.75 · unknown_cost_entries=1 | cost=0.75 unknown=1 | **PASS** |
| U1 | days below one is clamped to one | `caio_audit_token_usage` | days=0 → days=1 | days=1 | **PASS** |
| U2 | days above a year is clamped to 366 | `caio_audit_token_usage` | days=9999 → days=366 | days=366 | **PASS** |
| U3 | audit reports per-source and deduped totals together | `caio_audit_token_usage` | combined requests=2 · duplicates=1 · ledger entries=2 · app entries=1 | combined=2 dupes=1 | **PASS** |
| P1 | a missing provider config is unconfigured | `caio_provider_health` | status=unconfigured · network_called=false | status=unconfigured | **PASS** |
| P2 | a corrupt provider config is invalid_data | `caio_provider_health` | error=invalid_data | error=invalid_data | **PASS** |
| P3 | a credential can come from the 0600 file instead of env | `caio_provider_health` | status=configured · credential_source=file | status=configured source=file | **PASS** |
| P4 | a probe without base_url is skipped, not called | `caio_provider_health` | probe=skipped · network_called=false | probe=skipped network=False | **PASS** |
| P5 | an explicit probe really calls the provider and reports it | `caio_provider_health` | probe=true → GET /models · 200 · network_called=true · latency reported | network=True status=200 path=/models | **PASS** |
| P6 | a probe HTTP error is surfaced with its status | `caio_provider_health` | probe=true → 401 · ok=false · http_status=401 · network_called=true | ok=False http=401 network=True | **PASS** |
| P7 | a probe connection failure is reported, not raised | `caio_provider_health` | probe to a closed port → ok=false · error string · no http_status | ok=False error=URLError: <urlopen error [Errno 111] Con | **PASS** |
| O1 | apply refuses without a 429/402 quota lock | `caio_apply_route` | no lock → LOCK_REQUIRED · force without reason → FORCE_REASON_REQUIRED | no_lock=LOCK_REQUIRED forced=FORCE_REASON_REQUIRED | **PASS** |
| O2 | apply refuses an unknown kind and an out-of-range TTL | `caio_apply_route` | sales → UNKNOWN_TASK_KIND · ttl 181/0/-5 → INVALID_TTL | kind=UNKNOWN_TASK_KIND ttl181=INVALID_TTL ttl0=INVALID_TTL ttl-5=INVALID_TTL | **PASS** |
| O3 | apply refuses a model that is not in the routing policy | `caio_apply_route` | model=free/random → MODEL_NOT_IN_CONFIG | error=MODEL_NOT_IN_CONFIG | **PASS** |
| O3b | a forced apply bypasses the lock and is audited as forced | `caio_apply_route` | no lock + force + reason → applied · forced=true · log forced=true | applied=True forced=True log_forced=True | **PASS** |
| O4 | apply switches to the fallback, never the locked model | `caio_apply_route` | locked prov/alpha → applied prov/beta · active · mode 0600 · ttl≤300 | model=prov/beta mode=0o600 ttl=299 | **PASS** |
| O5 | an active override cannot be replaced | `caio_apply_route` | second apply → OVERRIDE_ACTIVE | error=OVERRIDE_ACTIVE | **PASS** |
| O6 | revert restores the previous chain, then removes it | `caio_revert_route` | apply over expired doc → revert restores it (inactive) → revert removes | restored=prov/old active=False | **PASS** |
| O7 | more than 3 applies in an hour is refused | `caio_apply_route` | 4th apply within 60 min → THRASH_GUARD | error=THRASH_GUARD | **PASS** |
| O8 | a corrupt override file is ignored; revert without one refuses | `caio_route_status` | corrupt file → active=false · override=null · revert → NO_OVERRIDE | active=False revert=NO_OVERRIDE | **PASS** |
| O9 | every switch decision is audited with the actor | `route-switches.jsonl` | actions include apply/revert/refuse · actor=caio on every line | entries=19 actions=['apply', 'refuse', 'revert'] | **PASS** |
| B1 | a dry run publishes nothing but shows the payload | `caio_publish_health` | status=ok · key=ai.health.snapshot · ttl=15 · no HTTP request | key=ai.health.snapshot requests=0 | **PASS** |
| B2 | an out-of-range publish TTL is refused | `caio_publish_health` | 0 → INVALID_TTL · 181 → INVALID_TTL | low=INVALID_TTL high=INVALID_TTL | **PASS** |
| B3 | a dead bus is an error, never a false success | `caio_publish_health` | status=error · error=bus_unavailable | status=error error=bus_unavailable | **PASS** |
| B4 | a real bus receives the documented fact envelope | `caio_publish_health` | POST /v1/facts · key · metadata INT · updated_by=caio · X-API-Key · version=7 | status=ok version=7 path=/v1/facts | **PASS** |
| B5 | an HTTP refusal is surfaced with its status | `caio_publish_health` | bus 422 → status=error · http_status=422 | status=error http=422 | **PASS** |
| B6 | the real busd accepts the fact and refuses a bad key | `caio_publish_health` | real busd → publish ok version=1 · fact readable · wrong key → 401 | status=ok version=1 stored=ai.health.snapshot refused=401 | **PASS** |
| X1 | the provider config, credential, routing policy and opencode.jsonc were never modified | `files` | sha256(provider.json, model-routing.json, provider.credentials.json, opencode.jsonc) identical before and after | provider=3b35f3d0 routing=d2e957c9 credentials=a5fb3865 opencode_jsonc=cb9eb8ce | **PASS** |
| X2 | no override or temp file is left behind | `files` | no model-override.json and no *.tmp under bus/system | leftovers=[] | **PASS** |
