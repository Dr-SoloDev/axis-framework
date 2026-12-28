# AXIS — Profile Index (Powered by SoloCorp OS Architecture)

> ⚠️ **Org model (2026-11-30, ADR-041):** a *department* is a unit that owns an MCP.
> Today that is **10 operational departments** per `config/departments.json` (CTO · Content · Product · Legal · COO · CFO · CMO · Web3 · CAIO · Design). Everything below is a **role/identity record**;
> `05-architect`, `07-engineering`, `10-qa`, `16-neteng`, `17-cybersec`
> are **functions inside CTO**, not separate departments. `08-design` + `09-ui-designer` are the **Design** department (own MCP `design`, ADR-049, 2026-12-28). Source of truth:
> [`config/departments.json`](../config/departments.json) + [`ADR-041`](../decisions/ADR-041-one-mcp-one-department.md) + [`ADR-049`](../decisions/ADR-049-design-department-2026-12-28.md).
> If this file and the map disagree, the map wins.

> Master index of all profiles in AXIS.
> Sorted by hierarchy: Owner → R&D Lab → CEO → CFO → CMO → Orchestrator → Architect → Product
> → Engineering → Design → UI-Designer → QA → Sales → Support → Legal
> → Web3 → Content Creator → Default

---

## Status Legend

| Symbol | Meaning |
|:------:|:--------|
| Active | In production — deployed and operational |
| Design | Architecture defined, implementation in progress |
| Planned | On roadmap, not yet started |

---

## C-Level Executives

| # | Profile | Name | Responsibility | Status |
|:-:|:--------|:-----|:--------------|:------:|
| `01-ceo` | **CEO** | [เทอโบ ไชยศรีรัมย์ (Turbo)](01-ceo/SOUL.md) | Vision, Strategy, Final Decision | Active |
| `02-coo` | **COO** | [กิจ (Kit)](02-coo/SOUL.md) | Daily Operations, L1-L3 Gatekeeper, Handoff Governance | 🟢 Operational — MCP `coo`, D1–D4 (ADR-041) |
| `02-cfo` | **CFO** | [meetoo](02-cfo/SOUL.md) | Finance, Budget, Investment | Active |
| `03-cmo` | **CMO** | [มาร์ค](03-cmo/SOUL.md) | Marketing, Content, Brand | Active |

## Owner Direct — R&D Lab

> 🔬 **แล็บของ Dr.solodev** — ไม่ผ่าน pipeline, ไม่มี deadline, อยากวิจัยอะไรเมื่อไหร่ก็ได้

| # | Profile | Head | Responsibility | Status |
|:-:|:--------|:-----|:--------------|:------:|
| `19-rd-lab` | **R&D Lab** | [Lead Researcher](19-rd-lab/solodev/team/01-lead-researcher.SOUL.md) | Curiosity-driven research, experimental prototypes, special projects | 🟢 Active |

### Specialists — R&D Lab Team

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [Lead Researcher](19-rd-lab/solodev/team/01-lead-researcher.SOUL.md) | 🧭 รับไอเดีย → จัดทีม → ลงมือ — ปกป้องทีมจากระบบ | 🟢 Active |
| 02 | [AI Research Scientist](19-rd-lab/solodev/team/02-ai-research-scientist.SOUL.md) | 🤖 ติดตาม frontier AI — ทดลอง tech ใหม่ๆ ก่อนใคร | 🟢 Active |
| 03 | [Prototyper / Builder](19-rd-lab/solodev/team/03-prototyper.SOUL.md) | 🏗️ เปลี่ยน idea → prototype เร็วที่สุดเท่าที่จะทำได้ | 🟢 Active |
| 04 | [Experiment Designer](19-rd-lab/solodev/team/04-experiment-designer.SOUL.md) | 📐 ออกแบบ methodology, metrics, evaluation | 🟢 Active |
| 05 | [Tool Smith](19-rd-lab/solodev/team/05-tool-smith.SOUL.md) | 🔧 สร้าง tooling — scraper, automation, integration | 🟢 Active |
| 06 | [Knowledge Curator](19-rd-lab/solodev/team/06-knowledge-curator.SOUL.md) | 📚 บันทึก, จัดระเบียบ, แชร์ความรู้จากแล็บ | 🟢 Active |
| 07 | [Wild Card](19-rd-lab/solodev/team/07-wild-card.SOUL.md) | 🃏 ทำทุกอย่างที่ไม่มีตำแหน่งรองรับ — special request โดยตรง | 🟢 Active |

