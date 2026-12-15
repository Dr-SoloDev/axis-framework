# review-record v1 — structured verifier verdict (template)

> **Intent:** INT-YYYYMMDD-NN · **Spec version ที่อ้าง:** vX.Y
> **Gate:** G5 / G6 (ใช้ร่วมทุกประตู) · **Validator:** `python3 scripts/sdlc-transition.py validate-record --file <record.json>`
> **Schema:** [`review-record.schema.json`](review-record.schema.json) · **Plan ref:** `PHASE4-PLAN-v0.2` §1.1 · **Spec:** `INT-20261215-02` AC-8..AC-11

## 1. เก็บที่ไหน

- `bus/evidence/sdlc-loop/<intent>/records/<gate>-<verifier_role>-YYYY-MM-DD.json` (Central Bus, gitignored — Q4)
- transition entry อ้าง record ด้วย `{path, sha256}` ใน `actor.record` / `checker[].record` / `security_record`
- **Legal entity:** `engineering_code_review` (CTO MCP) is declared **not used** (OQ-P4-4 B, 2026-12-15) — `review-record` v1 is the main path for verifier verdicts. The MCP tool stays `not_implemented` on purpose.

## 2. รูปแบบ (object form — canonical)

```json
{
  "schema_version": 1,
  "intent": "INT-YYYYMMDD-NN",
  "gate": "G5",
  "verifier": {"id": "<canonical id from config/sdlc-identities.json>", "role": "<role>"},
  "maker": {"id": "<canonical id>", "role": "<role>"},
  "verdict": "pass",
  "head_sha": "<40-hex lowercase>",
  "spec_version": "vX.Y",
  "checked_at": "YYYY-MM-DDTHH:MM:SSZ",
  "findings": {"blocking": 0, "non_blocking": 0, "items": []},
  "artifacts": [{"path": "logs/green.log", "sha256": "<64-hex>"}]
}
```

**Security record** (CyberSec — `verifier.role == "cybersec"`) เพิ่ม:

```json
{
  "severity_max": "none|low|medium|high|critical",
  "unresolved_high_critical": 0
}
```

**G5 QA record — red→green (optional; required by `scripts/sdlc-gate.py g5` — INT-20261215-03):**

```json
{
  "red": {
    "commit": "<40-hex lowercase>",
    "command": "<command that failed>",
    "log": {"path": "logs/g5-red.log", "sha256": "<64-hex>"},
    "exit_code": 1
  },
  "green": {
    "commit": "<40-hex lowercase>",
    "log": {"path": "logs/g5-green.log", "sha256": "<64-hex>"},
    "exit_code": 0
  }
}
```

- `red.exit_code` must be non-zero · `green.exit_code` must be 0 · `red.commit` must be an ancestor of `green.commit` and `head_sha` (checked by the gate against git).
- Writer validates shape + log pointer integrity; the G5 gate enforces the red/green semantics + git ancestry.

## 3. กฎที่ validator ตรวจ

- `schema_version` = 1 · `intent` = `INT-\d{8}-\d{2}` · `gate` ∈ G0–G8 · `verdict` ∈ `{pass, pass-with-notes, needs-fix, veto}`
- `verifier {id, role}` / `maker {id, role}` — `id` canonical ใน `config/sdlc-identities.json`, `role` ตรง registry · **`verifier.id != maker.id`** (maker ≠ checker)
- `head_sha` = 40-hex lowercase · `spec_version` = `vX.Y` · `checked_at` = ISO-8601 UTC (`Z`)
- `findings.blocking` / `findings.non_blocking` = integer · `findings.items` = array
- `artifacts[] {path, sha256}` — path relative (ห้าม `..`/absolute/symlink ออกนอก) · sha ตรงไฟล์จริง
- Automation backing pass (G5/G6, `automation != null`): `verifier.role ∈ checker_roles[gate]` · `verdict == "pass"` · freshness binding: `record.intent == entry.intent` · `record.gate == entry.gate` · `record.head_sha == entry.refs.head` · `record.spec_version ==` approved spec version (`**Spec version:**` ใน `<intent-dir>/spec.md`)
- Manual-bootstrap (`automation == null`): record เป็น md path+sha หรือ `null` ได้
- Security record (`verifier.role == "cybersec"`): ต้องมี `severity_max` + `unresolved_high_critical` (int ≥ 0) · `verdict: veto` หรือ `unresolved_high_critical > 0` → gate G5/G6 pass ต้องมี waiver ของ Owner (`approval` object) ที่ยังไม่หมดอายุ

## 4. ตัวอย่างการเรียก

```bash
python3 scripts/sdlc-transition.py validate-record --file \
  bus/evidence/sdlc-loop/INT-YYYYMMDD-NN/records/g5-qa-YYYY-MM-DD.json
# exit 0 = valid · 1 = findings · 2 = usage/unreadable/JSON เสีย (fail-closed)
```
