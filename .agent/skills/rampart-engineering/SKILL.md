---
name: rampart-engineering
description: >-
  Engineering guidelines, architecture boundaries, safety rules, and workflows
  for the RAMPART project. Use when designing, implementing, verifying, or
  integrating RAMPART backend components, frontend applications, Flagsmith SDK
  integrations, Guard policies, Gate validation, or Chronicle persistence.
---

# RAMPART Engineering Skill

Engineering standards, architecture boundaries, and implementation rules for RAMPART (Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments).

---

## 1. Project Identity

RAMPART is an **independent safety, verification, and governance layer** around feature-flag and experimentation platforms (primarily Flagsmith).

- **Flagsmith's Role:** Feature flagging, identity evaluation, remote targeting, segment assignment, and flag management.
- **RAMPART's Role:** Validating rollout configurations before deployment (Gate), assessing runtime telemetry risk deterministically (Guard), and maintaining an immutable, tamper-evident audit timeline (Chronicle).
- RAMPART does **not** replace Flagsmith's flag evaluation engine. It wraps remote SDK calls, extracts normalized metadata, enforces safety constraints, and provides explainable risk recommendations to human operators.

---

## 2. Architecture Boundaries & Repository Map

All backend code lives under `src/rampart/`. Always inspect the actual source code before designing interfaces or making changes.

### A. Core Wrapper & Instrumentation
- **Evaluation Snapshot (`src/rampart/snapshot.py`):**
  - `EvaluationSnapshot`: Frozen dataclass representing an evaluated flag state (`feature_name`, `state`, `variant`, `enabled`, `is_default`, `experiment_id`, `evaluation_source`).
  - `VariantState`: Strict 4-state enum (`CONTROL`, `TREATMENT`, `NOT_REPORTED`, `DISABLED`). `variant=None` must **never** be classified as `CONTROL`.
  - `classify_flag(flag, allowed_variants)`: Pure classification logic.
- **SDK Wrapper (`src/rampart/wrapper.py`):**
  - `evaluate(client, feature_name, identity, traits, allowed_variants)`: Safe wrapper around `flagsmith.Flagsmith.get_identity_flags()`. Always sets `transient=True` to prevent persisting transient identities on Flagsmith. Suppresses identity traits from snapshots.
  - `EvaluationCollector`: Thread-safe, request-scoped collector for concurrent ASGI requests and sync endpoints.
  - `clear_evaluations()`, `get_current_evaluations()`, `get_current_collector()`.
- **ASGI Middleware (`src/rampart/middleware.py`):**
  - `RampartMiddleware(app, metrics=None)`: ASGI middleware isolating request evaluation contexts, capturing HTTP outcomes, and recording request duration.
  - `get_request_evaluations(scope_or_request)`: Retrieves snapshots accumulated during an HTTP request.
- **Prometheus Metrics (`src/rampart/metrics.py`):**
  - `RampartMetrics(config, registry)`: Bounded Prometheus counters and histograms.
  - Bounded labels: `feature`, `state`, `variant`. Enforces strict cardinality limits (`max_features`, `max_variants_per_feature`).
  - Metrics: `rampart_feature_evaluations_total`, `rampart_http_requests_total`, `rampart_http_request_duration_seconds`.
- **Exceptions (`src/rampart/exceptions.py`):**
  - `RampartError`, `RampartEvaluationError`, `RampartFeatureNotFoundError`, `SanitizedSDKError`.
  - Raw SDK exception messages are stripped of PII/credentials and chained via `SanitizedSDKError`.

### B. Guard — Risk Assessment Engine (`src/rampart/guard/`)
Deterministic, explainable risk assessment engine consuming normalized metric observations.
- **`models.py`:** `GuardStatus` (`HEALTHY`, `AT_RISK`, `CRITICAL`, `INSUFFICIENT_EVIDENCE`), `EvidenceQuality` (`SUFFICIENT`, `INSUFFICIENT`), `Recommendation` (`CONTINUE`, `INVESTIGATE`, `PAUSE_ROLLOUT`, `ROLLBACK_RECOMMENDED`), `RiskSeverity` (`NONE`, `AT_RISK`, `CRITICAL`), `NormalizedObservation`, `MetricEvaluation`, `TriggeredRule`, `GuardAssessment`.
- **`policy.py`:** `GuardPolicy`, `EvidencePolicy` (sample minimums, window duration, staleness), `ErrorRatePolicy` (relative/absolute thresholds, hard caps, zero-control handling), `LatencyPolicy` (p95 relative/absolute thresholds, baseline floors).
- **`engine.py`:** `GuardEngine(policy)`. `evaluate(observation, state) -> tuple[GuardAssessment, GuardState]`.
- **`state.py`:** `GuardState` tracking consecutive breaches, recovery hysteresis, and recommendation cooldowns across evaluation windows.