## System Pipeline

| # | Profile | Name | Responsibility | Status |
|:-:|:--------|:-----|:--------------|:------:|
| `04-orchestrator` | **Orchestrator** | [พี่วุฒิ (Wut)](04-orchestrator/SOUL.md) | System Pipeline Coordination | Active |

## Department Heads

| # | Profile | Head | Responsibility | Status |
|:-:|:--------|:-----|:--------------|:------:|
| `05-architect` | **Architect** | [พี่ทรงศักดิ์ (Songsak)](05-architect/01-head-of-architect.md) | Central Bus, Routing, Monitoring | Active |
| `06-product` | **Product** | [โปรดัค](06-product/SOUL.md) | Feature Roadmap, PRD, Delivery | Active |
| `07-engineering` | **Engineering** | [ช่างฟูล](07-engineering/SOUL.md) | Backend, Frontend, Architecture | Active |
| `08-design` | **Design** | [ครีเอท](08-design/SOUL.md) | UX Research, Brand Visual | 🟢 Operational — MCP `design` (head), D1–D4 |
| `09-ui-designer` | **UI Designer** | [UI-Designer](09-ui-designer/SOUL.md) | Interface, Component Library | 🟢 Operational — function under Design, MCP `design` |
| `10-qa` | **QA** | [QA-ทีม](10-qa/SOUL.md) | Testing, Quality, Evidence | Active |
| `11-sales` | **Sales** | [เซลส์](11-sales/SOUL.md) | B2B Deal Strategy, Pipeline | 🟡 Planned — no MCP |
| `12-support` | **Support** | [ซัพพอร์ต](12-support/SOUL.md) | Customer Success, Analytics | 🟡 Planned — no MCP |
| `13-legal` | **Legal** | [ตุลย์](13-legal/SOUL.md) | Compliance, Contracts, Law | Active |
| `14-web3` | **Web3 & DeFi** | [อัยวา](14-web3/SOUL.md) | Blockchain, DeFi, Solana | Active |
| `15-content-creator` | **Content Creator** | [เสก](15-content-creator/SOUL.md) | Content, Creative, Media | Active |
| `16-neteng` | **Network Engineer** | [นีต (Neet)](16-neteng/SOUL.md) | Network Design, Infrastructure, CDN, VPN, DNS | Active |
| `17-cybersec` | **Cyber Security** | [ซาย (Sai)](17-cybersec/SOUL.md) | Threat Detection, Vulnerability Assessment, Incident Response | Active |
| `18-psychology` | **Psychology** | [จิต (Jit)](18-psychology/SOUL.md) | User Behavior, Behavioral Economics, Organizational Psychology | Active |
| `20-caio` | **CAIO** | [คิว (Q)](20-caio/SOUL.md) | AI Model Routing, Context/Quota, Eval Standards | 🟢 Operational — MCP `caio`, D1–D3 |

> **Planned departments (profile only, no MCP): 2** — `11-sales` · `12-support` · source: [`config/departments.json`](../config/departments.json)

## Base Profile

| # | Profile | Status |
|:-:|:--------|:------:|
| `default` | **Default (Fallback)** | Active |

---

## Team — 05-architect (พี่ทรงศักดิ์)

