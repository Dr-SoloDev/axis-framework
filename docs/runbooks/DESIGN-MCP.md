# Design MCP — Runbook (D4)

> **เป้าหมาย:** ให้คน/agent อีกคน reproduce Design MCP ได้จาก repo และได้ตัวเลขเดิม:
> **pytest 37 passed · D2 19/19 · D3 29/29 · mutation 7/7**
> **สถานะ:** D4 = เอกสารนี้ + ผลรันของผู้ตรวจอิสระ (§10) — **ผู้ทำ ≠ ผู้ตรวจ**
> **อ่านคู่กับ:** `bus/evidence/2026-12-20/design-mcp/D1-design-department.md` · `bus/evidence/2026-12-28/design-mcp/D3-design-mcp.md` · ADR-041 · ADR-042 · ADR-049 · `rules/06-certification.md`

## 1. Purpose + scope

Design MCP (ครีเอท) เป็นแผนก **design-only**: รับบรีฟ → UX flow → design-system tokens → screen spec → WCAG 2.2 AA review → critique → handoff manifest ส่งต่อ CTO

| Tool | ทำอะไร | เขียน |
|:--|:--|:--|
| `design_department_info` | head + function profile + specialist 6 คน + health + hard stops | — |
| `design_create_brief` | brief: problem · users · constraints · success metric | `central_bus/design/briefs/*.md` |
| `design_ux_flow_spec` | user flow + screen inventory/IA (อ้าง brief ได้) | `central_bus/design/flows/*.md` |
| `design_design_system_spec` | tokens color/typography/spacing/radius + components | `central_bus/design/system/*.md` |
| `design_ui_screen_spec` | layout · states (ต้องมี `default`) · responsive · copy slots (อ้าง system ได้) | `central_bus/design/screens/*.md` |
| `design_accessibility_review` | WCAG 2.2 AA checklist + findings (`criterion\|severity\|evidence\|note`) | `central_bus/design/reviews/a11y-*.md` |
| `design_critique` | design review (`area\|severity\|evidence\|note`) + tokens_checked | `central_bus/design/reviews/critique-*.md` |
| `design_handoff_pack` | handoff manifest ไป `cto` (artifact id + sha256) | `central_bus/design/handoffs/*.md` |

**ไม่ทำ:** เขียน/แก้โค้ด · deploy · publish · อนุมัติ · เรียก LLM/network · แตะ credentials · เรียก runtime/evaluator · handoff ไปแผนกอื่นนอกจาก `cto`

ทุก output (รวม error) มี `review_required: true` · success มี `approved: false` · handoff มี `published: false`
**verdict:** `block` (มี critical/high) · `revise` (medium/low) · `no_findings_recorded` (**ไม่ใช่ "ผ่าน"** — fail-closed)

## 2. Prerequisites

- Python 3.12 + repo `.venv` · รันจาก **repo root** (หรือ worktree root) · `PYTHONPATH=.`
- **ถ้ารันจาก worktree** ที่ไม่มี `.venv`: ใช้ `.venv` ของ repo หลักได้เลย (ระบุ path ตรง) เช่น
  `PYTHONPATH=. /data/projects/Lab-solocorp-os2.4/.venv/bin/python -m pytest tests/test_design_mcp.py --no-cov -q`
  (ไม่ต้อง symlink) — **working tree ต้องเป็น worktree นั้น** (ให้ `scripts/…` และ `tests/…` มาจาก worktree)
- **ไม่ต้องมี service ใด ๆ** — อ่าน/เขียนไฟล์อย่างเดียว
- ข้อมูล: `central_bus/design/{briefs,flows,system,screens,reviews,handoffs}/` (สร้างอัตโนมัติเมื่อเขียนครั้งแรก)
- `SOLOCORP_DESIGN_DIR` / `SOLOCORP_DESIGN_NOW` เป็น **test knob** ของ harness — **ห้ามตั้งใน production**
- **register แล้ว** (2026-12-28, ADR-049): operational department `design` ใน `config/departments.json` · module `design` ใน `config/module-registry.json` (disabled by default) · `mcp.servers.design` ใน `opencode.jsonc` (disabled:false) — ดู §8

## 3. Install / verify (commands + expected)

