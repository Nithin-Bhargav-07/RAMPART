# RAMPART User Guide

This guide explains how operators, developers, and administrators use RAMPART's workspace pages.

---

## 1. Roles & Permissions

RAMPART enforces role-based access control on the backend:
- **DEVELOPER:** Read-only access to Command Center, Rollouts, Gate, Guard, Chronicle, and integration status.
- **OPERATOR:** Developer permissions plus creating rollouts, running Gate/Guard evaluations, transitioning rollout lifecycles, managing investigations, and controlling Demo Mode scenarios.
- **ADMIN:** Operator permissions plus user management (`/api/v1/users`) and configuring/disconnecting Flagsmith and Prometheus integrations.

---

## 2. Command Center (`/app`)

![RAMPART Command Center](screenshots/dashboard-final.png)

The Command Center provides an at-a-glance triage view:
- **Summary Cards:**
  - **Active Rollouts:** Counts live operational `ACTIVE` rollouts. Demo and historical test records are isolated and shown in the subtitle rather than inflated into live health.
  - **Needs Attention:** Counts unresolved `CRITICAL` and `WARNING`/`AT_RISK` investigations on live rollouts.
  - **Gate Checks (24h):** Breakdown of `READY`, `WARNING`, and `BLOCKED` Gate assessments in the last 24 hours.
  - **Monitoring Status:** Combined health of Flagsmith and Prometheus integrations.
- **Attention Queue:** Lists rollouts with open findings or breaches, filterable by `All`, `Live`, and `Demo / Simulated`. Operators can open action modals to acknowledge, assign, investigate, resolve, or dismiss findings.
- **Rollouts Table:** Displays rollouts with lifecycle status, Gate/Guard badges, and **Provenance Badges** (`LIVE`, `DEMO`, `HISTORICAL TEST`, `UNVERIFIED`).
- **Recent Activity & Recommendations:** Displays recent Chronicle events and role-appropriate next actions.

---

## 3. Rollouts (`/app/rollouts`) & Rollout Detail (`/app/rollouts/:rolloutId`)

![Rollouts](screenshots/rollouts.png)

- **Creating a Rollout:** Operators can create a rollout tied to a Flagsmith snapshot, specifying `feature_name`, `environment`, `experiment_id`, `rollout_type` (`BOOLEAN_TOGGLE`, `CANARY`, `MULTIVARIATE`), `control_variant`, `treatment_variants`, `variant_allocations`, and `required_metrics`.
- **Lifecycle State Machine (`app/rollouts/lifecycle.py`):**
  Rollouts follow explicit transitions:
  - `DRAFT` → `GATE_EVALUATED` or `CANCELLED`
  - `GATE_EVALUATED` → `ACTIVE`, `DRAFT`, or `CANCELLED`
  - `ACTIVE` → `PAUSED`, `SUCCESSFULLY_COMPLETED`, `STOPPED`, or `ROLLED_BACK`
  - `PAUSED` → `ACTIVE`, `STOPPED`, or `ROLLED_BACK`
  - Terminal states (`SUCCESSFULLY_COMPLETED`, `STOPPED`, `ROLLED_BACK`, `CANCELLED`) cannot transition further.
- **Rollout Detail:** Shows the Provenance Banner (`LIVE`, `DEMO`, `HISTORICAL_TEST`, or `UNVERIFIED`), Flagsmith feature/segment context, Gate and Guard summaries, Lifecycle Transitions history, and Investigations with timestamped notes.

---

## 4. Gate — Pre-Rollout Validation (`/app/gate`)

![Gate Pre-Rollout Validation](screenshots/gate.png)

Select a rollout and click **Run Gate Evaluation** (Operator/Admin):
- **READY:** Static configuration is valid, required metrics are available, and all 6 simulated policy scenarios pass.
- **WARNING:** Configuration is valid, but telemetry readiness is `STALE` or `UNVERIFIED` (or traffic thresholds may delay detection).
- **BLOCKED:** Configuration error (e.g., allocations > 100%, reserved Prometheus label used as variant), missing required monitoring, or strict readiness failure. Gate lists exact `blocking_reasons` explaining why activation should not proceed.

---

## 5. Guard — Runtime Risk Assessment (`/app/guard`)

![Guard Risk Assessment](screenshots/guard.png)

Select a rollout and evaluation window (in minutes) to run an on-demand Guard evaluation (or inspect the latest assessment and `MonitoringWorker` status):
- **Statuses:**
  - `HEALTHY`: Sufficient evidence and all metrics within policy thresholds.
  - `AT_RISK`: Threshold breached (or single critical breach before hysteresis threshold is met).
  - `CRITICAL`: Sustained critical threshold breach across `consecutive_breaches_required` windows.
  - `INSUFFICIENT_EVIDENCE`: Sample counts below `min_control_samples` / `min_treatment_samples`, insufficient window duration, or stale telemetry. Insufficient evidence is **never** displayed as `HEALTHY`.
- **Advisory Recommendations:** `CONTINUE`, `INVESTIGATE`, `PAUSE_ROLLOUT`, or `ROLLBACK_RECOMMENDED`. Operators execute flag changes manually in Flagsmith.

---

## 6. Investigations & Ownership

When Guard detects breaches (or when seeded in Demo Mode), persistent `InvestigationRecord` items appear in the Attention Queue and Rollout Detail:
- **Assignment:** Eligible assignees are active `ADMIN` and `OPERATOR` accounts (`/api/v1/investigations/assignees`).
- **Statuses:** `OPEN`, `ACKNOWLEDGED`, `INVESTIGATING`, `RESOLVED`, `DISMISSED`.
- **Notes:** Operators and developers can review timestamped `InvestigationNoteRecord` entries; every status change and assignment is recorded in Chronicle.

---

## 7. Chronicle — Audit Timeline & Verification (`/app/chronicle`)

![Chronicle Audit Timeline](screenshots/chronicle.png)

Chronicle displays the append-only audit journal filterable by environment, feature, rollout, and `evidence_kind` (`PRODUCTION`, `SIMULATED`, `OPERATOR_RECORDED`, `SYSTEM_GENERATED`):
- Click **Verify Integrity** to run `IntegrityVerifier.verify_stream()` across streams.
- Verification recomputes SHA-256 `payload_hash` and `event_hash` links to detect tampering or sequence gaps.

---

## 8. Settings & Integrations (`/app/settings`)

![Settings](screenshots/settings.png)

- **Demo Scenario Manager Card:** Enter Demo Mode, switch scenarios, reset, or exit Demo Mode.
- **Flagsmith Management API (Admin):** Configure API URL and Master API Key (encrypted at rest), test connection, select target project/environment, and fetch normalized snapshots.
- **Prometheus Telemetry (Admin):** Configure Prometheus URL, authentication, TLS verification, test connectivity, and map metric names.