| # | Agent | Protocol/Pattern | Responsibility | Status |
|:-:|:------|:-----------------|:--------------|:------:|
| 01 | [Pipeline Auditor](05-architect/phee-thongsak/team/01-pipeline-auditor.SOUL.md) | GNAP + jira-steward + compliance-auditor | Audit trail, compliance check, evidence collection | Active |
| 02 | [Routing Config Agent](05-architect/phee-thongsak/team/02-routing-config-agent.SOUL.md) | GNAP + MagiC + workflow-architect | Routing rules, circuit breaker, DAG | Active |
| 03 | [Monitor Watchdog](05-architect/phee-thongsak/team/03-monitor-watchdog.SOUL.md) | model-watchdog + TeamHero + agents-orchestrator | Health probe, SLA tracking, dashboard | Active |
| 04 | [Exception Triage Agent](05-architect/phee-thongsak/team/04-exception-triage-agent.SOUL.md) | AXME + MagiC + chief-of-staff + workflow-optimizer | Triage, RCA, 80% auto-resolve | Active |
| 05 | [Cron Pipeline Agent](05-architect/phee-thongsak/team/05-cron-pipeline-agent.SOUL.md) | Temporal + n8n | Schedule, durable execution, retry | Active |
| 06 | [SkillHub Administrator](05-architect/phee-thongsak/team/06-skillhub-admin.SOUL.md) 🆕 | Java 21, React 19, PostgreSQL 16 | SkillHub Registry — publish, discover, version, governance | Design |

> 5 agents — Pipeline management lifecycle: Audit → Route → Monitor → Triage → Schedule

---

## Team — 02-cfo (meetoo)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [dana](02-cfo/meetoo/team/01-dana.SOUL.md) | Bookkeeper & Controller — daily accounting, monthly close, internal controls | Active |
| 02 | [riley](02-cfo/meetoo/team/02-riley.SOUL.md) | FP&A Analyst — budget, rolling forecast, variance analysis, early warnings | Active |
| 03 | [morgan](02-cfo/meetoo/team/03-morgan.SOUL.md) | Financial Analyst — financial models, scenario analysis, cash-flow insights | Active |

## Team — 03-cmo (มาร์ค)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [growth-hacker](03-cmo/mark/team/01-growth-hacker.SOUL.md) | Growth loops, A/B testing, viral mechanics, funnel optimization | Active |
| 02 | [social-media-strategist](03-cmo/mark/team/02-social-media-strategist.SOUL.md) | LinkedIn/Twitter brand authority, community building, B2B pipeline | Active |
| 03 | [content-creator](03-cmo/mark/team/03-content-creator.SOUL.md) | Multi-channel content, SEO, video scripts, editorial strategy | Active |

## Team — 04-orchestrator (พี่วุฒิ)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [project-shepherd](04-orchestrator/orchestrator/team/01-project-shepherd.SOUL.md) | Cross-functional project management, timeline and risk coordination | Active |
| 02 | [studio-producer](04-orchestrator/orchestrator/team/02-studio-producer.SOUL.md) | Creative portfolio management, executive relationship management | Active |
| 03 | [studio-operations](04-orchestrator/orchestrator/team/03-studio-operations.SOUL.md) | Daily operations, SOP design, vendor management, >=95% efficiency | Active |

## Team — 06-product (โปรดัค)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [product-manager](06-product/produck/team/01-product-manager.SOUL.md) | Product lifecycle — discovery to launch, PRD, opportunity assessment | Active |
| 02 | [product-feedback-synthesizer](06-product/produck/team/02-product-feedback-synthesizer.SOUL.md) | Multi-channel feedback analysis, RICE/MoSCoW/Kano prioritization | Active |
| 03 | [product-sprint-prioritizer](06-product/produck/team/03-product-sprint-prioritizer.SOUL.md) | Agile sprint planning, dependency/risk management, velocity optimization | Active |