```bash
cd <repo-root-or-worktree>
export PYTHONPATH=.
# repo root → .venv/bin/python · worktree/clone ที่ไม่มี .venv → fallback ไป venv ของ repo หลัก (ดู §2)
PY="${PY:-.venv/bin/python}"; [ -x "$PY" ] || PY=/data/projects/Lab-solocorp-os2.4/.venv/bin/python

# 1) unit tests
$PY -m pytest tests/test_design_mcp.py --no-cov -q -p no:cacheprovider

# 2) D2 harness — stdio จริง + temp design dir + pinned clock (ไม่แตะ central_bus/design ของ repo)
$PY scripts/verify-design.py

# 3) D3 replay เทียบ baseline ที่ commit ไว้ (รันใน temp dir — ไม่เพิ่ม artifact ใน repo)
$PY scripts/d3_design_eval.py --verify-against bus/evidence/2026-12-28/design-mcp/D3-eval.json

# 4) fresh D3 — 29 เคส (plain run: ไม่เขียนทับหลักฐาน; เขียน artifact ใหม่ 12 ไฟล์ใต้ central_bus/design/)
$PY scripts/d3_design_eval.py

# 5) mutation — ต้องปฏิเสธก่อน แล้วจึงบังคับ + คืนไฟล์
$PY scripts/d3_design_eval.py --mutate            # exit 1 (refusal — มี D3-mutation.json อยู่)
$PY scripts/d3_design_eval.py --mutate --force    # 7/7, restored=True
git checkout -- bus/evidence/2026-12-28/design-mcp/D3-mutation.json
```

| # | Command | Expected | Exit |
|:-:|:--|:--|:--:|
| 1 | pytest | `37 passed` | 0 |
| 2 | D2 harness | `19/19 checks passed` + `result: PASS` | 0 |
| 3 | replay vs committed baseline | `VERIFY PASSED — 29 cases reproduced` (3 files; harness excluded) | 0 |
| 4 | fresh D3 | `cases=29 pass=29 fail=0` + `evidence: not written` + `result:   PASS` | 0 |
| 5а | `--mutate` (ไม่ force) | `refusing to overwrite … — use --force` | 1 |
| 5б | `--mutate --force` | `mutations=7 ok=7 restored=True` + `result: PASS` | 0 |

> ⚠️ **ลำดับสำคัญ:** replay (ข้อ 3) **ก่อน** fresh D3 (ข้อ 4) — replay รันใน temp dir และเทียบ sha ของ
> `axis_mcp/departments/design_mcp.py`, `tests/test_design_mcp.py`, `scripts/verify-design.py` กับ baseline
> · ข้อ 2 เขียน `bus/evidence/<วัน>/design-mcp/D2-eval.{json,log}` (ถ้า tracked ให้ `git checkout --` ก่อน commit)
> · ข้อ 4 เขียน artifact ใหม่ 12 ไฟล์ใต้ `central_bus/design/` (artifact id มี random suffix — ของเดิมไม่ถูกแก้) — ถ้าไม่ต้องการเก็บ ให้ `git clean -fd central_bus/design` (ระวัง: ลบ artifact เดิมด้วย)
> · ข้อ 4 **ไม่เขียนไฟล์หลักฐาน** โดยดีไซน์ · การบันทึกหลักฐานทำด้วย `--write-evidence` เท่านั้น และปฏิเสธถ้ามีอยู่แล้วโดยไม่มี `--force`
> · **อย่ารัน `--write-evidence --force` หลัง D3 ถูกเซ็น** — จะเขียนทับ doc ที่มีลายเซ็น

## 4. MCP client (stdio)

wiring แล้วใน `opencode.jsonc` (`mcp.servers.design`, `disabled: false`, 2026-12-28 — ADR-049) — fragment:

```jsonc
"design": {
  "type": "local",
  "command": ["<repo>/.venv/bin/python3", "-m", "axis_mcp.departments.design_mcp"],
  "cwd": "<repo>",
  "disabled": false
}
```

Manual stdio (ต้องได้ `ok 6 True`) — ใช้ `$PY` เดียวกับ §3 (repo root: `.venv/bin/python` · worktree: `/data/projects/Lab-solocorp-os2.4/.venv/bin/python`):

