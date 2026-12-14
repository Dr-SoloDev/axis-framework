# POOL-AUDIT-D1 — `"pool": true` (OpenCode 2.5.1 shared MCP connection) feasibility audit

> Owner อนุมัติดำเนิน audit 2026-12-15 · D1 note + D2 evidence · base `origin/main` `ff97023`
> Branch `docs/pool-audit` · worktree `/tmp/opencode/pool-audit` · **ไม่แก้ config จริง / ไม่ restart MCP / ไม่อ่าน-เขียน `opencode.db`**

## 0. Verdict — **NO-GO** (สำหรับ 10 local `axis_mcp` servers ในสภาพปัจจุบัน)

| เหตุผล | หลักฐาน |
|:--|:--|
| 1. 10/10 server ผูกกับ location (data root = checkout ที่ process import) — pooled process จาก location แรกจะให้ session อื่นอ่าน/เขียนผิด tree | §3 matrix · `axis_mcp/paths.py:84-117,197-214` · `scripts/pool-audit-evidence.py` data_roots |
| 2. config ปัจจุบัน `"cwd": "."` → pool key ของ OpenCode **รวม resolved absolute cwd** → key ต่างกันทุก location อยู่แล้ว → **ไม่ได้ลด process count ข้าม location** (เปิดไปก็ไม่มีอะไรแชร์) | §2 pool key · §4 key table (unique = 4/4) |
| 3. ทางเดียวที่จะให้แชร์ข้าม location = ตั้ง fixed absolute `cwd` → ทุก location ใช้ checkout เดียวกัน → เขียนผิด tree 9 ตัว | §2, §3 |
| 4. ผลตอบแทนที่เหลือ (แชร์เฉพาะ client ที่ชี้ directory เดียวกันเป๊ะ) ไม่คุ้มกับความเสี่ยง + ไม่มีเคสใช้งานที่วัดได้ใน org ตอนนี้ | §5 baseline 28 procs/3 locations ปกติ |

**ไม่เสนอ PILOT** สำหรับ 10 servers นี้; ถ้า Owner overrides ดู pilot design (D2-ready) ใน §6 — ตัวชี้วัดที่คาดว่าจะได้คือ "2 processes, ไม่มี sharing" ซึ่งยืนยัน NO-GO. บันทึก parked/NO-GO ไว้ใน `docs/runbooks/WORKTREE-MCP-CONTRACT.md §9`.

---

## 1. D1 (1 หน้า)

**งานคืออะไร** — ตัดสินด้วยหลักฐานว่า OpenCode 2.5.1 `"pool": true` (share MCP connection ข้าม directory ที่ config เหมือนกัน) ปลอดภัย/คุ้มค่าสำหรับ SoloCorp local MCP 10 ตัว (`central-bus`, `cto`, `content-creator`, `departments`, `sales`, `cmo`, `web3`, `cfo`, `coo`, `axis-status`) หรือไม่ และถ้าใช้ต้องเปิดแบบไหนกับ location แบบไหน — ก่อนถึงขั้นเปิดใน config จริง

**ทำไมต้องใช้ agent (ไม่ใช่คนนั่งเดา)** — คำตอบขึ้นกับ 3 อย่างที่ต้องอ่านโค้ด/ไบนารีจริงพร้อมกัน: (ก) logic pool negotiation/key ใน bundled CLI v2.5.1 (ไม่มีเอกสาร schema ครบใน repo), (ข) 10 server modules ใช้ cwd/relative path/data root ตัวไหน (ต้องตาม import-time constants หลายไฟล์), (ค) config ที่ต่างกันจริงใน 3 locations ที่เปิดพร้อมกัน. agent ตรวจได้ซ้ำได้ด้วย `scripts/pool-audit-evidence.py` + tests — คนเดาจากชื่อ flag จะตอบผิดว่า "เปิดแล้วลด procs" (จริงคือ key ไม่ match)

**ใช้ agent + เครื่องมืออะไร** — Architect (พี่ทรงศักดิ์): `git`/worktree ใหม่ `/tmp/opencode/pool-audit` (ไม่แตะ worktree อื่น), อ่าน `/opt/OpenCode/resources/opencode-cli` binary (schema `Mcp.LocalConfig`/`Mcp.Protocol`, pool service code, log strings), อ่าน `axis_mcp/**` + `opencode.jsonc` ทุก location (read-only), `/proc` process scan, `opencode.log` timestamps, Python import-time probe (`PYTHONDONTWRITEBYTECODE=1`), pytest targeted

