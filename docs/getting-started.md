# Getting Started

This guide covers setting up, running, and testing RAMPART locally.

---

## 1. Prerequisites

- **Python:** `3.10` or higher (project verified on Python 3.12)
- **Node.js & npm:** Node.js `20+` (used for Vite and `node --experimental-strip-types --test`)
- **Docker & Docker Compose** (optional, for containerized PostgreSQL 16 or full backend stack)

---

## 2. Repository Setup

```bash
git clone https://github.com/Nithin-Bhargav-07/RAMPART.git
cd RAMPART
cp .env.example .env
```

---

## 3. Environment Configuration

Key settings in `.env` (see [`.env.example`](../.env.example) and [`app/config.py`](../app/config.py)):

| Variable | Default | Notes |
| :--- | :--- | :--- |
| `ENVIRONMENT` | `development` | `development`, `staging`, `production`, or `test` |
| `OPERATING_MODE` | `OPERATIONAL` | `OPERATIONAL`, `DEMO`, or `TEST` |
| `DATABASE_URL` | `postgresql://rampart:rampart_secret@localhost:5432/rampart` | Operational DB URL (or `sqlite:///./rampart.db` for local SQLite) |
| `DEMO_DATABASE_URL` | `sqlite:///./rampart_demo.db` | Isolated database used exclusively by Demo Mode |
| `SECRET_KEY` | *(dev default, >=32 chars)* | Must be replaced with a strong random secret in production |
| `FLAGSMITH_ALLOW_INSECURE_HTTP` | `false` | Set `true` only for local `http://` Flagsmith testing |
| `FLAGSMITH_ALLOW_PRIVATE_IPS` | `false` | Set `true` only for local/private-network Flagsmith |
| `PROMETHEUS_ALLOW_INSECURE_HTTP` | `false` | Set `true` only for local `http://` Prometheus testing |
| `PROMETHEUS_ALLOW_PRIVATE_IPS` | `false` | Set `true` only for local/private-network Prometheus (e.g., `http://localhost:9090`) |
| `MONITORING_WORKER_ENABLED` | `false` | Enables background Guard polling worker |

---

## 4. Backend Installation, Migrations & Startup

1. **Install Python package and test dependencies:**
   ```bash
   pip install -e ".[test]"
   ```
2. **Start PostgreSQL (if using PostgreSQL via Docker):**
   ```bash
   docker compose up -d postgres
   ```
   *(If using local SQLite instead, set `DATABASE_URL=sqlite:///./rampart.db` in `.env`.)*
3. **Run Alembic database migrations:**
   ```bash
   alembic upgrade head
   ```
4. **Start the FastAPI server:**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   - Health probe: `http://localhost:8000/api/v1/health`
   - Readiness probe: `http://localhost:8000/api/v1/ready`
   - OpenAPI docs: `http://localhost:8000/api/v1/docs`

---

## 5. Frontend Installation & Startup

```bash
npm --prefix frontend install
npm --prefix frontend run dev -- --host
```

Open `http://localhost:5173` in your browser.

On first launch against an empty database, navigate to `/setup` to create the initial `ADMIN` account, then sign in at `/login`.

---

## 6. Running Tests

### Backend Tests (`pytest`)
```bash
pytest tests/ -v
```

Targeted suites:
```bash
pytest tests/test_demo_mode_scenarios.py -v
pytest tests/test_provenance_and_operating_modes.py -v
```

PostgreSQL integration tests (requires running PostgreSQL with an isolated `rampart_test` database):
```bash
TEST_DATABASE_URL="postgresql://rampart:rampart_secret@localhost:5432/rampart_test" pytest tests/test_postgres_integration.py -v
```

### Frontend Tests & Production Build
```bash
npm --prefix frontend test -- --run
npm --prefix frontend run build
```

---

## 7. Common Setup Problems

- **"The Prometheus URL is not permitted by security policy" / SSRF error on `http://localhost:9090`:**
  Set `PROMETHEUS_ALLOW_INSECURE_HTTP=true` and `PROMETHEUS_ALLOW_PRIVATE_IPS=true` in `.env` for local development, then restart the backend.
- **Database connection failed at `/api/v1/ready`:**
  Verify PostgreSQL is running (`docker compose ps`) or `DATABASE_URL` in `.env` points to your intended SQLite/PostgreSQL database, and run `alembic upgrade head`.
- **403 CSRF error on API requests:**
  Ensure you are accessing the frontend through `http://localhost:5173` (listed in `CORS_ORIGINS`) so session cookies and `X-CSRF-Token` headers are sent.
- **Automated tests raise `RuntimeError` about `rampart.db`:**
  Tests with `ENVIRONMENT=test` or `OPERATING_MODE=TEST` are blocked by `app/database.py` from connecting to `rampart.db`; use `sqlite:///:memory:` or a dedicated test database.

---

## 8. Free Cloud Deployment (Render Free + Neon Free)

RAMPART's multi-stage [`Dockerfile`](../Dockerfile) builds the React SPA and serves both frontend and backend from a single origin behind Render's HTTPS proxy.

1. **Neon Free PostgreSQL:** Create one Neon project with two separate databases (`rampart` for `DATABASE_URL` and `rampart_demo` for `DEMO_DATABASE_URL`, both with `?sslmode=require`).
2. **Render Free Web Service:** Connect GitHub (`https://github.com/Nithin-Bhargav-07/RAMPART`, branch `main`), choose **Docker**, set Health Check Path to `/api/v1/health`, and configure environment variables:
   - `ENVIRONMENT=production`, `OPERATING_MODE=OPERATIONAL`
   - `DATABASE_URL`, `DEMO_DATABASE_URL`
   - `SECRET_KEY`, `FLAGSMITH_ENCRYPTION_KEY`
   - `COOKIE_SECURE=true`, `COOKIE_SAMESITE=lax`, `CORS_ORIGINS=["https://<your-service>.onrender.com"]`
   - `ALLOW_PUBLIC_REGISTRATION=false`, `MONITORING_WORKER_ENABLED=false`
   - `JUDGE_ADMIN_USERNAME`, `JUDGE_ADMIN_PASSWORD`
3. **Judge Account Bootstrap & Password Rotation:**
   - On startup, [`scripts/entrypoint.sh`](../scripts/entrypoint.sh) runs `alembic upgrade head` and `python /app/scripts/bootstrap_judge_admin.py` (which creates the judge `ADMIN` account only if absent and never resets passwords or revokes sessions on restarts).
   - To rotate the judge password explicitly, update `JUDGE_ADMIN_PASSWORD` in Render and run:
     ```bash
     python /app/scripts/bootstrap_judge_admin.py --rotate-password
     ```
     This updates the Argon2id hash and revokes all active sessions for that account.