```bash
export PYTHONPATH=.
# repo root → .venv/bin/python · worktree/clone ที่ไม่มี .venv → fallback ไป venv ของ repo หลัก (ดู §2)
PY="${PY:-.venv/bin/python}"; [ -x "$PY" ] || PY=/data/projects/Lab-solocorp-os2.4/.venv/bin/python
$PY - <<'PY'
import json, subprocess, sys
p = subprocess.Popen([sys.executable, "-m", "axis_mcp.departments.design_mcp"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    text=True, bufsize=1)
def send(o):
    p.stdin.write(json.dumps(o, separators=(",", ":")) + "\n"); p.stdin.flush()
send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
      "protocolVersion":"2024-11-05","capabilities":{},
      "clientInfo":{"name":"design-runbook","version":"1.0"}}})
json.loads(p.stdout.readline())
send({"jsonrpc":"2.0","method":"notifications/initialized"})
send({"jsonrpc":"2.0","id":2,"method":"tools/call",
      "params":{"name":"design_department_info","arguments":{}}})
r = json.loads(p.stdout.readline())["result"]
payload = json.loads(r["content"][0]["text"])
print(payload.get("status"), len(payload.get("specialists") or []), payload.get("review_required"))
p.stdin.close(); p.wait(timeout=10)
PY
```

## 5. Reading the output

| `error` | ความหมาย | ทำอะไร |
|:--|:--|:--|
| `missing_field` | ฟิลด์บังคับว่าง (มี `missing: [...]`) | เติมให้ครบ |
| `invalid_text` | ข้อความมี line/control separator (newline, U+2028, tab, NUL) | ส่งหนึ่งบรรทัดต่อฟิลด์ |
| `text_too_long` | ฟิลด์/บรรทัดเกิน 1000 ตัวอักษร | ย่อ |
| `too_many_items` | รายการเกิน 50 (steps/screens/states/artifact_ids…) | แบ่งงาน |
| `too_many_findings` | findings เกิน 200 บรรทัด | แบ่งรีวิว |
| `invalid_slug` | title/target/work_id แปลงเป็น slug ไม่ได้ | ใส่อักษร/ตัวเลขอย่างน้อย 1 ตัว |
| `missing_tokens` | ไม่มี color_tokens/typography_tokens | ส่ง `name=value` ต่อบรรทัด |
| `invalid_token` | token ไม่มี `=`/`:` หรือชื่อไม่ตรง `[a-z][a-z0-9-]` หรือ value ว่าง | แก้รูปแบบ |
| `duplicate_token` | ชื่อ token ซ้ำในกลุ่มเดียวกัน | ใช้ชื่อเดียว |
| `missing_steps` / `missing_states` / `missing_responsive` | flow/screen ขาดข้อมูลบังคับ | เติม |
| `missing_default_state` | `states` ไม่มี `default` | เพิ่ม `default` |
| `missing_artifact` | อ้าง artifact id ที่ไม่มีอยู่ (มี `missing: [...]`) | ตรวจ id / สร้าง artifact ก่อน |
| `invalid_artifact_id` | id ผิดรูปแบบ (เช่น มี `/`, `..`) | ใช้ id จากผลลัพธ์ของ tool |
| `invalid_reference` | อ้าง artifact ผิดชนิด (เช่น brief_id ไปชี้ system) | ใช้ id ให้ตรงชนิด |
| `invalid_finding` | findings บรรทัดนั้นไม่ใช่ `criterion\|severity\|evidence[|note]` | แก้รูปแบบ |
| `invalid_severity` | severity ไม่ใช่ critical/high/medium/low | แก้ค่า |
| `missing_evidence` | finding ไม่มีหลักฐาน | ใส่ evidence |
| `invalid_handoff_target` | `handoff_to` ไม่ใช่ `cto` | ใช้ `cto` (Owner เปิดเพิ่มทีหลังได้) |
| `missing_artifacts` | `artifact_ids` ว่าง | ส่งอย่างน้อย 1 id |
| `invalid_path` | path ออกนอก `central_bus/design/` (symlink) | ทำให้เป็นโฟลเดอร์จริง |
| `write_failed` | เขียนไฟล์ไม่ได้ | ตรวจสิทธิ์/ชนิดไฟล์ |

