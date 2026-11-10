# RAMPART

**Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments**

RAMPART is an independent safety, verification, and governance layer around feature-flag and experimentation platforms (primarily [Flagsmith](https://flagsmith.com/)).

RAMPART does **not** evaluate flags in place of Flagsmith. Instead, it validates proposed rollout configurations before deployment (**Gate**), assesses runtime telemetry risk deterministically (**Guard**), and preserves a tamper-evident audit timeline (**Chronicle**).

---

## Architecture Overview

```
Flagsmith Management API (Read-Only)
               │
               ▼
   [Flagsmith Adapter & Normalizer]
               │
       Trusted Configuration
               │
               ▼
     [RAMPART Gate Engine] ◄── [Prometheus Readiness]
    (Pre-Rollout Validation)
               │
          Approved Rollout
               │
               ▼
     [RAMPART Guard Engine] ◄── [Prometheus Telemetry]
     (Risk Assessment & State)
               │
      Advisory Recommendations
               │
               ▼
   [RAMPART Chronicle Engine]
(Tamper-Evident Event Timeline)
```

- **Gate (Pre-Rollout Validation):** Validates rollout configurations, checks telemetry readiness, and simulates 6 deterministic failure scenarios prior to deployment.
- **Guard (Risk Assessment Engine):** Ingests normalized metric observations (traffic, error rate, p95 latency) and applies policy rules with stateful breach/recovery hysteresis.
- **Chronicle (Evidence Store):** Append-only audit store with SHA-256 cryptographic hash chaining linking decisions to observation windows and policy versions.
- **Flagsmith Management API Adapter:** Read-only adapter for project/environment discovery and configuration fingerprinting.
- **Prometheus Adapter:** SSRF-protected telemetry client providing PromQL escaping and histogram bucket suitability inspection.

---

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose (optional, for containerized PostgreSQL)

### Local Development

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd RAMPART
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   ```

3. **Install dependencies:**
   ```bash
   pip install -e ".[dev]"
   ```

4. **Start PostgreSQL (via Docker):**
   ```bash
   docker compose up -d postgres
   ```

5. **Apply database migrations:**
   ```bash
   alembic upgrade head
   ```

6. **Start the FastAPI application:**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   API interactive documentation is available at `http://localhost:8000/docs`.

### Running with Docker Compose

To run the complete stack (PostgreSQL + RAMPART Backend):

```bash
docker compose up -d --build
```

Access the health check at `http://localhost:8000/api/v1/health`.

---

## Running Tests

Run the full automated test suite with pytest:

```bash
pytest tests/ -v
```

To run PostgreSQL integration tests against a live database:

```bash
TEST_DATABASE_URL="postgresql://rampart:rampart_secret@localhost:5432/rampart" pytest tests/test_postgres_integration.py -v
```

---

## Engineering Standards

Implementation rules, security boundaries, and architectural guidelines are codified in the project skill:
[`.agent/skills/rampart-engineering/SKILL.md`](.agent/skills/rampart-engineering/SKILL.md).