### C. Gate — Pre-Rollout Validation Engine (`src/rampart/gate/`)
Pre-deployment verification preventing unsafe rollout configurations from reaching production.
- **`models.py`:** `GateStatus` (`READY`, `WARNING`, `BLOCKED`), `ReadinessStatus` (`AVAILABLE`, `MISSING`, `STALE`, `UNVERIFIED`), `ScenarioId`, `RolloutConfig`, `VariantAllocation`, `ConfigValidationResult`, `MonitoringReadinessResult`, `ScenarioResult`, `GateAssessment`.
- **`validator.py`:** `validate_configuration(config, allowed_features, allowed_variants)`. Checks total allocation ($\le 100\%$), control/treatment distinctness, unique variants, Prometheus reserved label prevention, and traffic threshold feasibility.
- **`readiness.py`:** `validate_monitoring_readiness(config, verified_metrics, telemetry_verifier)`. Verifies required telemetry (`error_rate`, `latency_p95`) and variant attribution capability.
- **`scenarios.py`:** `execute_all_scenarios(config)`. Simulates 6 predefined deterministic failure scenarios through real `GuardEngine` using fresh `GuardState` instances: `NORMAL_ROLLOUT`, `ERROR_RATE_DEGRADATION`, `LATENCY_DEGRADATION`, `INSUFFICIENT_TRAFFIC`, `STALE_METRICS`, `MISSING_MONITORING`.
- **`engine.py`:** `GateEngine`. Coordinates static validation, monitoring readiness, and scenario simulations into an explainable `GateAssessment`.

### D. Chronicle — Evidence Store & Incident Timeline (`src/rampart/chronicle/`)
Tamper-evident audit trail preserving decision snapshots and lifecycle events.
- **`models.py`:** `ChronicleEvent` envelope, `EventType`, `EvidenceKind` (`PRODUCTION`, `SIMULATED`, `OPERATOR_RECORDED`, `SYSTEM_GENERATED`), `GuardEvidenceSnapshot`, `GateEvidenceSnapshot`, `MetricObservationSnapshot`.
- **`security.py`:** `validate_and_sanitize_payload(payload)`. Recursive deep sanitization boundary rejecting prohibited keys and sensitive patterns (emails, tokens, URLs, passwords).
- **`hashing.py`:** `to_canonical_json_bytes()`, `calculate_payload_hash()`, `calculate_event_hash()`. Deterministic canonical JSON and SHA-256 hash chaining.
- **`schema.py`:** SQLAlchemy 2.x `ChronicleEventRecord` model, composite indexes, and `init_db(engine)`.
- **`repository.py`:** `ChronicleRepository`. Strictly append-only persistence; no update/delete operations exist.
- **`verifier.py`:** `IntegrityVerifier`, `StreamIntegrityResult`. Detects modified payloads, broken hash links, and sequence gaps.
- **`service.py`:** `ChronicleService`. Explicit recording methods (`record_guard_assessment`, `record_gate_assessment`, `record_metric_observation`, `record_operator_action`, `record_rollout_event`, `record_incident_event`) and chronological timeline queries.

---

## 3. Flagsmith Integration Standards

1. **Pinned Dependency:** Flagsmith SDK is strictly pinned to `flagsmith==6.5.0` and `flagsmith-flag-engine==11.1.2`. Do not change these versions without explicit verification.
2. **Transient Evaluations:** When querying `get_identity_flags()`, always pass `transient=True` to prevent persisting identity identifiers and traits on the Flagsmith server.
3. **Data Minimization:** Never store raw identity strings, user emails, or trait dictionaries in `EvaluationSnapshot`, metrics, or Chronicle events.
4. **Endpoint & Schema Integrity:**
   - Never invent Flagsmith API endpoints, query parameters, or response payloads.
   - Ground any Flagsmith Management API integrations in official Flagsmith documentation or verified local schemas (`/api/v1/...`).
   - Support self-hosted Flagsmith environments by allowing configurable base URLs.