**ขอบเขตสิทธิ** — read-only + เอกสาร + worktree ใหม่ชั่วคราวเท่านั้น: ห้ามแก้ `opencode.db`, `.env`, secrets, config จริง; ห้าม restart/spawn MCP; ห้ามเปิด `"pool": true` ใน config ที่ใช้ร่วมกัน; commit เฉพาะ docs/scripts/tests บน branch `docs/pool-audit`

**เส้นชัย / เกณฑ์ตัดสิน**

| ผล | เงื่อนไข |
|:--:|:--|
| **GO** | pool key ตรงข้าม location ที่ต้องการแชร์ได้จริง **และ** ทุก server ที่เปิด pool เป็น location-agnostic (ผลลัพธ์/ไฟล์ไม่ขึ้นกับ checkout) **และ** มีเคสลด procs/เวลาได้จริงโดยไม่ทำให้ correctness เสีย |
| **PILOT** | ยังไม่ครบ GO แต่มี server/location คู่ที่พิสูจน์ได้ว่าปลอดภัย (read-only/stateless) และตัวชี้วัดวัดได้ → ทำตาม §6 |
| **NO-GO** | มี server ที่ location-bound หรือ pool ไม่แชร์ข้าม location อยู่แล้ว → **ผลที่ได้: 10/10 RISKY + key ต่างทุก location → NO-GO** |

---

## 2. D2 evidence — OpenCode 2.5.1 pool semantics (จาก bundled CLI)

แหล่ง: `/opt/OpenCode/resources/opencode-cli` (opencode v2.5.1) — zod schema `Mcp.LocalConfig` (offset ~174157678), pool service `@opencode/McpPool` (~180146700–180162600), log strings (~122458952), host log

| หัวข้อ | ข้อเท็จจริง | หลักฐานในไบนารี |
|:--|:--|:--|
| ที่ตั้ง flag | **per-server** `pool: boolean` ได้ทั้ง `Mcp.LocalConfig` และ `Mcp.RemoteConfig` (ไม่ใช่ global) | `class Oj ... Mcp.LocalConfig` มี `protocol:krH`, `pool:S` |
| default | **local: false** (`pool === true && D.local === true`), **remote: true** (`pool !== false`); `D` = `@opencode/Environment`, `D.local` true สำหรับ local desktop host | `i$=(pH,gH,A$)=>{... gH.type==="remote"?gH.pool!==!1:gH.pool===!0&&D.local===!0 ...}` |
| เงื่อนไข protocol | ต้องไม่ใช่ `"legacy"` — ต้อง negotiate modern (`2026-07-28`); server legacy → log `mcp pool ignored: server speaks an older protocol` | `connect(...shared)` + `events.legacy` |
| เงื่อนไข local cwd | local server ต้องมี `cwd` ใน config (defined) ไม่งั้น log `mcp pool ignored: local server has no fixed cwd, so each directory runs its own` — `cwd: "."` นับว่ามี (ค่านี้ผ่าน resolve) | `connection.start` string |
| **pool key** | payload = `{clientInfo, skills, apps, type, timeout{startup,catalog,execution}, protocol(config.protocol ?? "auto"), disabled:null, pool:null, plane:"host", command, **cwd: resolveCwd(directory, config.cwd)** , environment(hash|null), codemode:null}` → serialize (hash) เป็น key. `resolveCwd=` path.resolve(directory, cwd) | `Hu(H)` + caller `TD = l$(EL.directory, EL.target.config.cwd)`; `kfH=(i,g)=>g?A3(i,g):i` |
| key ไม่รวม | `name`, `description`, `disabled` (null), `pool` (null) | `Hu` payload |
| แชร์อะไร | connection เดียว (`shared:true`): tools / prompts / resources / skills / instructions + elicitation multiplex + events fan-out; refcount `holders` — เหลือ 0 holder → stop process (respawn when needed) | `R.holders`, `k(...) if(O.holders.size>0) ... stop` |
| failure behaviour | ถ้า share ไม่ได้ → fallback private: `mcp pool ignored: server refused the shared connection` / `... speaks an older protocol` | pool service events |
| ข้อจำกัด | `resolveCwd` มีผลกับ **pool key** → local server ที่ `cwd` เป็น relative (`.`): key = absolute ของ session directory **ต่อ location** | `l$=async(pH,gH)=>...McpStdio.resolveCwd(pH,gH)` |

