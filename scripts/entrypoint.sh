#!/bin/sh
set -e

echo "[entrypoint] Starting RAMPART container initialization..."

# Run database migrations
echo "[entrypoint] Applying database migrations via Alembic..."
alembic upgrade head
echo "[entrypoint] Database migrations applied successfully."

# Start Uvicorn ASGI server
echo "[entrypoint] Starting Uvicorn ASGI application on 0.0.0.0:8000..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'