- `status:"ok"` = call ทำงานจบ — **ไม่ได้แปลว่างานถูกอนุมัติ** (ทุก output `review_required: true`, `approved: false`)
- `verdict: "no_findings_recorded"` = ยังไม่มีหลักฐาน finding — **ไม่ใช่ผ่าน**
- artifact ทุกไฟล์มีบรรทัด `**Artifact ID:** <id>` — ใช้ id นี้ใน `brief_id` / `system_id` / `artifact_ids`
- handoff manifest เก็บ `path` + `sha256` ของทุก artifact — ตรวจซ้ำได้ด้วย `sha256sum`

## 6. Troubleshooting (symptom → cause → action)

| อาการ | สาเหตุ | ทำอะไร |
|:--|:--|:--|
| `missing_artifact` ทั้งที่สร้างแล้ว | รันด้วย `SOLOCORP_DESIGN_DIR` คนละที่ | ตรวจ env / ใช้ default `central_bus/design/` |
| `invalid_reference` | ส่ง id ของ artifact ผิดชนิด | brief→`design_create_brief` · system→`design_design_system_spec` |
| brief ถูกปฏิเสธ `invalid_text` | มี `\n` / `\u2028` / tab ในฟิลด์ | ส่งหนึ่งบรรทัดต่อฟิลด์ |
| `invalid_path` | `briefs/` ฯลฯ เป็น symlink ออกนอก root | ทำให้เป็นโฟลเดอร์จริง |
| handoff ปฏิเสธ `missing_artifact` | id ตกหล่น/พิมพ์ผิด | ดู `missing` ในผลลัพธ์ |
| D3 artifact id เปลี่ยนทุกครั้ง | ปกติ — id มี random 8-hex suffix | `--verify-against` เทียบ verdict/expectation/hash ไม่เทียบ id |
| `No such file or directory` ตอน source | worktree ไม่มี `.venv` | ใช้ `.venv` ของ repo หลักตาม §2 |

**คืน worktree หลัง replay (ถ้าไฟล์ tracked):**

```bash
git status --short
git checkout -- bus/evidence/2026-12-28/design-mcp/D2-eval.json bus/evidence/2026-12-28/design-mcp/D2-eval.log bus/evidence/2026-12-28/design-mcp/D3-mutation.json
```

## 7. Adding data (ทำอย่างปลอดภัย)

1. **สร้าง artifact ผ่าน tool เท่านั้น** — ห้ามเขียน/แก้ไฟล์ใน `central_bus/design/` เอง
2. **อ้างอิงกันด้วย id + sha256** — ไม่ใช้ path; `brief_id`/`system_id` ต้องเป็น artifact ชนิดที่ถูกต้อง
3. **handoff** ส่งได้เฉพาะ `handoff_to: "cto"` — ห้ามเปลี่ยนเป็นแผนกอื่นโดยไม่มีการอนุมัติ scope
4. **ไม่มี auto-approve** — `approved: false` เสมอ; คนตรวจเป็นผู้ตัดสิน
5. หลังเพิ่ม/แก้โค้ด: รัน `pytest tests/test_design_mcp.py` + `scripts/verify-design.py` + `scripts/d3_design_eval.py`

## 8. Non-goals — สิ่งที่ runbook นี้ **ไม่** รับรอง

- **ไม่เขียนโค้ด/ไม่ deploy/ไม่ publish/ไม่อนุมัติ** — Design ส่ง spec ให้ CTO/Engineering ผ่าน handoff manifest เท่านั้น
- ไม่เรียก LLM/network/credentials/runtime — ไม่มี dependency ภายนอก
- ไม่มี automated accessibility check — `design_accessibility_review` เป็น advisory checklist + findings ที่ผู้เรียกให้มา
- `no_findings_recorded` ไม่ใช่ "ผ่าน"
- concurrency ไม่ได้ทดสอบ (cases รันตามลำดับ)
- **cosmetic (F6):** `|` หรือ backtick ใน `evidence`/`note` ของ findings หรือใน token values ไม่ถูก escape ใน markdown table ของ artifact
  (newline/control-char ถูกปฏิเสธด้วย `invalid_text` แล้ว) — เป็นการจัดรูปแบบเท่านั้น ไม่กระทบข้อมูล; ถ้าต้องการ table สมบูรณ์
  ให้หลีกเลี่ยง `|`/backtick ในค่า; การ escape ในโค้ดเลื่อนไปพร้อมรอบแก้โค้ดถัดไป (รักษา hash ที่ checker ตรวจไว้)