**ผลต่อ SoloCorp config ปัจจุบัน (`"cwd": "."`)** — pool key ของแต่ละ location ไม่เท่ากัน (resolved cwd = location absolute) → แม้เปิด `"pool": true` ก็จะไม่มี connection ใดถูกแชร์ข้าม location; **pool key ต่างกัน 4/4 locations** สำหรับ `axis-status` และ `content-creator` (ดู §4). เปิด `pool` ให้ local servers ตอนนี้จึงไม่มี benefit ที่-target และเพิ่มความเสี่ยงเฉพาะกรณีมี client 2 ตัวชี้ directory เดียวกันเป๊ะ.

---

## 3. D2 evidence — cwd-sensitivity matrix (10 servers, main `ff97023`)

`axis_mcp.paths`: `PACKAGE_ROOT = __file__.parent` → `CANDIDATE_ROOT = parent` → `checkout_root()` เมื่อเจอ `pyproject.toml` + `axis_mcp/module_registry.py` → `data_root()` = **checkout root ของ code ที่ import**; `workspace_dir()` ก็ checkout root เดียวกัน (`paths.py:84-117`, `197-214`). หลาย module ผูก path **ตอน import** (`BUS_ROOT`, `TASKS_ROOT`, registry state) — process เดียวมี location เดียวถาวร.

| # | server (`module`) | ผูก location ตรงไหน (อ้างไฟล์:บรรทัด) | cwd/git | verdict | ผลถ้า pooled จาก A (session B เรียก) |
|:-:|:--|:--|:--|:--:|:--|
| 1 | `central-bus` (`axis_mcp.bus_mcp`) | `bus_store.BUS_ROOT = paths.central_bus_dir()` ตอน import (`axis_mcp/bus_store.py:21`) → `submit/fetch/list` เขียน-อ่าน `central_bus/<dept>/` (bus_mcp.py:33-52) | — | **RISKY** | B เขียน payload ลง `A/central_bus/` |
| 2 | `cto` (`axis_mcp.cto.server`) | `ROOT=__file__...` (`cto/server.py:19`); `DB_PATH=ROOT/central_bus/cto.db` (`cto/shared/db.py:12-13`); builds `ROOT/central_bus/cto/builds` (`cto/modules/engineering_module.py:35,236-238`); QA `ROOT/central_bus/content/qa_results` (`cto/modules/qa_module.py:38-42`) | — | **RISKY** | cto.db/builds/qa_results ของ B ไปลง A |
| 3 | `content-creator` (`...content_mcp`) | `bus_store.BUS_ROOT` (`content_service.py:464,575,1250,2417,2449`), content root `BUS_ROOT/content` (`:2417`, guard `:4164`), `TaskTracker` `TASKS_ROOT=central_bus_dir()/content/tasks` (`task_tracking.py:30`), `ModuleRegistry` state `central_bus_dir()/module-registry.state.json` (`module_registry.py:95`), media subprocess env `SOLOCORP_BUS_ROOT=BUS_ROOT` (`content_service.py:2194`) | `asset_path` อ่าน profiles จาก checkout (`paths.py:262-283`) | **RISKY** | artifact/media/task/registry ของ B ไปลง A (write volume สูงสุด) |
| 4 | `departments` (`...department_mcp`) | `bus_store` (`department_mcp.py:39,158-189`); `profile_data` `ROOT=/profiles`, `REGISTRY_PATH/BUS_ROOT` ตอน import (`profile_data.py:22-28,232,244`) | — | **RISKY** | bus I/O + registry state ไป A; profile/roster อ่านจาก A |
| 5 | `sales` (`...sales_mcp`) | `paths.ensure_workspace_dir("sales")` (`sales_mcp.py:86`) → `workspace_dir()=checkout` (`paths.py:197-227`) → `sales/{pipeline,targets,signals,activities.jsonl}` | — | **RISKY** | B อ่าน/append `A/sales/*` (append-only log ปนกัน) |
| 6 | `cmo` (`...cmo_mcp`) | `ensure_workspace_dir("marketing")` (`cmo_mcp.py:84`) | — | **RISKY** | B อ่าน/append `A/marketing/*` |
| 7 | `web3` (`...web3_mcp`) | `ensure_workspace_dir("web3")` (`web3_mcp.py:88`) | — | **RISKY** | B อ่าน/append `A/web3/*` |
| 8 | `cfo` (`...cfo_mcp`) | `ensure_workspace_dir("finance")` (`cfo_mcp.py:64`); `paths.bus_dir()/system/token-ledger.jsonl` (`:71`); `central_bus_dir()/content/llm-usage.jsonl` (`:174`); `asset_path("config/model-prices.json")` (`:180`) | — | **RISKY** | B อ่าน finance/ledger ของ A (ผิดงบ/ledger) |
| 9 | `coo` (`axis_mcp.coo`) | ไม่มีไฟล์ artifact; เรียก busd HTTP (`127.0.0.1:8099`, `coo.py:39,57-...`) — busd shared; แต่ `runtime_freshness` (`coo.py:33,108,194`) = source tree ของ spawn; `_api_key()` → `solocorp_secrets.admin_key()` → `<data_root>/secret/admin.key` ของ spawn (`solocorp_secrets.py:45-48,75-...`) | — | **RISKY (low)** | ส่วนใหญ่ stateless แต่ admin key + freshness metadata มาจาก A |
| 10 | `axis-status` (`axis_mcp.status.server`) | `PROJECT_ROOT=__file__.parents[2]` (`status/sources.py:31`) → cto.db `:352`, content dir `:453`, **`git -C PROJECT_ROOT`** `:636`, codegraph `:789`, package mtime `:206`; ทุก probe ตอบ "ของ checkout ตัวเอง" (read-only) | git branch/HEAD/status ของ A | **RISKY** | B ได้ status/git ของ A (วัดผิด location — read-only ไม่ทำข้อมูลเสีย แต่เชื่อไม่ได้) |