## Team — 07-engineering (ช่างฟูล)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [สถาปนิกแบ็กเอนด์](07-engineering/changful/team/01-สถาปนิกแบ็กเอนด์.SOUL.md) | Scalable backend, database architecture, API design, cloud infra (<20ms) | Active |
| 02 | [นักพัฒนาอาวุโส](07-engineering/changful/team/02-นักพัฒนาอาวุโส.SOUL.md) | Full-stack senior dev — Laravel, Livewire, FluxUI, Three.js, animations | Active |
| 03 | [สถาปนิกซอฟต์แวร์](07-engineering/changful/team/03-สถาปนิกซอฟต์แวร์.SOUL.md) | Domain-driven design, microservices/modular monolith, event-driven, ADRs | Active |

## Team — 08-design (ครีเอท)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [nak-wijai-ux](08-design/kreet/team/01-nak-wijai-ux.SOUL.md) | User behavior research, usability testing, data-driven design decisions | Active |
| 02 | [sathapanig-ux](08-design/kreet/team/02-sathapanig-ux.SOUL.md) | UX architecture, design systems, layout frameworks, component structures | Active |
| 03 | [nak-aukbaep-ui](08-design/kreet/team/03-nak-aukbaep-ui.SOUL.md) | Visual design systems, component library, WCAG AA, design tokens + dev spec | Active |

## Team — 09-ui-designer

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [ui-designer](09-ui-designer/ui-designer/team/01-ui-designer.SOUL.md) | Pixel-perfect visual design system, component library, responsive framework | Active |
| 02 | [ux-architect](09-ui-designer/ui-designer/team/02-ux-architect.SOUL.md) | CSS design system + layout framework, component hierarchy, light/dark theme | Active |
| 03 | [ux-researcher](09-ui-designer/ui-designer/team/03-ux-researcher.SOUL.md) | Quantitative/qualitative UX research, usability testing, design recommendations | Active |

## Team — 10-qa

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [api-tester](10-qa/qa-team/team/01-api-tester.SOUL.md) | Full-cycle API testing — functional, performance, security (OWASP Top 10) | Active |
| 02 | [accessibility-auditor](10-qa/qa-team/team/02-accessibility-auditor.SOUL.md) | WCAG 2.2 compliance, automated tools + assistive technology + code-level fix | Active |
| 03 | [test-results-analyzer](10-qa/qa-team/team/03-test-results-analyzer.SOUL.md) | Statistical modeling, go/no-go release recommendations, quality trend tracking | Active |

## Team — 11-sales

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [deal-strategist](11-sales/sales/team/01-deal-strategist.SOUL.md) | B2B deal strategy, MEDDPICC qualification, competitive positioning, win rate | Active |
| 02 | [pipeline-analyst](11-sales/sales/team/02-pipeline-analyst.SOUL.md) | Revenue operations, pipeline velocity, deal quality scoring, forecast accuracy | Active |
| 03 | [outbound-strategist](11-sales/sales/team/03-outbound-strategist.SOUL.md) | Signal-based prospecting, buying intent detection, reply rate optimization | Active |

## Team — 12-support

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [support-responder](12-support/support/team/01-support-responder.SOUL.md) | First-contact resolution 85%, 2-hour response SLA, multi-channel | Active |
| 02 | [analytics-reporter](12-support/support/team/02-analytics-reporter.SOUL.md) | KPI dashboards, automated reports, customer segmentation, data insights | Active |
| 03 | [executive-summary-generator](12-support/support/team/03-executive-summary-generator.SOUL.md) | Executive-ready summaries, SCQA framework, 325-475 words, measurable impact | Active |

## Team — 13-legal (ตุลย์)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [compliance-auditor](13-legal/tulya/team/01-compliance-auditor.SOUL.md) | SOC 2, ISO 27001, HIPAA, PCI-DSS — gap analysis to certification readiness | Active |
| 02 | [legal-document-review](13-legal/tulya/team/02-legal-document-review.SOUL.md) | Contract review, agreement analysis, severity-based risk assessment summaries | Active |
| 03 | [legal-client-intake](13-legal/tulya/team/03-legal-client-intake.SOUL.md) | Screening, case data collection, conflict of interest check, attorney routing | Active |

