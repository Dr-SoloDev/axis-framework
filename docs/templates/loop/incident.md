# Incident — INC-YYYYMMDD-NN

> **Template:** `docs/templates/loop/incident.md` · **Runbook:** `docs/runbooks/PRODUCTION-MONITORING.md` §Incident flow
> **Directory:** `bus/evidence/incidents/<INC-ID>/` — `incident.json` · `timeline.jsonl` · `postmortem.md`
> **Validator:** `python3 scripts/validate-incident-intent.py <INC-ID>` (exit 0 required before `status=closed`)

## 1. Identity / classification

| field | value |
|:------|:------|
| `id` | `INC-YYYYMMDD-NN` (UTC date of open; NN = max+1, never reused) |
| `severity` | `CRIT` / `HIGH` / `MED` / `LOW` (SOP-05) |
| `status` | `open` → `mitigated` → `closed` |
| `service` | `busd` / `app` / `mcp` / `loop_runner` / `repo` / `cost` / `security` |
| `opened_at` / `opened_by` | ISO-8601 UTC (Z) · `architect` / `cybersec` / `ceo` / `coo` |
| `owner_role` / `ic` | role allowlist · incident commander name/role |
| `detected_by` | `alert` / `watchdog` / `agent` / `user` / `rehearsal` / `manual` |
| `alert_ref` | `ALERT-YYYYMMDD-NN` (two-way with `bus/monitor/alerts.jsonl` `incident_ref`) or `null` |
| `previous_intent` / `previous_intent_note` | linked old intent (`INT-…`) or `null` + note (required when `detected_by=alert`) |
| `intent_ref` | new intent `INT-…` (route A) or `null` (route B) |

## 2. `incident.json` skeleton (schema v1)

```json
{
  "schema_version": 1,
  "id": "INC-YYYYMMDD-NN",
  "severity": "HIGH",
  "status": "open",
  "service": "busd",
  "opened_at": "2026-12-20T00:00:00Z",
  "opened_by": "architect",
  "closed_at": null,
  "detected_by": "alert",
  "alert_ref": null,
  "previous_intent": null,
  "previous_intent_note": "why there is no previous intent (required when detected_by=alert)",
  "intent_ref": null,
  "postmortem_ref": null,
  "close_reason": null,
  "decided_by": null,
  "owner_role": "architect",
  "ic": "architect on-call"
}
```

## 3. Lifecycle rules (M10 §8.2)

- **Open:** `architect` (primary on-call), `cybersec` (security), `ceo`, or `coo`. First `timeline.jsonl` entry.
  Allocate `INC-YYYYMMDD-NN` atomically (`os.makedirs(dir, exist_ok=False)` / retry NN on collision; never reuse).
- **Mitigated:** mitigation applied, still open — append timeline entry + evidence; closure path still required.
- **Close route (A) converted + resolved:**
  - `intent_ref` non-null; `bus/evidence/sdlc-loop/<INT>/intent.md` has exactly one line:
    `- **Incident ref:** INC-YYYYMMDD-NN`
  - linked intent **closed-loop**: `scripts/sdlc-transition.py validate --intent-dir ...` exit 0 · cursor `closed` · last gate `G8`
  - `postmortem.md` exists (all severities when converted) · `closed_at` set · validator exit-0 timeline record before close
- **Close route (B) not a problem:**
  - `intent_ref: null` · `close_reason` non-empty · `decided_by ∈ {ceo, coo, owner}` · `closed_at` set · timeline record + validator record
- **CRIT ⇒ `postmortem.md` required** (every closed CRIT).
- **Before `status=closed`:** run `python3 scripts/validate-incident-intent.py INC-…` exit 0 and append a timeline
  record (`action`: `validate-incident-intent`, `evidence_ref`: stdout sha256 / path).
- **`alert_ref` two-way:** incident `alert_ref` ↔ latest event of that alert in `bus/monitor/alerts.jsonl`
  carrying `incident_ref` = this incident; any alert event carrying `incident_ref` must match `alert_ref`.

## 4. `timeline.jsonl` (append-only; ts non-decreasing)

Each line: `{"ts":"YYYY-MM-DDTHH:MM:SSZ","actor_role":"architect","actor":"…","action":"…","evidence_ref":"…"}`

```jsonl
{"ts":"2026-12-20T00:01:00Z","actor_role":"architect","actor":"architect","action":"opened","evidence_ref":"bus/monitor/alerts.jsonl"}
```

## 5. `postmortem.md` (required: CRIT or converted closure)

- Detection (which metric/alert caught it — or missed it)
- Impact (service, duration, users/evidence)
- Timeline (from `timeline.jsonl`)
- Root cause (why, contributing factors)
- Fix / rollback (what was done, by whose authority — Q2 rules)
- Lesson learned / follow-up actions
- Response time vs SOP-05 SLA
- Follow-up metric/threshold proposal (change control §10.9)
