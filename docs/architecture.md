# RAMPART Architecture

This document describes the implemented backend, frontend, database, integration, and Demo Mode architecture of RAMPART.

---

## 1. High-Level System Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React 18 + TypeScript + Vite)"]
        UI["Command Center, Rollouts, Gate, Guard, Chronicle, Settings"]
        CTX["AuthContext & DemoContext"]
    end

    subgraph API["FastAPI Backend (app/)"]
        AUTH["Auth & RBAC\n(get_operational_db)"]
        ROUTES["REST API v1\n(get_db router)"]
        DEMO_API["Demo Scenario Manager\n(/api/v1/demo/*)"]
        GATE_ORCH["GateOrchestrator"]
        GUARD_ORCH["GuardOrchestrator"]
        CC_SVC["CommandCenterService"]
        PROV["Provenance Engine\n(app/rollouts/provenance.py)"]
    end

    subgraph Core["RAMPART Core Engines (src/rampart/)"]
        GATE_ENG["GateEngine"]
        GUARD_ENG["GuardEngine"]
        CHRON_SVC["ChronicleService & IntegrityVerifier"]
        SDK["Wrapper, Middleware & RampartMetrics"]
    end

    subgraph Storage["Isolated Persistence"]
        OP_DB[("Operational DB\n(PostgreSQL / rampart.db)")]
        DEMO_DB[("Demo DB\n(rampart_demo.db)")]
    end

    subgraph External["External Systems (Read-Only / SSRF-Guarded)"]
        FS["Flagsmith Management API"]
        PROM["Prometheus HTTP API"]
    end

    UI --> CTX
    CTX -->|"Cookie + X-CSRF-Token"| AUTH
    CTX --> ROUTES
    CTX --> DEMO_API
    AUTH --> OP_DB
    ROUTES -->|"OPERATIONAL"| OP_DB
    ROUTES -->|"DEMO"| DEMO_DB
    DEMO_API -->|"Wipe & Seed"| DEMO_DB
    ROUTES --> GATE_ORCH --> GATE_ENG
    ROUTES --> GUARD_ORCH --> GUARD_ENG
    ROUTES --> CC_SVC --> PROV
    GATE_ORCH --> CHRON_SVC
    GUARD_ORCH --> CHRON_SVC
    GATE_ORCH --> FS
    GUARD_ORCH --> PROM
```

---

## 2. Backend & Core Layers

The Python codebase is split cleanly between the **domain core** (`src/rampart/`) and the **FastAPI application** (`app/`):

### Core Domain (`src/rampart/`)
- **SDK Instrumentation (`wrapper.py`, `snapshot.py`, `middleware.py`, `metrics.py`):**
  - Wraps `flagsmith==6.5.0` (`get_identity_flags(..., transient=True)`), enforces 4-state variant classification (`CONTROL`, `TREATMENT`, `NOT_REPORTED`, `DISABLED`), isolates per-request evaluations via `RampartMiddleware`, and exposes bounded Prometheus metrics (`rampart_feature_evaluations_total`, `rampart_http_requests_total`, `rampart_http_request_duration_seconds`).
- **Gate (`src/rampart/gate/`):**
  - `validate_configuration()` checks allocation totals ($\le 100\%$), control/treatment separation, and Prometheus reserved label prevention.
  - `validate_monitoring_readiness()` checks metric availability and attribution.
  - `execute_all_scenarios()` runs 6 deterministic policy simulations through `GuardEngine`.
- **Guard (`src/rampart/guard/`):**
  - `GuardEngine.evaluate(observation, state)` produces a deterministic `GuardAssessment` and updated `GuardState` (tracking consecutive breaches, recovery hysteresis, and recommendation cooldowns).
- **Chronicle (`src/rampart/chronicle/`):**
  - `ChronicleRepository` is strictly append-only (no `update` or `delete` methods).
  - `hashing.py` computes canonical JSON SHA-256 `payload_hash` and chains `previous_event_hash` into `event_hash` per stream.
  - `IntegrityVerifier.verify_stream()` replays a stream to detect payload modification, broken hash links, or sequence gaps.

### FastAPI Application (`app/`)
- **API v1 Routers (`app/api/v1/`):** `health.py`, `auth.py`, `users.py`, `command_center.py`, `rollouts.py`, `investigations.py`, `chronicle.py`, `integrations_flagsmith.py`, `integrations_prometheus.py`, and `demo.py`.
- **Authentication & RBAC (`app/auth/`):** Server-side sessions stored as SHA-256 token hashes in `admin_sessions`, HTTP-only session cookies (`rampart_session`), `X-CSRF-Token` validation on state-changing requests, and role dependencies (`require_admin`, `require_operator`, `require_developer`).
- **Provenance Engine (`app/rollouts/provenance.py`):** Derives `LIVE`, `DEMO`, `HISTORICAL_TEST`, or `UNVERIFIED` classifications from persisted `FlagsmithSnapshotRecord.provenance` and Guard telemetry—never from `rollout.environment` strings.

---

## 3. Database Architecture

Schema migrations live in `alembic/versions/` (`0001_initial_schema.py` through `0007_snapshot_provenance.py`). Core tables include:
- `admin_users`, `admin_sessions` (multi-user RBAC and server-side sessions)
- `flagsmith_integrations`, `flagsmith_snapshots` (singleton connection config + append-only normalized snapshots)
- `prometheus_integrations` (singleton connection config + metric mappings)
- `rollouts`, `rollout_lifecycle_transitions`, `guard_states` (rollout definitions, audit transitions, hysteresis state)
- `investigations`, `investigation_notes` (persistent findings linked to rollouts and assignees)
- `chronicle_events` (hash-chained append-only event journal)

---

## 4. Flagsmith & Prometheus Integrations

### Flagsmith Integration (`app/integrations/flagsmith/`)
- **Read-Only Discovery & Snapshots:** Uses encrypted master API keys (Fernet via `FLAGSMITH_ENCRYPTION_KEY` / `SECRET_KEY` in `crypto.py`), SSRF validation (`ssrf.py`), project/environment selection, and snapshot normalization (`normalizer.py`) with SHA-256 configuration fingerprinting (`fingerprint.py`).
- **Provenance Tagging:** Live snapshots retrieved from Flagsmith are stored with `provenance="FLAGSMITH_LIVE"`.

### Prometheus Integration (`app/integrations/prometheus/`)
- **Safe Querying:** Validates URLs against SSRF policies (`ssrf.py`), escapes PromQL label matchers, checks histogram bucket suitability (`histogram.py`), and normalizes window observations (`normalizer.py`) for `GuardOrchestrator`.
- **Local Development SSRF Policy:** `FLAGSMITH_ALLOW_INSECURE_HTTP`, `FLAGSMITH_ALLOW_PRIVATE_IPS`, `PROMETHEUS_ALLOW_INSECURE_HTTP`, and `PROMETHEUS_ALLOW_PRIVATE_IPS` default to `false` and must be explicitly enabled for `http://localhost` testing.