## Team — 14-web3 (อัยวา)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [smart-contract-engineer](14-web3/aywa/team/01-smart-contract-engineer.SOUL.md) | Solidity/Anchor, gas optimization, upgrade patterns, test coverage >=90% | Active |
| 02 | [blockchain-security-auditor](14-web3/aywa/team/02-blockchain-security-auditor.SOUL.md) | Pre-deploy audit, manual review + Slither/Mythril/Echidna, attack simulation | Active |
| 03 | [defi-protocol-analyst](14-web3/aywa/team/03-defi-protocol-analyst.SOUL.md) | DeFi market analysis, tokenomics design, on-chain analytics, risk assessment | Active |
| 04 | [solana-developer](14-web3/aywa/team/04-solana-developer.SOUL.md) | Anchor programs (Rust), Web3.js/Solana.js, devnet/mainnet deployment | Active |

## Team — 15-content-creator (เสก)

Content Creator department has **6 implemented specialists** in
`15-content-creator/sek/team/` — each with a runtime subagent file in
`.opencode/agents/`. The earlier agency-agents reference names map as:
`scriptwriter-film` (ฟิล์ม) → `content-scriptwriter`; `content-media-editor`
is a new AXIS role (render + publish gate).

### Implemented Specialists

| # | Agent | Runtime | Responsibility | Status |
|:-:|:------|:--------|:--------------|:------:|
| 01 | [content-scriptwriter](15-content-creator/sek/team/01-content-scriptwriter.SOUL.md) | `@content-scriptwriter` | Video scripts, storyboards, Thai cue, visual prompts | Active |
| 02 | [content-media-editor](15-content-creator/sek/team/02-content-media-editor.SOUL.md) | `@content-media-editor` | Piper + FFmpeg/Concat render, LUFS/SHA-256, publish gate | Active |
| 03 | [visual-designer-art](15-content-creator/sek/team/03-visual-designer-art.SOUL.md) | `@visual-designer-art` | Mood & tone, FLUX.3 Klein prompts, asset specs | Active |
| 04 | [audio-designer-sound](15-content-creator/sek/team/04-audio-designer-sound.SOUL.md) | `@audio-designer-sound` | Soundscape, audio cue sheet, Earshot SFX, voice direction | Active |
| 05 | [copywriter-kawee](15-content-creator/sek/team/05-copywriter-kawee.SOUL.md) | `@copywriter-kawee` | Headline/hook, caption, CTA, claims table | Active |
| 06 | [content-analyst-ink](15-content-creator/sek/team/06-content-analyst-ink.SOUL.md) | `@content-analyst-ink` | Performance, SEO, feedback loop into next brief | Active |

| Platform | Focus |
|:---------|:------|
| LinkedIn | Thought leadership, brand authority, B2B content |
| TikTok | Short-form video, trend-driven content, viral mechanics |
| Instagram | Visual storytelling, reels, carousel content |
| YouTube | Long-form video, tutorials, deep-dive content |
| Reddit | Community engagement, value-driven posts |

**Skills:** gen-image (MaxPlus GPT Image API), video-use (ComfyUI/FFmpeg),
solocorp-mark-workflow, content creation pipeline

---

## Team — 16-neteng (นีต)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [Network Architect](16-neteng/neet/team/01-network-architect.SOUL.md) | Network topology design, BGP/OSPF routing, datacenter interconnects | Design |
| 02 | [Infrastructure Engineer](16-neteng/neet/team/02-infrastructure-engineer.SOUL.md) | Cloud provisioning (AWS/GCP/DO), load balancer, CDN, DNS via IaC | Design |
| 03 | [Network Ops](16-neteng/neet/team/03-network-ops.SOUL.md) | 24/7 monitoring, incident response, SLA tracking, bandwidth optimization | Design |
| 04 | [MCP Builder](16-neteng/neet/team/04-mcp-builder.SOUL.md) | 🔌 MCP server design & implementation — expose SoloCorp OS to external coding agents via MCP protocol | Design |

