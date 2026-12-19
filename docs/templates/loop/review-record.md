# review-record v1 — structured verifier verdict (template)

> **Intent:** INT-YYYYMMDD-NN · **Spec version ที่อ้าง:** vX.Y
> **Gate:** G4 / G5 / G6 (ใช้ร่วมทุกประตู) · **Validator:** `python3 scripts/sdlc-transition.py validate-record --file <record.json>`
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

**G4 QA acceptance record — `self_test` / `scope` / `secret_scan` (optional in v1; required + enforced by `scripts/sdlc-gate.py g4` — INT-20261219-01):**

```json
{
  "scope": {
    "plan_match": false,
    "deviations": [
      {
        "id": "D1",
        "summary": "<non-empty string>",
        "recorded_in": {"path": "plan.md", "sha256": "<64-hex>"},
        "approved_by": {"id": "architect-songsak", "role": "cto"}
      }
    ]
  },
  "self_test": {
    "command": "<command that passed>",
    "commit": "<40-hex lowercase>",
    "exit_code": 0,
    "log": {"path": "logs/g4-self-test.log", "sha256": "<64-hex>"}
  },
  "secret_scan": {
    "command": "<masked secret-scan command + version + scope>",
    "commit": "<40-hex lowercase>",
    "exit_code": 0,
    "log": {"path": "logs/g4-secret-scan.log", "sha256": "<64-hex>"}
  }
}
```

- `self_test` / `secret_scan`: exact keys `{command, commit, exit_code, log}` · `command` non-empty · `commit` 40-hex lowercase · `exit_code` integer `0` (bool / float / non-zero rejected) · `log {path, sha256}` pointer inside the intent dir, file exists + sha matches.
- `scope`: exact keys `{plan_match, deviations}` · `plan_match` boolean · each deviation exact keys `{id, summary, recorded_in, approved_by}` · unique non-empty `id` + non-empty `summary` · `recorded_in {path, sha256}` pointer inside the intent dir · `approved_by {id, role}` canonical identity whose registry role is `cto`.
- Optional in review-record v1 (G5/G6 records without these fields stay valid) — the **G4 gate** requires presence and enforces semantics (`plan_match=true` → no deviations; `plan_match=false` → ≥1 deviation; commit ancestry; exit codes; log/token bundle).

## 3. กฎที่ validator ตรวจ

- `schema_version` = 1 · `intent` = `INT-\d{8}-\d{2}` · `gate` ∈ G0–G8 · `verdict` ∈ `{pass, pass-with-notes, needs-fix, veto}`
- `verifier {id, role}` / `maker {id, role}` — `id` canonical ใน `config/sdlc-identities.json`, `role` ตรง registry · **`verifier.id != maker.id`** (maker ≠ checker)
- `head_sha` = 40-hex lowercase · `spec_version` = `vX.Y` · `checked_at` = ISO-8601 UTC (`Z`)
- `findings.blocking` / `findings.non_blocking` = integer · `findings.items` = array
- `artifacts[] {path, sha256}` — path relative (ห้าม `..`/absolute/symlink ออกนอก) · sha ตรงไฟล์จริง
- Automation backing pass (G4/G5/G6, `automation != null`): `verifier.role ∈ checker_roles[gate]` · `verdict == "pass"` · freshness binding: `record.intent == entry.intent` · `record.gate == entry.gate` · `record.head_sha == entry.refs.head` · `record.spec_version ==` approved spec version (`**Spec version:**` ใน `<intent-dir>/spec.md`) · G4 pass additionally requires `refs.head` (40-hex)
- Manual-bootstrap (`automation == null`): record เป็น md path+sha หรือ `null` ได้
- Security record (`verifier.role == "cybersec"`): ต้องมี `severity_max` + `unresolved_high_critical` (int ≥ 0) · `verdict: veto` หรือ `unresolved_high_critical > 0` → gate G5/G6 pass ต้องมี waiver ของ Owner (`approval` object) ที่ยังไม่หมดอายุ

## 4. ตัวอย่างการเรียก

```bash
python3 scripts/sdlc-transition.py validate-record --file \
  bus/evidence/sdlc-loop/INT-YYYYMMDD-NN/records/g5-qa-YYYY-MM-DD.json
# exit 0 = valid · 1 = findings · 2 = usage/unreadable/JSON เสีย (fail-closed)
```
