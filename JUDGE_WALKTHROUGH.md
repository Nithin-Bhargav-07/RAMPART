# RAMPART — Judge & Technical Evaluator Walkthrough

**Official Repository:** [https://github.com/Nithin-Bhargav-07/RAMPART](https://github.com/Nithin-Bhargav-07/RAMPART)  
**Estimated Presentation Time:** 5–8 minutes  
**Audience:** Hackathon judges, engineering leaders, SRE/platform reviewers

---

## Judge Access

- **Live Application:** [https://rampart-l3ia.onrender.com/](https://rampart-l3ia.onrender.com/)
- **Demo Video:** [https://www.youtube.com/watch?v=VIKTOAQ1ITU](https://www.youtube.com/watch?v=VIKTOAQ1ITU)
- **Demo Username:** `rampart_judge`
- **Demo Password:** Supplied separately for evaluation (not stored in the repository)

> **Note:** This is a shared, least-privileged (`DEMO` role) account intended solely for product demonstration. It permits read-only exploration and Demo Mode scenario switching while blocking user management, operational rollout mutations, and live integration changes.

### Logging In and Opening Demo Scenarios

1. Visit [https://rampart-l3ia.onrender.com/](https://rampart-l3ia.onrender.com/) and log in via the standard login page using `rampart_judge` and the evaluation password.
2. From the Command Center (`/app`), click **Demo Mode** (or **Demo Scenarios** if already active) to open the **Demo Scenario Manager**.
3. Choose any prepared scenario to seed the isolated demo database, then use the **Guided Walkthrough** bar or sidebar navigation to inspect Rollouts, Gate, Guard, and Chronicle.

---

## 1. Opening Introduction (30 seconds)

> *"RAMPART stands for **Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments**. It is an independent safety, pre-rollout verification, and governance layer built around feature-flag platforms like Flagsmith and telemetry systems like Prometheus."*

**Key Differentiator:**  
RAMPART does **not** replace Flagsmith's flag evaluation engine and does **not** perform autonomous rollbacks. Flagsmith decides *who gets which variant*; RAMPART verifies *whether a rollout is safe to launch*, detects *whether live metrics are degrading*, and records *tamper-evident audit evidence* for human operators.

---

## 2. The Operational Problem (45 seconds)

Modern teams ship behind feature flags, but four operational gaps remain:
1. **Rollout Visibility:** Teams lack a unified view connecting flag allocations to live error rates and latency.
2. **Risk Detection:** Raw Prometheus metrics don't enforce minimum sample sizes, variant attribution, or hysteresis against transient spikes.
3. **Governance & Accountability:** Approvals, pauses, and incident triage are rarely tied to a single accountable operator and rollout lifecycle.
4. **Evidence & Auditability:** When a rollout fails—or passes—teams need provable, hash-chained evidence of what the system observed and why a decision was made.

---

## 3. Product Architecture (45 seconds)

RAMPART coordinates four core capabilities:
- **Command Center:** Triage workspace separating live operational health from isolated demo/test artifacts, with a severity-ranked Attention Queue.
- **Gate (Pre-Rollout):** Validates rollout configurations, checks Prometheus metric readiness, and runs 6 deterministic policy simulations *before* production traffic is exposed.
- **Guard (Runtime):** Evaluates control vs. treatment observations using deterministic policies and stateful breach/recovery hysteresis.
- **Chronicle (Audit):** Append-only, SHA-256 hash-chained evidence store linking every Gate, Guard, lifecycle, and operator action.

---

## 4. Live Product Walkthrough & Demo Scenarios (4–5 minutes)

Before presenting, log into RAMPART (`/app`) and ensure the backend (`uvicorn app.main:app --port 8000`) and frontend (`npm --prefix frontend run dev`) are running.

> **Tip:** Every Demo Mode scenario runs against an isolated `rampart_demo.db` database, displays a persistent **DEMO MODE** banner, and includes an optional **Guided Walkthrough** bar at the bottom of the screen.

### Suggested 5-Minute Presentation Sequence

| Time | Scenario / Step | What It Proves |
| :--- | :--- | :--- |
| 0:00–1:30 | Intro + **Multiple Active Rollouts** | Fleet-wide triage, Attention Queue, provenance isolation |
| 1:30–2:30 | **Critical Rollout Incident** | Hysteresis escalation (`AT_RISK` → `CRITICAL`), operator assignment, Chronicle |
| 2:30–3:15 | **Pre-rollout Readiness / Gate Blocked** | Catching missing telemetry before production exposure |
| 3:15–3:50 | **Insufficient Telemetry Evidence** | Evidence precedence (never faking `HEALTHY` on low traffic) |
| 3:50–4:30 | **Governance and Accountability** | Multi-role lifecycle transitions + Chronicle SHA-256 verification |
| 4:30–5:00 | **Healthy Canary** / **Completed Rollout** + Closing | Clean 10% canary, 100% completion lifecycle, Exit Demo Mode |

---

### Scenario-by-Scenario Presenter Guide

#### Scenario 1: Multiple Active Rollouts (`multiple_active`)
- **How to load:** Click **Demo Mode** in the Command Center header → click **Load Scenario** on **Multiple Active Rollouts**.
- **Pages to visit:** Command Center (`/app`) → Rollouts (`/app/rollouts`) → Rollout Detail (`/app/rollouts/demo-rollout-multi-critical`).
- **What the judge should observe:**
  - Persistent amber **DEMO MODE** banner at the top.
  - Summary Cards showing **4 simulated demo** rollouts and **2 simulated findings** (clearly labeled as simulated, not live operational health).
  - Attention Queue ranking `inventory_reserve_sync` (`CRITICAL`) above `personalized_recs_v3` (`AT_RISK`).
  - Rollouts table showing 4 teams/allocations (5%–25%) with mixed `HEALTHY`, `AT_RISK`, `CRITICAL`, and `INSUFFICIENT_EVIDENCE` badges.
- **Suggested explanation:** *"Here is a realistic multi-team rollout fleet. RAMPART separates simulated demo evidence from live production metrics and immediately prioritizes the critical error spike over the latency warning."*

#### Scenario 2: Critical Rollout Incident (`critical_incident`)
- **How to load:** Click **Switch Scenario** in the banner → click **Guided Walkthrough** on **Critical Rollout Incident**.
- **Pages to visit:** Command Center (`/app`) → Rollout Detail (`/app/rollouts/demo-rollout-critical-incident`) → Guard (`/app/guard`) → Chronicle (`/app/chronicle`).
- **What the judge should observe:**
  - Treatment error rate spiked to `6.80%` vs `0.50%` control across **2 consecutive evaluation windows**.
  - Guard escalated to `CRITICAL` with advisory recommendation `ROLLBACK_RECOMMENDED`.
  - An open `CRITICAL` investigation is assigned to `demo_op_marcus` with a triage note.
- **Suggested explanation:** *"Guard doesn't panic on a single noisy blip—it tracks consecutive breaches. After two sustained breaches, it escalates to CRITICAL, opens an investigation assigned to an SRE, and recommends a rollback while leaving the final flag change to the human operator."*

#### Scenario 3: Pre-rollout Readiness / Gate Blocked (`gate_blocked`)
- **How to load:** **Switch Scenario** → **Load Scenario** on **Pre-rollout Readiness / Gate Blocked**.
- **Pages to visit:** Rollouts (`/app/rollouts`) → Gate (`/app/gate?rollout=demo-rollout-gate-blocked`).
- **What the judge should observe:**
  - `dynamic_pricing_ml_v3` is held in `GATE_EVALUATED` (never `ACTIVE`).
  - Gate returns `BLOCKED` and lists the exact blocking reasons: missing `latency_p95` telemetry and unverified `error_rate` mapping.
- **Suggested explanation:** *"Before a single user sees this pricing experiment, Gate checks whether Prometheus actually has the required metrics. Because latency_p95 is missing, Gate blocks the rollout."*

#### Scenario 4: Insufficient Telemetry Evidence (`insufficient_evidence`)
- **How to load:** **Switch Scenario** → **Load Scenario** on **Insufficient Telemetry Evidence**.
- **Pages to visit:** Command Center (`/app`) → Guard (`/app/guard`).
- **What the judge should observe:**
  - `ai_search_reranker` has only 12 treatment samples (below the 100-sample policy minimum).
  - Guard reports `INSUFFICIENT_EVIDENCE`, never `HEALTHY`.
- **Suggested explanation:** *"A common monitoring bug is treating 'zero errors on 12 requests' as healthy. RAMPART enforces an evidence-precedence rule: until minimum sample counts are met, status stays INSUFFICIENT_EVIDENCE."*

#### Scenario 5: Governance and Accountability (`governance_accountability`)
- **How to load:** **Switch Scenario** → **Load Scenario** on **Governance and Accountability**.
- **Pages to visit:** Rollout Detail (`/app/rollouts/demo-rollout-governance`) → Chronicle (`/app/chronicle`) → Settings (`/app/settings`).
- **What the judge should observe:**
  - Four explicit lifecycle transitions (`DRAFT` → `GATE_EVALUATED` → `ACTIVE` → `PAUSED` → `ACTIVE`) attributed to distinct synthetic demo users (`demo_dev_priya`, `demo_op_marcus`, `demo_op_liam`, `demo_admin_elena`).
  - Clicking **Verify Integrity** on `/app/chronicle` verifies SHA-256 hash chains across all streams.
  - In Settings, external Flagsmith/Prometheus mutations are locked while in Demo Mode.
- **Suggested explanation:** *"Every approval, pause, and resumption is attributed to a role and recorded in Chronicle. Running Verify Integrity recomputes the SHA-256 hash chain to confirm no audit records were altered."*

#### Scenario 6: Healthy Canary Rollout (`healthy_canary`)
- **How to load:** **Switch Scenario** → **Load Scenario** on **Healthy Canary Rollout**.
- **Pages to visit:** Rollout Detail (`/app/rollouts/demo-rollout-healthy-canary`) → Gate (`/app/gate`).
- **What the judge should observe:**
  - 90% control / 10% treatment canary of `checkout_one_click_v2`, 5,000 total samples, Gate `READY`, Guard `HEALTHY` (`CONTINUE`).
- **Suggested explanation:** *"When telemetry is healthy and sample counts are sufficient, Gate and Guard give operators confidence to proceed."*

#### Scenario 7: Successfully Completed Rollout (`completed_rollout`)
- **How to load:** **Switch Scenario** → **Load Scenario** on **Successfully Completed Rollout**.
- **Pages to visit:** Rollouts (`/app/rollouts`) → Rollout Detail (`/app/rollouts/demo-rollout-completed`).
- **What the judge should observe:**
  - `modern_cart_drawer` in terminal `COMPLETED` status at 100% treatment with 24,500 evaluated samples and full historical audit trail.
- **Closing action:** Click **Exit Demo** in the banner to return cleanly to Operational Mode.

---

## 5. Safety & Trust Guarantees

- **Advisory-Only:** RAMPART never modifies Flagsmith flags or triggers autonomous rollbacks.
- **Provenance Separation:** Every snapshot (`FLAGSMITH_LIVE` vs. `SYNTHETIC_FIXTURE`) and Chronicle event (`PRODUCTION`, `SIMULATED`, `OPERATOR_RECORDED`, `SYSTEM_GENERATED`) is explicitly tagged. Synthetic records never inflate live operational health counts.
- **Chronicle Integrity Semantics:** SHA-256 hash chains detect tampering, modified payloads, or sequence gaps, though they are described accurately as *tamper-evident* (a privileged DBA with direct SQL access could still drop or rewrite database tables).
- **Demo Isolation:** Demo Mode uses a separate `rampart_demo.db`, blocks live integration endpoints (`HTTP 403`), and never copies operational user credentials.

---

## 6. Closing Statement

> *"RAMPART gives engineering and platform teams a deterministic safety net around feature rollouts: Gate catches misconfigurations before launch, Guard detects regressions with statistical discipline, and Chronicle preserves a verifiable audit trail—all while keeping humans in control."*

---

## 7. Potential Judge Questions & Answers

**Q: Why is RAMPART needed if Flagsmith already exists?**  
**A:** Flagsmith excels at flag evaluation, targeting, and environment management, but it does not perform pre-rollout Prometheus readiness checks, stateful multi-window risk hysteresis, or hash-chained audit verification. RAMPART complements Flagsmith as an independent safety and governance layer.

**Q: What does RAMPART add beyond Prometheus and Grafana?**  
**A:** Prometheus stores raw time series and Grafana visualizes charts. RAMPART binds those metrics to specific Flagsmith rollout configurations, enforces minimum sample thresholds (`INSUFFICIENT_EVIDENCE`), tracks consecutive breach hysteresis, manages operator investigations, and archives decisions in Chronicle.

**Q: How does Gate differ from Guard?**  
**A:** **Gate** runs *before* a rollout is activated—checking allocation math, metric readiness, and 6 simulated policy scenarios. **Guard** runs *during* an active rollout—evaluating real observation windows against policy thresholds.

**Q: How are risk findings generated?**  
**A:** Deterministically by `GuardEngine` (`src/rampart/guard/engine.py`) using validated `GuardPolicy` rules (sample minimums, relative/absolute error-rate thresholds, p95 latency thresholds, and consecutive breach counters). No ML black boxes or frontend score calculations are used.

**Q: How is evidence verified?**  
**A:** Chronicle computes canonical JSON SHA-256 `payload_hash` and chains `previous_event_hash` into `event_hash` per stream. `IntegrityVerifier.verify_stream()` replays the chain on demand to detect payload tampering or sequence gaps.

**Q: How does RAMPART avoid unsafe automated actions?**  
**A:** By design, RAMPART's Flagsmith adapter is read-only for snapshots and discovery, and Guard outputs advisory `Recommendation` enums (`CONTINUE`, `INVESTIGATE`, `PAUSE_ROLLOUT`, `ROLLBACK_RECOMMENDED`). Operators execute flag changes deliberately.

**Q: How is demo data isolated?**  
**A:** Demo Mode routes sessions to `DemoSessionLocal` (`rampart_demo.db`), validates auth sessions strictly against the operational DB (`get_operational_db`), blocks live integration mutations with `403 Forbidden`, and labels all demo records as `DEMO` / `SIMULATED`.

**Q: What are the current limitations and future improvements?**  
**A:** Current limitations include: (1) local SQLite/single-node deployment defaults (PostgreSQL is supported via `DATABASE_URL` and Docker Compose), (2) SSRF protection blocks `localhost` integrations unless explicitly enabled for local development, and (3) Chronicle's tamper-evidence is database-resident rather than replicated to external WORM storage. Future work includes cold-tier Chronicle archiving and external webhook/Slack notifications for critical findings.

---

## 8. Companion Deliverable: `flagsmith-safe-release` Agent Skill

Alongside the RAMPART web application, the repository includes an independently evaluable Agent Skill at [`.agent/skills/flagsmith-safe-release/SKILL.md`](.agent/skills/flagsmith-safe-release/SKILL.md) (documented in [`docs/agent-skill.md`](docs/agent-skill.md)).

- **What it is:** A structured workflow skill (`SKILL.md`, `scripts/release-state.sh`, `assets/percent-split.rules.json`, and `references/`) that guides coding agents through safe, human-approved Flagsmith flag creation, code guarding, percentage-split widening, segment-override rollback, and cleanup.
- **Independence:** The main RAMPART product demo does **not** depend on demonstrating this skill; judges can review [`docs/agent-skill.md`](docs/agent-skill.md) independently.