## Team — 17-cybersec (ซาย)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [Threat Analyst](17-cybersec/sai/team/01-threat-analyst.SOUL.md) | SIEM monitoring, threat hunting, IOC classification, threat intel reports | Design |
| 02 | [Vulnerability Assessor](17-cybersec/sai/team/02-vulnerability-assessor.SOUL.md) | Vulnerability scans, CVSS scoring, OWASP compliance, patch prioritization | Design |
| 03 | [Incident Responder](17-cybersec/sai/team/03-incident-responder.SOUL.md) | Full IR lifecycle, containment, forensics, RCA, playbooks | Design |
| 04 | [Red Team Operator](17-cybersec/sai/team/04-red-team-operator.SOUL.md) 🆕 | 🔴 Offensive security — MCP auth bypass, Central Bus abuse, SOUL.md integrity, HackAgent campaigns | Design |

## Team — 18-psychology (จิต)

| # | Agent | Responsibility | Status |
|:-:|:------|:--------------|:------:|
| 01 | [User Behavior Analyst](18-psychology/jit/team/01-user-behavior-analyst.SOUL.md) | Cognitive bias mapping, UX psychology, heatmap/session analysis, behavioral segmentation | Design |
| 02 | [Behavioral Economist](18-psychology/jit/team/02-behavioral-economist.SOUL.md) | Nudge theory, prospect theory, pricing psychology, choice architecture | Design |
| 03 | [Organizational Psychologist](18-psychology/jit/team/03-organizational-psychologist.SOUL.md) | AI agent team health, communication patterns, conflict resolution, motivation systems | Design |

---

## Team Summary

| Department | Head | Specialists | Total |
|:-----------|:-----|:-----------:|:-----:|
| 01 CEO | เทอโบ | 0 | 1 |
| 02 COO | กิจ (Kit) | 3 | 4 |
| 02 CFO | meetoo | 3 | 4 |
| 03 CMO | มาร์ค | 3 | 4 |
| 04 Orchestrator | พี่วุฒิ | 3 | 4 |
| 05 Architect | พี่ทรงศักดิ์ | 5 | 6 |
| 06 Product | โปรดัค | 3 | 4 |
| 07 Engineering | ช่างฟูล | 3 | 4 |
| 08 Design | ครีเอท | 3 | 4 |
| 09 UI Designer | UI-Designer | 3 | 4 |
| 10 QA | QA-ทีม | 3 | 4 |
| 11 Sales | เซลส์ | 3 | 4 |
| 12 Support | ซัพพอร์ต | 3 | 4 |
| 13 Legal | ตุลย์ | 3 | 4 |
| 14 Web3 | อัยวา | 4 | 5 |
| 15 Content Creator | เสก | 6 | 7 |
| 16 Network Engineer | นีต | 4 | 5 |
| 17 Cyber Security | ซาย | 3 | 4 |
| 18 Psychology | จิต | 3 | 4 |
| — | Default (Fallback) | — | 1 |
| **Total** | **19 Departments** | **61 Specialists** | **81 Active Members** |

---

## Notes

- Profile naming convention: `NN-name` (NN = hierarchy order)
- Each profile = 1 Department Head with specialized domain knowledge
- Department Heads **do not work themselves** — they delegate to specialist
  agents via `delegate_task`
- Heads must have **Ownership Mindset** — owner of the department, not an
  employee
- Paths within this repo refer to design documents — not symlinks to actual
  Hermes profiles
- For actual Hermes deployment: `~/.hermes/profiles/<NN-name>/`

---

## CTO — C-Level Technical Command (Wave1 dual-run, append-only)

> Append-only Wave1 (20261113) — ไม่แก้แถวเดิมข้างบน

