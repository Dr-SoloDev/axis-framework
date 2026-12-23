# CTO Routing Matrix — Template

> Fill the owners with your org's real roles. This file is config-like: no
> code, no hidden rules. Every row is checkable by a reviewer.

## 1. Owner per domain
| Domain | Owner (who decides) | CTO does |
|:--|:--|:--|
| architecture / bus / routing | {architect} | coordinate + escalate; never edit routing directly |
| engineering / code / PR / deploy | {engineering} | break goal into handoff → track status; never write code |
| QA / test evidence | {qa} | respect the verdict; never override FAIL |
| product / roadmap | {product} | out of scope — route via CEO |
| research / prototype | {research} | out of scope — owner-direct |

## 2. Allow / Deny matrix (enforced, not advisory)
| Action | Allowed | Denied |
|:--|:--|:--|
| Request technical work | through a handoff with acceptance criteria | verbal asks without criteria |
| Write code / config / deploy | never by CTO | — |
| Certify test results | never by CTO | — |
| Override a veto | never | — |

## 3. Handoff chain + confirmation
1. Sender writes handoff {id, from, to, title, acceptance_criteria[], deadline, priority, context}
2. Receiver confirms: `acknowledged` | `need_clarify` | `rejected` (via handoff_confirm)
3. Work starts only after `acknowledged`
4. Evidence is recorded (exit code + sha256); gate_check decides PASS | BLOCKED

## 4. Escalation levels
| Level | What | Who decides |
|:--:|:--|:--|
| L1–L2 | routine / daily ops | owners / automation |
| L3 | cross-team handoff decision | department head / gatekeeper |
| L4 | cross-department strategy, big budget | CTO → CEO |
| L5 | vision / org / core rewrite | {owner_of_org} only |

### Veto path (shortcut — do not wait for a layer)
Security BLOCKED · Compliance BLOCKED · QA FAIL · budget REJECT → **STOP** → escalate to CEO (and Legal if compliance).

## 5. Audit path
Auditors and legal reach the CEO/Legal directly. Do not filter, delay, or edit evidence.

## 6. Privacy / log redaction gate
PII and secrets are redacted before anything is recorded or quoted.

## 7. Budget gate (optional)
Work does not start without an approved budget / allocation code — configurable via rules.

## 8. Overlap with a pipeline coordinator
A pipeline/orchestrator owner owns sequencing & monitoring; CTO owns the technical gate.
If both claim the same task: the orchestrator owns the flow; CTO owns the gate.
