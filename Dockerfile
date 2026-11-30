# Stage 1: Build React SPA
FROM node:20-bookworm-slim AS frontend-builder

WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json /frontend/
RUN npm ci

COPY frontend/ /frontend/
RUN npm run build

# Stage 2: RAMPART Backend + Static Frontend
FROM python:3.12-slim-bookworm

# Install required system tools (curl for healthchecks)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root application user and group
RUN groupadd -r rampart --gid 1000 && \
    useradd -r -g rampart --uid 1000 --home-dir /app --shell /bin/bash rampart

WORKDIR /app

# Upgrade pip and install Python dependencies
RUN pip install --no-cache-dir --upgrade pip setuptools wheel
COPY pyproject.toml /app/
RUN pip install --no-cache-dir .

# Copy application source, migrations, documentation, scripts, and built frontend
COPY src/ /app/src/
COPY app/ /app/app/
COPY alembic/ /app/alembic/
COPY alembic.ini /app/alembic.ini
COPY README.md /app/README.md
COPY JUDGE_WALKTHROUGH.md /app/JUDGE_WALKTHROUGH.md
COPY docs/ /app/docs/
COPY scripts/entrypoint.sh /app/scripts/entrypoint.sh
COPY scripts/bootstrap_judge_admin.py /app/scripts/bootstrap_judge_admin.py
COPY scripts/bootstrap_demo_user.py /app/scripts/bootstrap_demo_user.py
COPY --from=frontend-builder /frontend/dist /app/frontend/dist

# Set environment variables
ENV PYTHONPATH="/app/src:/app" \
    PYTHONUNBUFFERED=1 \
    PORT=8000

# Fix permissions for non-root user
RUN chown -R rampart:rampart /app && chmod +x /app/scripts/entrypoint.sh

USER rampart

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/api/v1/health || exit 1

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