---

## 5. Gate → Guard → Chronicle Data Flow

1. **Gate** reads a `RolloutRecord`, its associated `FlagsmithSnapshotRecord`, and `PrometheusIntegration` readiness, executes `GateEngine.evaluate()`, stores `last_gate_status`/`last_gate_assessment`, and appends a `SIMULATED` Gate event to Chronicle.
2. **Guard** (triggered manually or by `MonitoringWorker` when `MONITORING_WORKER_ENABLED=true`) queries Prometheus for the observation window, executes `GuardEngine.evaluate()`, updates `GuardStateRecord` and `RolloutRecord`, creates/updates `InvestigationRecord` findings on breaches, and records the assessment in Chronicle.
3. **Command Center** aggregates live rollouts and investigations (`DEMO` and `HISTORICAL_TEST` records are excluded from live operational counts) and exposes recent Chronicle activity.

---

## 6. Demo Mode Isolation

- **Separate Engine & SessionMaker:** `demo_engine` and `DemoSessionLocal` bind to `DEMO_DATABASE_URL` (`sqlite:///./rampart_demo.db`), with a runtime check forbidding `rampart.db`.
- **Operational Auth Preservation:** `get_current_session` and `/api/v1/auth/*` always use `get_operational_db()`, ensuring operational credentials are never copied into `rampart_demo.db`.
- **Deterministic Seeding:** `app/demo/seeder.py` wipes `rampart_demo.db` and seeds fixed IDs and timestamps (`DEMO_ANCHOR_TIME`) through `GateEngine`, `GuardEngine`, and `ChronicleService` (`EvidenceKind.SIMULATED`).
- **External Integration Lock:** `require_non_demo_mode` blocks live Flagsmith/Prometheus mutations and live Guard polling with `HTTP 403` while Demo Mode is active.

---

## 7. Frontend Architecture (`frontend/src/`)

- **Routing & Shell:** React Router 6 (`App.tsx`) wraps authenticated routes under `ProtectedRoute` and `AppShell` (`Sidebar`, `Header`, `DemoModeBanner`, `GuidedWalkthroughBar`, `DemoScenarioManagerModal`).
- **API Layer (`frontend/src/api/`):** Typed `apiClient` handling session cookies, `X-CSRF-Token` injection, and `ApiClientError` normalization.
- **State Isolation:** `DemoContext` increments `scenarioVersion` on scenario load/switch/reset/exit, keying `<Outlet>` so pages remount cleanly with zero stale state.