---

## 4. Guard Safety Rules (Deterministic Risk Engine)

1. **Policy Authority:** Risk evaluations must **only** be executed by `GuardEngine` using a validated `GuardPolicy`.
2. **No Frontend Score Calculation:** Never calculate risk scores, degradation percentages, or health states in frontend UI components. The frontend must consume `GuardAssessment` directly.
3. **Evidence Precedence:**
   - If sample counts are below minimums (`min_control_samples`, `min_treatment_samples`), window duration is insufficient, or telemetry is stale, Guard status **must** be `INSUFFICIENT_EVIDENCE`.
   - Insufficient evidence must **never** be masked or presented as `HEALTHY`.
4. **Severity vs. Status:**
   - `RiskSeverity` (`NONE`, `AT_RISK`, `CRITICAL`) measures raw metric degradation.
   - `GuardStatus` incorporates stateful hysteresis (`consecutive_breaches_required`, `consecutive_recoveries_required`). A single critical breach transitions status to `AT_RISK` until sustained.
5. **No Causal Root-Cause Claims:** RAMPART reports metric degradation correlations; never generate or display speculative causal root causes without verified diagnostic data.
6. **Recommendations Are Advisory:** `Recommendation` (`CONTINUE`, `INVESTIGATE`, `PAUSE_ROLLOUT`, `ROLLBACK_RECOMMENDED`) is advisory. RAMPART never executes mutations or rollbacks automatically.

---

## 5. Gate Pre-Rollout Validation Rules

1. **Pre-Deployment Barrier:** Gate checks proposed rollout configurations **before** flags are enabled or traffic percentages are shifted.
2. **Configuration Integrity:**
   - Total variant allocations must not exceed 100.0%.
   - Control variant must never be listed in `treatment_variants`.
   - Treatment variants must be unique and non-empty.
   - Prometheus reserved label names (`job`, `instance`, `le`, `quantile`, `__*`) are strictly forbidden as variant names.
3. **Simulation vs. Production:**
   - Pre-rollout scenario simulations (`ScenarioResult`) are synthetic tests of policy behavior.
   - Scenario results must be explicitly marked as `is_simulated_evidence=True` and `EvidenceKind.SIMULATED`.
   - Never present simulated scenario outcomes as real production telemetry predictions.

---

## 6. Chronicle Evidence & Timeline Rules

1. **Complete Traceability:** Every Guard decision must be traceable to the exact observation window, sample counts, policy version, and triggered rules that produced it.
2. **Provenance Separation:** Every event envelope requires an explicit `EvidenceKind`:
   - `PRODUCTION`: Real runtime telemetry and live Guard assessments.
   - `SIMULATED`: Gate pre-rollout scenario executions.
   - `OPERATOR_RECORDED`: Human approvals, reviews, and manual overrides.
   - `SYSTEM_GENERATED`: Rollout lifecycle transitions and incident states.
3. **Tamper-Evident, Not "Immutable":** Use the term **tamper-evident**. Cryptographic hash chains (`payload_hash`, `previous_event_hash`, `event_hash`) detect tampering, modified payloads, and sequence gaps, but cannot stop a privileged database administrator with direct SQL access from dropping or rewriting tables.
4. **No Unverified Integrity Claims:** Never report that a stream's integrity is valid without executing `IntegrityVerifier.verify_stream()`.
5. **Strictly Append-Only:** The repository interface provides no `update` or `delete` methods. Corrections are recorded as new events referencing the original event.

---

## 7. Frontend Architecture & Design Direction

When implementing the RAMPART web interface, adhere to the approved product design system:

### Visual Language & Surfaces
- **Brand Palette:**
  - **Main Accent:** Deep Teal (`#0D5C63` / `#148A96`), replacing legacy orange.
  - **Supporting Accent:** Restrained Electric Blue (`#2E86DE` / `#38B6FF`).
  - **Status Accents:** Emerald Green (Healthy/Ready), Amber (Warning/At Risk), Crimson (Critical/Blocked), Slate/Indigo (Insufficient Evidence).
- **Backgrounds & Surfaces:**
  - Alternating light/dark sections for public marketing/editorial pages.
  - Warm ivory, pure white, and deep slate (`#0F172A`, `#1E293B`) surfaces.
  - Authenticated application: Dark frosted navigation shell (`backdrop-blur`) with high-contrast, highly readable workspace content.
  - Support seamless light and dark mode switching.

