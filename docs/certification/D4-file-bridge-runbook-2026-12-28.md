# D4 Runbook — File Bridge Feature

> **วันที่:** 2026-12-28
> **Feature:** File Bridge (solocorp_app/files.py + files.html)
> **Branch:** main (commit 5885739b)
> **ผู้เขียน Runbook:** CEO (เทอโบ)
> **ผู้ตรวจ D4:** คนอื่น (agent ใหม่หรือมนุษย์) ≠ ผู้เขียน

## วัตถุประสงค์

Runbook นี้สำหรับให้คนอื่น (agent ใหม่หรือมนุษย์) รันตามขั้นตอนแล้วได้ผลเหมือนเดิม (30/30 pass) โดยไม่ต้องอ่านโค้ดหรือถามผู้เขียน

## ข้อกำหนด (Prerequisites)

- Python 3.12+ with .venv
- SoloCorp OS repo at `/data/projects/Lab-solocorp-os2.4`
- Branch: `main` (commit ≥ 5885739b)

## ขั้นตอน (Step-by-Step)

### Step 1: เตรียมสภาพแวดล้อม

```bash
cd /data/projects/Lab-solocorp-os2.4
source .venv/bin/activate
export PYTHONPATH=.
git checkout main
git pull  # ensure latest
git log --oneline -1  # should show 5885739b or later
```

**Expected:** Branch main, commit ≥ 5885739b

### Step 2: รัน тест File Bridge

```bash
python -m pytest tests/test_file_bridge.py -q --no-cov
```

**Expected:** `22 passed, 0 failed`

### Step 3: รัน тест File Transfer (existing)

```bash
python -m pytest tests/test_file_transfer.py -q --no-cov
```

**Expected:** `10 passed, 0 failed`

### Step 4: รัน тестทั้งสองรวมกัน

```bash
python -m pytest tests/test_file_bridge.py tests/test_file_transfer.py -q --no-cov
```

**Expected:** `32 passed, 0 failed`

### Step 5: ตรวจสอบ Import

```bash
python -c "from solocorp_app.files import FileStore, get_file_store, file_router; from solocorp_app.app import create_app; print('Import OK')"
```

**Expected:** `Import OK`

### Step 6: ตรวจสอบ App Creation

```bash
python -c "
from solocorp_app.app import create_app
from solocorp_app.runtime import AppRuntime
from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.provider import ProviderStore
from pathlib import Path
import tempfile
td = Path(tempfile.mkdtemp())
reg = ModuleRegistry(registry_path=td/'config'/'module-registry.json', state_path=td/'state'/'module-registry.state.json')
rt = AppRuntime(registry=reg, host=ModuleHost(reg), provider=ProviderStore(config_path=td/'provider'/'provider.json', credentials_path=td/'provider'/'provider.credentials.json', env={}), tracker=TaskTracker(td/'tasks'), health_interval=0)
app = create_app(rt)
print('App created OK, routes:', len(app.routes))
"
```

**Expected:** `App created OK, routes: 9` (or more)

### Step 7: ตรวจสอบ Route Ordering

```bash
python -c "
from solocorp_app.files import file_router
paths = [r.path for r in file_router.routes]
# agent-push and agent-artifacts must come before /api/files/{file_id}
agent_push_idx = paths.index('/api/files/agent-push/{task_id}')
agent_artifacts_idx = paths.index('/api/files/agent-artifacts')
file_id_idx = paths.index('/api/files/{file_id}')
assert agent_push_idx < file_id_idx, 'agent-push route must come before file_id'
assert agent_artifacts_idx < file_id_idx, 'agent-artifacts route must come before file_id'
print('Route ordering: OK')
"
```

**Expected:** `Route ordering: OK`

### Step 8: ตรวจสอบ DB Schema

```bash
python -c "
from solocorp_app.files import FileStore
from pathlib import Path
import tempfile
td = Path(tempfile.mkdtemp())
store = FileStore(db_path=td/'test.db', uploads_dir=td/'uploads')
import sqlite3
conn = sqlite3.connect(str(td/'test.db'))
tables = [r[0] for r in conn.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()]
print('Tables:', tables)
assert 'files' in tables
assert 'file_transfers' in tables
assert 'upload_chunks' in tables
print('DB schema: OK')
"
```

**Expected:** `Tables: ['files', 'file_transfers', 'upload_chunks']` and `DB schema: OK`

### Step 9: ตรวจสอบ Frontend Template

```bash
test -f solocorp_app/templates/files.html && echo "files.html exists" && grep -c "dropzone\|fileList\|pcFileList\|transferList" solocorp_app/templates/files.html
```

**Expected:** `files.html exists` and count ≥ 4

### Step 10: ตรวจสอบ Auth Tokens Page

```bash
python -c "
from fastapi.testclient import TestClient
from solocorp_app.app import create_app
from solocorp_app.runtime import AppRuntime
from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.provider import ProviderStore
from pathlib import Path
import tempfile
td = Path(tempfile.mkdtemp())
reg = ModuleRegistry(registry_path=td/'config'/'module-registry.json', state_path=td/'state'/'module-registry.state.json')
rt = AppRuntime(registry=reg, host=ModuleHost(reg), provider=ProviderStore(config_path=td/'provider'/'provider.json', credentials_path=td/'provider'/'provider.credentials.json', env={}), tracker=TaskTracker(td/'tasks'), health_interval=0)
app = create_app(rt)
tc = TestClient(app, base_url='http://127.0.0.1:8766')
r = tc.get('/auth-tokens')
print('Auth tokens page:', r.status_code, 'OK' if r.status_code == 200 else 'FAIL')
r = tc.get('/settings')
print('Settings page:', r.status_code, 'OK' if r.status_code == 200 and 'Security' in r.text else 'FAIL')
"
```

**Expected:** Both pages return 200

## Verification Checklist

- [ ] Step 1: Branch main, commit ≥ 5885739b
- [ ] Step 2: test_file_bridge.py → 22 passed
- [ ] Step 3: test_file_transfer.py → 10 passed
- [ ] Step 4: Combined → 32 passed
- [ ] Step 5: Import OK
- [ ] Step 6: App created OK
- [ ] Step 7: Route ordering OK
- [ ] Step 8: DB schema OK (3 tables)
- [ ] Step 9: files.html exists with features
- [ ] Step 10: Auth tokens + Settings pages OK

## D4 Verdict Criteria

**PASS** if all 10 steps produce expected output.
**FAIL** if any step produces unexpected output (document root cause).

## Evidence Location

- D3 Eval: `docs/certification/D3-file-bridge-2026-12-28.md`
- D4 Runbook: `docs/certification/D4-file-bridge-runbook-2026-12-28.md`
- Tests: `tests/test_file_bridge.py` (22), `tests/test_file_transfer.py` (10)
- Code: `solocorp_app/files.py`, `solocorp_app/templates/files.html`, `solocorp_app/templates/auth_tokens.html`

---
*Runbook by CEO (เทอโบ) on 2026-12-28*
*To be verified by: someone other than the author (agent or human)*
