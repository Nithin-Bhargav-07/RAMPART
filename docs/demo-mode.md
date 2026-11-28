# RAMPART Demo Mode Guide

Demo Mode provides a complete, isolated, deterministic demonstration environment for product walkthroughs, stakeholder presentations, and screen recordings.

---

## 1. Entering Demo Mode

You can open the **Demo Scenario Manager** from two locations:
1. **Command Center (`/app`):** Click **Demo Mode** (or **Demo Scenarios**) in the page header.
2. **Settings (`/app/settings`):** Click **Open Demo Scenarios** in the **Demo Scenario Manager** card.

Selecting **Load Scenario** on any scenario activates Demo Mode (`OPERATING_MODE = DEMO`) and loads that scenario's deterministic dataset into `rampart_demo.db`.

---

## 2. The Seven Prepared Scenarios

| Scenario | ID | What It Demonstrates |
| :--- | :--- | :--- |
| **Healthy Canary Rollout** | `healthy_canary` | 10% treatment allocation (`checkout_one_click_v2`), 4,500 control / 500 treatment samples, Gate `READY`, Guard `HEALTHY` (`CONTINUE`), clean simulated provenance. |
| **Critical Rollout Incident** | `critical_incident` | Treatment error rate spike (`6.80%` vs `0.50%`) and elevated p95 latency across 2 consecutive windows, Guard `CRITICAL` (`ROLLBACK_RECOMMENDED`), Critical Attention Queue item, assigned investigation (`demo_op_marcus`), triage note, and Chronicle incident trail. |
| **Pre-rollout Readiness / Gate Blocked** | `gate_blocked` | Missing `latency_p95` and unverified `error_rate` telemetry causing Gate to return `BLOCKED` with explicit reasons; rollout remains in `GATE_EVALUATED`. |
| **Insufficient Telemetry Evidence** | `insufficient_evidence` | Only 12 treatment samples (< 100 policy minimum), causing Guard to return `INSUFFICIENT_EVIDENCE` instead of falsely reporting `HEALTHY`. |
| **Governance and Accountability** | `governance_accountability` | 4 synthetic demo team accounts (`ADMIN`, `OPERATOR`, `DEVELOPER`), 4-step lifecycle history (`DRAFT` → `GATE_EVALUATED` → `ACTIVE` → `PAUSED` → `ACTIVE`), resolved compliance review, and SHA-256 Chronicle verification. |
| **Successfully Completed Rollout** | `completed_rollout` | Full lifecycle history ending in `COMPLETED` at 100% treatment (`modern_cart_drawer`) with 24,500 evaluated samples and final `HEALTHY` assessment. |
| **Multiple Active Rollouts** | `multiple_active` | 4 simultaneous active rollouts across teams with 5%–25% allocations and mixed `HEALTHY`, `AT_RISK`, `CRITICAL`, and `INSUFFICIENT_EVIDENCE` states, populating Command Center and Attention Queue. |

---

## 3. Switching, Resetting & Guided Walkthroughs

- **Switching Scenarios:** Click **Switch Scenario** in the persistent `DEMO MODE` banner (or open the Demo Scenario Manager) and select another scenario. The backend wipes `rampart_demo.db` and seeds the new scenario cleanly, while the frontend remounts `<Outlet>` so zero stale state carries over.
- **Resetting a Scenario:** Click **Reset** in the `DEMO MODE` banner (or **Reset Active** in the modal) to restore the active scenario's exact initial dataset and fixed timestamps (`2026-11-15T14:00:00Z` anchor). Repeatedly loading or resetting never creates duplicate records.
- **Guided Walkthrough:** Click **Guided Walkthrough** on a scenario card (or in the banner) to open the bottom presenter bar. Use **Previous** / **Next** to navigate the recommended pages in order with talking points and highlight cues—without mutating operational state.

---

## 4. Exiting Demo Mode

Click **Exit Demo** in the `DEMO MODE` banner (or **Exit Demo Mode** in Settings / Demo Scenario Manager). RAMPART immediately clears Demo Mode state and routes all requests back to the operational database (`rampart.db` / `DATABASE_URL`).

---

## 5. Synthetic Evidence & Isolation Guarantees

- **Separate Database:** Demo Mode reads and writes exclusively to `rampart_demo.db` (`DemoSessionLocal`), never `rampart.db`.
- **No Credential Copying:** Operator authentication (`get_current_session`) remains validated against the operational database; demo users in `rampart_demo.db` carry locked non-loginable hashes and `(Demo)` labels.
- **Explicit Provenance:** Demo Flagsmith snapshots are tagged `SYNTHETIC_FIXTURE`, rollouts carry `DEMO` provenance badges, and Chronicle telemetry/Gate events are tagged `SIMULATED` (never `PRODUCTION`).
- **Blocked Live Actions:** While Demo Mode is active, live Flagsmith/Prometheus configuration changes, connection tests, snapshot fetches, and live Guard Prometheus polling are blocked with `HTTP 403`.
