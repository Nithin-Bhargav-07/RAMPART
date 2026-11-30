# RAMPART

**Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments**

**Official Repository:** [https://github.com/Nithin-Bhargav-07/RAMPART](https://github.com/Nithin-Bhargav-07/RAMPART)

RAMPART is an independent safety, pre-rollout verification, and governance layer for feature-flag and experimentation platforms (primarily [Flagsmith](https://flagsmith.com/)).

RAMPART does **not** replace Flagsmith or evaluate flags in place of Flagsmith. Instead, it wraps rollout workflows with deterministic pre-deployment checks (**Gate**), continuous or on-demand telemetry risk evaluation (**Guard**), and a tamper-evident audit timeline (**Chronicle**).

![RAMPART Command Center](docs/screenshots/dashboard-final.png)

---

## Judge Access

- **Live Application:** [https://rampart-l3ia.onrender.com/](https://rampart-l3ia.onrender.com/)
- **Demo Video:** [https://www.youtube.com/watch?v=VIKTOAQ1ITU](https://www.youtube.com/watch?v=VIKTOAQ1ITU)
- **Demo Username:** `rampart_judge`
- **Demo Password:** Supplied separately for evaluation (not stored in the repository)

> **Note:** `rampart_judge` is a shared, least-privileged (`DEMO` role) demonstration account. It cannot modify operational rollouts, manage users, or alter live Flagsmith/Prometheus integrations.

### How to Explore Demo Scenarios

1. Open [https://rampart-l3ia.onrender.com/](https://rampart-l3ia.onrender.com/) and sign in with `rampart_judge`.
2. In the Command Center (`/app`), click **Demo Mode** (or **Demo Scenarios** if Demo Mode is already active) in the top-right action bar.
3. Select any of the 7 deterministic scenarios (for example, *Critical Rollout Incident* or *Multiple Active Rollouts*) to load isolated demo data and follow the **Guided Walkthrough** bar across Command Center, Rollouts, Gate, Guard, and Chronicle.

---

## Why RAMPART Is Needed

Feature-flag platforms make it easy to toggle features or adjust percentage rollouts, while metrics backends like Prometheus record raw time-series data. However, engineering teams still face critical operational gaps between flag configuration and production safety:

1. **Unvalidated Rollout Configurations:** Flags can be enabled with missing telemetry mappings, invalid traffic splits, or insufficient traffic volume to detect regressions.
2. **Ad-Hoc Telemetry Interpretation:** Raw error-rate spikes or p95 latency drifts are often checked manually without consistent thresholds, minimum sample requirements, or hysteresis against transient noise.
3. **Weak Governance & Attribution:** Knowing *who* approved a rollout, *why* it was paused, or *what* evidence justified a decision is frequently scattered across chat threads and dashboards.
4. **Conflation of Synthetic & Live Evidence:** Test fixtures and simulated checks can be mistaken for real production telemetry if provenance is not tracked explicitly.

RAMPART closes these gaps while remaining **strictly advisory**: it never mutates Flagsmith flags or executes autonomous rollbacks.

---

## Core Capabilities

| Component | Purpose | Key Outputs |
| :--- | :--- | :--- |
| **Command Center** | Operational triage dashboard (`/app`) | Live vs. isolated Demo/Test counts, prioritized Attention Queue, 24h Gate summary, integration health |
| **Gate** | Pre-rollout validation engine (`/app/gate`) | `READY`, `WARNING`, or `BLOCKED` decision; static config validation; monitoring readiness; 6 deterministic policy simulations |
| **Guard** | Runtime risk assessment engine (`/app/guard`) | `HEALTHY`, `AT_RISK`, `CRITICAL`, or `INSUFFICIENT_EVIDENCE` status; `CONTINUE`, `INVESTIGATE`, `PAUSE_ROLLOUT`, or `ROLLBACK_RECOMMENDED` advisory |
| **Chronicle** | Tamper-evident audit timeline (`/app/chronicle`) | Append-only event journal with SHA-256 hash chaining (`payload_hash`, `previous_event_hash`, `event_hash`) and on-demand stream verification |
| **Demo Mode** | Isolated multi-scenario presentation environment | 7 deterministic scenarios backed by `rampart_demo.db`, persistent `DEMO MODE` banner, and guided presenter walkthrough |

---

## How RAMPART Works

1. **Connect & Snapshot (Read-Only):** RAMPART connects to Flagsmith's Management API (read-only) to discover projects/environments and capture fingerprinted configuration snapshots, and connects to Prometheus to inspect metric availability and histogram suitability.
2. **Pre-Rollout Validation (Gate):** Before a rollout is activated, Gate validates variant allocations ($\le 100\%$), checks Prometheus metric readiness (`error_rate`, `latency_p95`), and simulates 6 failure scenarios through `GuardEngine` (explicitly tagged as `SIMULATED` evidence).
3. **Runtime Risk Monitoring (Guard):** Once active, Guard evaluates control vs. treatment observations over configurable windows. If sample counts fall below policy minimums, Guard returns `INSUFFICIENT_EVIDENCE` rather than falsely reporting `HEALTHY`. Sustained breaches trigger stateful escalation (`AT_RISK` $\rightarrow$ `CRITICAL`) and create persistent **Investigations** assignable to operators.
4. **Audit & Verification (Chronicle):** Every Gate decision, Guard assessment, lifecycle transition, and investigation action is appended to Chronicle with explicit provenance (`PRODUCTION`, `SIMULATED`, `OPERATOR_RECORDED`, `SYSTEM_GENERATED`) and verified via `IntegrityVerifier.verify_stream()`.

---

## Architecture Overview

```mermaid
flowchart LR
    FS["Flagsmith Management API\n(Read-Only)"] --> FSA["Flagsmith Adapter\n& Normalizer"]
    PROM["Prometheus\n(/api/v1/query)"] --> PA["Prometheus Client\n& PromQL Escaping"]
    FSA -->|"Fingerprinted Snapshot"| GATE["Gate Engine\n(Pre-Rollout)"]
    PA -->|"Readiness Check"| GATE
    PA -->|"Normalized Observation"| GUARD["Guard Engine\n(Risk & Hysteresis)"]
    GATE -->|"READY / WARNING / BLOCKED"| CHRON["Chronicle Store\n(SHA-256 Hash Chain)"]
    GUARD -->|"Advisory Recommendation"| CHRON
    GUARD -->|"Findings"| INV["Investigations &\nAttention Queue"]
    CHRON --> UI["React Command Center\n(Vite + TypeScript)"]
    INV --> UI
```

See [Architecture](docs/architecture.md) for detailed component, database, and isolation diagrams.

---

## Technology Stack

- **Backend:** Python 3.10+, FastAPI, Starlette, Pydantic v2 / `pydantic-settings`, SQLAlchemy 2.x, Alembic, Uvicorn
- **Safety & SDK Core:** `flagsmith==6.5.0`, `flagsmith-flag-engine==11.1.2`, `prometheus-client`, `cryptography` (Fernet), `argon2-cffi` / `bcrypt`
- **Database:** PostgreSQL 16 (production / Docker) or SQLite (local development & isolated `rampart_demo.db`)
- **Frontend:** React 18, TypeScript 5, Vite 5, Tailwind CSS 3, React Router 6, Lucide Icons
- **Testing:** `pytest`, `httpx` / FastAPI `TestClient`, Node built-in test runner (`--experimental-strip-types`), Vitest + React Testing Library

---

## Quick Start

### 1. Prerequisites
- Python `>=3.10`
- Node.js `>=20` and `npm`
- Docker & Docker Compose (optional, for PostgreSQL)

### 2. Backend Setup
```bash
git clone https://github.com/Nithin-Bhargav-07/RAMPART.git
cd RAMPART
cp .env.example .env
pip install -e ".[test]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/api/v1/docs` and health status at `http://localhost:8000/api/v1/health`.

### 3. Frontend Setup
```bash
npm --prefix frontend install
npm --prefix frontend run dev -- --host
```
Open `http://localhost:5173` in your browser. On first launch, complete one-time administrator setup at `/setup` (or log in at `/login`).

For full setup instructions (including PostgreSQL via Docker and running tests), see [Getting Started](docs/getting-started.md).

---

## Demo Mode (Zero-Setup Presentations)

RAMPART includes an isolated **Demo Scenario Manager** accessible from the **Command Center** (`Demo Mode` / `Demo Scenarios`) or **Settings**:

- **7 Prepared Scenarios:** Healthy Canary Rollout, Critical Rollout Incident, Pre-rollout Readiness / Gate Blocked, Insufficient Telemetry Evidence, Governance and Accountability, Successfully Completed Rollout, and Multiple Active Rollouts.
- **Strict Isolation:** Demo Mode routes data sessions to a separate `rampart_demo.db`, never writes to `rampart.db`, never copies operational user credentials, and blocks live Flagsmith/Prometheus mutations (`HTTP 403`).
- **Guided Walkthrough:** Each scenario includes a step-by-step presenter bar guiding navigation across pages without mutating operational state.

See [Demo Mode Guide](docs/demo-mode.md) and [Judge Walkthrough](JUDGE_WALKTHROUGH.md).

---

## Safety Boundaries & Current Limitations

- **Advisory Only:** RAMPART never toggles Flagsmith flags, alters traffic allocations, or executes rollbacks automatically.
- **Tamper-Evident, Not Immutable:** Chronicle uses SHA-256 hash chains to *detect* payload modifications or sequence gaps, but cannot prevent a privileged DBA with direct SQL access from dropping or rewriting tables.
- **Provenance Separation:** Rollouts backed by `SYNTHETIC_FIXTURE` snapshots are classified as `DEMO` or `HISTORICAL_TEST` and are excluded from live operational health counts.
- **Local Development SSRF Policy:** Connecting to `http://localhost` Flagsmith or Prometheus instances requires explicitly setting `*_ALLOW_INSECURE_HTTP=true` and `*_ALLOW_PRIVATE_IPS=true` in `.env` (kept `false` by default).

---

## Documentation

- [Architecture](docs/architecture.md)
- [Getting Started](docs/getting-started.md)
- [User Guide](docs/user-guide.md)
- [Demo Mode Guide](docs/demo-mode.md)
- [Judge Walkthrough](JUDGE_WALKTHROUGH.md)
- [Companion Agent Skill Guide](docs/agent-skill.md)

---

## Agent Skill — Safe Flagsmith Releases

RAMPART also ships a companion Agent Skill ([`flagsmith-safe-release`](.agent/skills/flagsmith-safe-release/SKILL.md)) for coding agents executing end-to-end Flagsmith release workflows (creating dark flags, guarding code, binding deterministic percentage splits, widening rung-by-rung, rolling back via segment overrides, and archiving dead flags).

- See [Agent Skill Documentation](docs/agent-skill.md) for the full design, safety rules, CLI integration, and token-efficiency details.