**สรุป:** **RISKY 10/10 · SAFE 0 · UNKNOWN 0** — ทุก process ถือ location ผ่าน `data_root()`/module constants; ไม่มี server ใดที่ pooled ข้าม checkout ได้โดยไม่ผิดผลลัพธ์. ยืนยันด้วย `scripts/pool-audit-evidence.py`: `data_root/bus_root/tasks_root` ของแต่ละ checkout = checkout นั้น ๆ (ทั้ง 4 locations).

---

## 4. D2 evidence — config diff ข้าม location (pool key grouping)

`mcp.servers` ต่อ location (snapshot 2026-12-15 ~04:40 local):

| location | servers | protocol บน 10 axis | ต่างจาก main |
|:--|--:|:--|:--|
| `/data/projects/Lab-solocorp-os2.4` (`work/wave4-1` `dcf571e`) | 11 (+stealth disabled) | **ไม่มี** (`auto`) | ไม่มี pin + ยังไม่รวม #210 |
| `stellar-comet` (`fix/mcp-location-identity-pr`) | 11 | `2026-07-28` | เหมือน `main` (`ff97023`) |
| `main` (`/tmp/opencode/pool-audit`, `ff97023`) | 11 | `2026-07-28` | — |
| `witty-otter` | **13** (+`legal-new`, `sales-new` disabled) | **ไม่มี** (`auto`) | config เดินหน้าแยก |

pool key (mirror `Hu`; script `pool_key`) — `axis-status` (และ `content-creator`, ค่าเดียวกันเชิง pattern) unique **4/4 locations**:

| location | resolved cwd | pool key (16 hex) |
|:--|:--|:--|
| `/data/projects/Lab-solocorp-os2.4` | `/data/projects/Lab-solocorp-os2.4` | `22e585be672b052f` |
| `.../worktree/e64046/stellar-comet` | `.../stellar-comet` | `56ec8ed3f2741241` |
| `.../worktree/e64046/witty-otter` | `.../witty-otter` | `388f80fabe90baa2` |
| `/tmp/opencode/pool-audit` | `/tmp/opencode/pool-audit` | `b03cb4372889ae46` |

→ แม้ config "เหมือนกัน" ระหว่าง stellar-comet กับ main (`ff97023`) pool key ก็ยังต่างเพราะ resolved cwd; และ `/data`/witty ต่างซ้ำเพราะ `protocol` (`auto` vs `2026-07-28`) + cwd.

---

## 5. Baseline (read-only; snapshot ต้น audit 04:37–04:42 local)

