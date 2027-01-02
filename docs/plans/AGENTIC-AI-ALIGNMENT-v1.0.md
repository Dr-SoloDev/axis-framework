# Agentic AI Architecture Alignment

> **สถานะ:** v1.0 (2027-01-02) · เจ้าของทิศทาง: Owner · ตรวจความถูกต้องกับระบบจริงโดย CEO
> **ที่มา:** เอกสารประกาศตัวของ axis-framework ในยุคที่ AXIS ผ่านจาก "AI agent" สู่ "Agentic AI system"

The design of **axis-framework** aligns with the core pillars of **Agentic AI**—specifically the shift from a single assistant toward **AI as an Organization**, where responsibilities, handoffs, and execution boundaries are explicitly governed.

### 1. Specialized Multi-Agents
* **Agentic AI Pillar:** Complex goals are decomposed across domain-specific agents rather than handled by a single generalist prompt.
* **axis-framework Alignment:** Structures operations as **SoloCorp OS** with explicit hierarchy (CEO, COO, Department Heads, and Specialists; canonical roster defined in `config/departments.json` to avoid documentation drift), preventing accountability loss when domains such as finance, architecture, QA, and content collide.

### 2. Orchestration & Routing
* **Agentic AI Pillar:** A coordination layer sequences tasks, manages handoffs, and aggregates outcomes across agents.
* **axis-framework Alignment:** Uses a **Two-Tier Architecture** that separates the Control Layer (decisions and approvals across Heads) from the Data Layer (artifacts and reports over the Central Bus / `busd`), paired with a dedicated **Orchestrator** role.

### 3. Planning & Decomposition
* **Agentic AI Pillar:** A planning stage breaks high-level objectives into actionable sub-tasks for specialized workers.
* **axis-framework Alignment:** Enforces a strict boundary between **Deciding** and **Doing**, letting Heads set strategy and delegate execution to Specialists.

### 4. Bounded Autonomy
* **Agentic AI Pillar:** Scheduled execution loops pull work, evaluate state, and progress toward a target outcome without constant manual micromanagement.
* **axis-framework Alignment:** Incorporates a **Loop Runner** (cron-based loops) to dequeue tasks, run verification cycles, and process workloads on schedule **within human-approved gates**. Loops may remain dormant or paused until required human gates are cleared.

### 5. Governance & Evidence
* **Agentic AI Pillar:** Responsible agentic systems require verifiable accountability, bounded authority, and auditable execution rather than blind autonomy.
* **axis-framework Alignment:** Differentiates itself from general agentic frameworks through built-in governance controls—including the **D1–D4 certification ladder**, **independent checker** verification, traceable **audit trails**, and explicit **L1–L5 decision levels**.

### Summary
**axis-framework** translates Agentic AI principles into a governed organizational operating system—pairing **Named Ownership** (`config/departments.json`) and **Human-Approved Gates** with a **Central Bus** (`busd`) for traceable coordination, evidence, and auditability.