### User Experience & Information Architecture
- **Interactive Demonstrator:** Public hero section featuring an interactive Gate → Guard → Chronicle walkthrough.
- **Decision-Oriented UI:** Replace generic statistic-card grids with decision-oriented command centers (Gate readiness cards, Guard risk timelines, Chronicle audit inspector).
- **Explainability First:** When displaying an `AT_RISK` or `BLOCKED` status, always surface the exact `TriggeredRule` or `ValidationIssue` explaining *why*.

---

## 8. Frontend/Backend Integration Protocol

1. **Model Synchronization:** Always inspect backend Pydantic models (`src/rampart/guard/models.py`, `src/rampart/gate/models.py`, `src/rampart/chronicle/models.py`) before writing TypeScript types or API clients.
2. **Contract First:** Explicitly define REST/JSON contracts before building frontend data-fetching hooks.
3. **No Phantom Capabilities:** Never build UI toggles or endpoints for features that do not exist in the backend (e.g. automatic rollback or direct Flagsmith mutations).
4. **Dedicated Adapter Layer:** All network calls must reside in dedicated API clients/adapters with strict response schema parsing.
5. **Fixtures & Demos:** Clearly label mock or demonstration data fixtures (`[DEMO_FIXTURE]`) when operating in disconnected or testing modes.

---

## 9. Security & Data Minimization Guardrails

1. **Credential Boundary:**
   - Server-side Flagsmith environment keys, database connection strings, and master API tokens must **never** be exposed to frontend code or client bundles.
2. **PII and Identifier Suppression:**
   - Never log or store email addresses, user IDs, trait dictionaries, or sensitive query parameters.
   - PII patterns are rejected by `RolloutConfig`, `NormalizedObservation`, and Chronicle's `security.py`.
3. **Sanitized Error Messaging:**
   - Backend errors returned to clients must omit raw database connection strings, SQL queries, and raw SDK stack traces.
   - Chained SDK exceptions must use `SanitizedSDKError`.
4. **Backend Authorization:** Enforce role checks and authorization on backend API handlers; never rely on UI-only visibility flags for access control.

---

## 10. Engineering Workflow

Follow this strict cycle for any code change:

```
Inspect → Implement → Test → Fix → Report
```

### Before Implementation:
1. **Inspect:** Read relevant existing files and test suites. Ground decisions in actual code, not memory or assumptions.
2. **Plan:** Clearly define the changes and identify potential integration risks.

### During Implementation:
1. Preserve existing comments, docstrings, and architectural decoupling.
2. Do not introduce unrequested external infrastructure (Kafka, Redis, ClickHouse, AI agents).

### After Implementation:
1. **Run Tests:** Execute pytest with `/Applications/anaconda/anaconda3/bin/python -m pytest tests/`.
2. **Verify Regressions:** Ensure all previously existing tests continue to pass.
3. **Report:** Succinctly summarize files changed, test results, concrete examples, and any remaining limitations.
4. **No Stray Docs:** Do not generate markdown reports or documentation files in the repository unless explicitly requested by the user.

---

## 11. Implemented Capabilities vs. Pending Integrations

| Subsystem | Implemented Status | Concrete Location | Pending Work / Scope Boundaries |
| :--- | :--- | :--- | :--- |
| **Flagsmith Wrapper** | **Complete** | `src/rampart/wrapper.py`, `snapshot.py` | Remote evaluation only; local evaluation engine not wrapped. |
| **Middleware & Metrics** | **Complete** | `src/rampart/middleware.py`, `metrics.py` | ASGI request isolation complete; standalone HTTP server routes pending. |
| **Guard Risk Engine** | **Complete** | `src/rampart/guard/` | Pure evaluation engine complete; Prometheus query scraper pending. |
| **Gate Engine** | **Complete** | `src/rampart/gate/` | Pre-rollout validation & scenario runner complete; remote flag toggling out of scope. |
| **Chronicle** | **Complete** | `src/rampart/chronicle/` | Append-only store, hash chains, verification complete; cold tier retention pending. |
| **FastAPI REST API** | **Pending** | `src/` (not yet created) | HTTP routing layer exposing Gate, Guard, Chronicle endpoints. |
| **Web Frontend** | **Pending** | Workspace root (not yet created) | Landing page demonstrator, authenticated dashboard, and UI adapters. |