- procs: `restart-mcp.sh` dry-run → **28 generations / 3 locations** (`/data 10`, `stellar-comet 10`, `witty-otter 8`), `stale: 0`, `unknown: 0`, `duplicate modules: 0`
- warm connect latency (opencode.log, reconnect ชุด 04:36): ต่อ server `1.24–1.44 s` (central-bus 1430 ms, cto 1292, axis-status 1308, departments 1260, content 1436, cfo 1244, cmo 1265, coo 1235, sales 1263, web3 1264); 10 servers ต่อเนื่อง 13.3 s (21:36:03.713Z → 21:36:17.019Z)
- import time (merged main worktree, fresh subprocess): `1.43–1.87 s`/module (cfo 1.43, departments 1.49, coo 1.53, cmo 1.55, sales/web3 1.58, status 1.59, bus 1.62, cto 1.81, content 1.87)
- cold-start hazard ที่เกิดจริง: 20:18Z content-creator probe 5 s timeout → span 7.1 s → legacy fallback fail (แก้ด้วย protocol pin ใน #210)
- หมายเหตุ: ระหว่าง audit (04:43+) session อื่นเปิด location เพิ่มหลายชุด (เห็น `/data` 20 procs, `neon-island`, `shiny-orchid`, `brave-tiger`, …) — **ไม่ได้แตะ/restart**; ตัวเลข baseline ข้างบนคือ snapshot แรกของ audit

---

## 6. Pilot design (D2-ready — ทำเมื่อ Owner overrides NO-GO เท่านั้น)

**ทำไมไม่เสนอ:** ตาม §2–§4 ผลที่คาดหมายคือ pool key ไม่ตรง → ไม่มี sharing → ไม่มีอะไรให้ pilot. ถ้า Owner ต้องการพิสูจน์ด้วยการรันจริง (ไม่ใช้ config ที่ใช้ร่วมกัน):

- **location คู่:** `/tmp/opencode/pool-pilot-a` และ `/tmp/opencode/pool-pilot-b` — git worktree ใหม่จาก `origin/main` + symlink `.venv` (worktree-setup contract), config คัดลอกจาก `main`
- **server ที่ให้ pool:** **`axis-status` ตัวเดียว** (read-only, ไม่เขียนไฟล์; ปลอดภัยสุด) เพิ่ม `"pool": true` ใน `mcp.servers.axis-status` ของทั้ง 2 config — ไม่แตะ location อื่น
- **ขั้นตอน:** (1) สร้าง 2 worktrees (2) ใส่ `"pool": true` (3) เปิด session ใน A ก่อน → ดู `pgrep -af 'axis_mcp.status.server'` + cwd (4) เปิด session B → ดูจำนวน process/key (5) เรียก `axis_status(force=True)` จาก B → ดู `detail.git.{branch,head}` + `cto/content`
- **ตัวชี้วัด:** (a) จำนวน axis-status procs ของ A+B (`1` = pooled, `2` = not pooled — คาดว่า **2**), (b) B connect latency (`<100 ms` = shared, `~1.3 s` = private), (c) correctness B ต้องเห็น `git.branch` ของ B (ถ้าเห็นของ A = **FAIL**), (d) ไม่มีไฟล์/process หลงเหลือหลังปิด
- **revert criteria:** ผล B เป็นของ A / มี write ใด ๆ ใน A / process leak / host error → หยุดทันที
- **คำสั่ง revert:** ลบ `"pool": true` ออกจาก 2 config → `opencode api post "/api/experimental/mcp/axis-status/connect?location[directory]=<A|B>"` (ทั้งคู่) → `bash scripts/restart-mcp.sh --kill-pids <pilot pids>` → `git worktree remove /tmp/opencode/pool-pilot-a /tmp/opencode/pool-pilot-b`

---

## 7. Evidence commands (reproducible, read-only)

```bash
# evidence script (ใน worktree นี้)
PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 .venv/bin/python3 scripts/pool-audit-evidence.py
# → pool_key (axis-status/content) unique=4, config server_count, data_roots, process_counts, latency_tail

# guard tests
PYTHONPATH=. .venv/bin/python3 -m pytest tests/test_pool_audit_evidence.py -q
# → 5 passed (relative cwd → key ต่าง / fixed abs cwd → key เท่ากัน / protocol=legacy / no pool:true in repo config / collect read-only)
```

## 8. Re-check triggers (when NO-GO could become PILOT/GO)

1. OpenCode เปลี่ยน pool key ให้ไม่รวม resolved cwd (เช่น key ด้วย config อย่างเดียวแล้ว host ส่ง workspace/location ต่อ call) — ต้อง audit binary รุ่นใหม่ซ้ำ
2. `axis_mcp` ถูก refactor ให้รับ data root/workspace ต่อ request (location-agnostic) — งานใหญ่ ไม่ทำเฉพาะเพื่อ pool
3. มี client หลายตัวชี้ directory เดียวกันเป๊ะ (เช่น desktop + CLI บน location เดียว) และต้องการประหยัด 1 process — ผลตอบแทนเล็ก (1.3 s × 1) เทียบความเสี่ยง

**คำตัดสินที่ต้องการจาก Owner/CEO:** ยอมรับ NO-GO นี้ (default) หรือ override ให้ทำ pilot §6; `"pool": true` ต้องไม่ถูกเพิ่มใน `opencode.jsonc` ของ repo จนกว่าจะเปลี่ยนคำตัดสิน — guard ที่ `tests/test_pool_audit_evidence.py::test_shipped_config_has_no_pool_enabled_and_pins_protocol`
