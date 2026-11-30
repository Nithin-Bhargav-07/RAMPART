#!/bin/sh
set -e

echo "[entrypoint] Starting RAMPART container initialization..."

# Run database migrations
echo "[entrypoint] Applying database migrations via Alembic..."
alembic upgrade head
echo "[entrypoint] Database migrations applied successfully."

# Idempotent judge admin bootstrap (creates account only if absent)
if [ -n "${JUDGE_ADMIN_USERNAME:-}" ] && [ -n "${JUDGE_ADMIN_PASSWORD:-}" ]; then
  echo "[entrypoint] Ensuring judge administrator account exists..."
  python /app/scripts/bootstrap_judge_admin.py
fi

# Idempotent dedicated public demo account bootstrap (creates account only if absent)
if [ -n "${DEMO_USER_USERNAME:-}" ] && [ -n "${DEMO_USER_PASSWORD:-}" ]; then
  echo "[entrypoint] Ensuring dedicated public demo account exists..."
  python /app/scripts/bootstrap_demo_user.py
fi

# Start Uvicorn ASGI server bound to injected PORT (Render / Railway / Docker)
LISTEN_PORT="${PORT:-8000}"
echo "[entrypoint] Starting Uvicorn ASGI application on 0.0.0.0:${LISTEN_PORT}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${LISTEN_PORT}" --proxy-headers --forwarded-allow-ips='*'