- **register แล้ว** (2026-12-28, ADR-049): `config/departments.json` (operational `design`, head_profile `08-design`, function_profiles `[09-ui-designer]`) · `config/module-registry.json` + `DEFAULT_MODULES` (module `design`, status `disabled` — เปิดจาก MCP hub) · `opencode.jsonc` (`design`, `disabled: false`) · CTO เหลือ 5 function profiles
- ไม่มี D2–D4 ของแผนกอื่นเกี่ยวข้อง

## 9. Replay evidence

| สิ่ง | ที่อยู่ |
|:--|:--|
| D1 | `bus/evidence/2026-12-20/design-mcp/D1-design-department.md` |
| D2 (19/19) | `scripts/verify-design.py` → `bus/evidence/<วัน>/design-mcp/D2-eval.{json,log}` · ล่าสุด `bus/evidence/2026-12-28/design-mcp/D2-eval.{json,log}` |
| D3 (29 cases) | `bus/evidence/2026-12-28/design-mcp/D3-design-mcp.md` · `D3-eval.json` · `D3-eval.log` · `D3-table.md` (ก่อน register: `bus/evidence/2026-12-20/design-mcp/`) |
| Mutation (7 defects) | `bus/evidence/2026-12-28/design-mcp/D3-mutation.json` (ก่อน register: `bus/evidence/2026-12-20/design-mcp/D3-mutation.json`) |
| Artifacts ที่ D3 อ้าง | `central_bus/design/{briefs,flows,system,screens,reviews,handoffs}/` (12 ไฟล์ต่อรอบ — id + sha256 อยู่ใน `D3-design-mcp.md`; รอบ 2026-12-20 และ 2026-12-28) |
| D4 ผลรันของผู้ตรวจ | `bus/evidence/2026-12-20/design-mcp/D4-verification.md` (Reality Checker) · `CHECKER-REPORT-design-mcp.md` |

## 10. Sign-off (ผู้ตรวจ ≠ ผู้ทำ)

| Field | Value |
|:--|:--|
| Verifier | Reality Checker — independent agent (≠ maker), 2026-12-20 (report timestamp 2026-12-20T15:31:29Z) |
| Commit ที่ตรวจ | `0e3104a` (branch `feat/design-mcp`, base `origin/main` `a1a9d19`) · checker report commit `d35bcae` |
| คำสั่งที่รัน + exit code | pytest 36 passed (0) · `verify-design.py` 19/19 (0) · `--verify-against` 29/29 (0) · fresh D3 29/29 (0) · `--mutate` refusal (1, by design) · `--mutate --force` 7/7 restored=True (0) · §4 literal (`.venv/bin/python3`) exit **127** (F2) → adapted per §2 `ok 6 True` (0) |
| §4 snippet | adapted per §2 → `ok 6 True`, exit 0 · **หลังแก้ F2 ใน commit ถัดจาก `d35bcae` แล้ว checker ควร re-verify §4 (literal snippet)** |
| Restore | checker รันใน clean clone (`/tmp/opencode/design-mcp-check-XWURp5`) — ไม่แตะ branch/worktree ของ maker |
| Findings | F1–F6 LOW (เอกสาร/cosmetic) — F1–F5 แก้แล้วใน commit ถัดจาก `d35bcae` · F6 บันทึกเป็น known limitation §8 |
| Verdict | **PASS (D1–D4, Phase 1 skeleton)** — หลักฐานเต็ม: `bus/evidence/2026-12-20/design-mcp/CHECKER-REPORT-design-mcp.md` · `D4-verification.md` |

### Maker note (ไม่ใช่การรับรอง)

- D2/D3/mutation รันโดย maker ที่ commit `feat/design-mcp` — checker (Reality Checker) ให้ PASS D1–D4 ที่ `d35bcae`; F1–F6 LOW ถูกปิดใน commit ถัดมา
- D3 รอบ 1 พบ bug จริง 1 ตัว: title ภาษาไทยถูกตัดสระ/วรรณยุกต์ (Mn/Mc marks ไม่ตรง `\w`) → slug เพี้ยน
  (`หน-าจอเข-าส-ระบบ`) — แก้ `_slug` + `_resolve_artifact` ให้รับ combining marks และเพิ่ม test
  `test_thai_title_keeps_its_vowels_and_marks_in_the_slug` (ดู `D3-design-mcp.md` §5)