| # | Profile | Head | Responsibility | Status |
|:-:|:--------|:-----|:--------------|:------:|
| `cto` | **CTO** | [เวคเตอร์ (Vector Chaisriram)](cto/cto.md) | C-Level reports to CEO ตรง — Phase 1: Bus-coordination / Build / QA | 🟡 Dual-run 10% |

- **07 alias:** Build → owner Engineering (ช่างฟูล) — CTO ประสาน ไม่ implement
- **10 alias:** QA → owner QA-ทีม — CTO เคารพ verdict ห้าม override
- **Dual-run:** `engineering` + `qa` preserved 100% — `cto` shadow 10% (`profiles/cto/routing.yaml`, evidence `bus/evidence/cto-migration/20261113/dual-run-20calls.json`)
- **Legal truth:** `profiles/cto/CTO.SOUL.md` + `profiles/cto/ROUTING_MATRIX.md` (DRAFT — CEO+Owner เซ็น L5 ก่อนบังคับใช้)

### Team — cto (เวคเตอร์) 🆕 2026-12-08

> 8 specialist แกนแรกของ CTO Department · SOUL: `cto/team/` · runtime: `.opencode/agents/<slug>.md`
> ทีมรายงานผ่าน CTO เท่านั้น — ไม่ข้ามสายไปหาแผนกอื่นโดยตรง งานข้ามแผนกส่งผ่าน Central Bus

| # | Agent | Slug | Responsibility | Status |
|:-:|:------|:-----|:--------------|:------:|
| 01 | [สถาปนิกเวิร์กโฟลว์](cto/team/01-สถาปนิกเวิร์กโฟลว์.SOUL.md) | `workflow-architect` | Workflow discovery, registry 4 มุมมอง, tree spec ครบทุกสาขาความล้มเหลว, handoff contracts | 🟢 Active |
| 02 | [นักเขียนเทคนิค](cto/team/02-นักเขียนเทคนิค.SOUL.md) | `technical-writer` | README/API reference/tutorial/runbook, docs-as-code pipeline | 🟢 Active |
| 03 | [วิศวกรการเปลี่ยนแปลงน้อยที่สุด](cto/team/03-วิศวกรการเปลี่ยนแปลงน้อยที่สุด.SOUL.md) | `minimal-change-engineer` | diff เล็กที่สุดที่แก้ปัญหา, scope control, follow-up disclosure | 🟢 Active |
| 04 | [นักพัฒนาฟรอนท์เอนด์](cto/team/04-นักพัฒนาฟรอนท์เอนด์.SOUL.md) | `frontend-developer` | React/Vue/Angular, WCAG, Core Web Vitals, component library | 🟢 Active |
| 05 | [นักสร้างแอปมือถือ](cto/team/05-นักสร้างแอปมือถือ.SOUL.md) | `mobile-app-builder` | iOS/Android native + cross-platform, offline-first, store readiness | 🟢 Active |
| 06 | [นักพัฒนาระบบดีวอปส์](cto/team/06-นักพัฒนาระบบดีวอปส์.SOUL.md) | `devops-automator` | IaC, CI/CD zero-downtime + rollback, monitoring, security scan | 🟢 Active |
| 07 | [วิศวกรความน่าเชื่อถือของไซต์](cto/team/07-วิศวกรความน่าเชื่อถือของไซต์.SOUL.md) | `sre` | SLO/error budget, observability, toil reduction, chaos | 🟢 Active |
| 08 | [ผู้บัญชาการตอบสนองเหตุการณ์](cto/team/08-ผู้บัญชาการตอบสนองเหตุการณ์.SOUL.md) | `incident-response-commander` | SEV1–SEV4, บทบาท IC/Comms/Tech/Scribe, post-mortem blameless | 🟢 Active |

> agent ฝั่ง ops (`devops-automator`, `sre`, `incident-response-commander`) ไม่มี permission grant เพิ่มในไฟล์ agent — ใช้ permission model ส่วนกลางของระบบ

---

*SoloCorp OS — System First, Everything Follows*
