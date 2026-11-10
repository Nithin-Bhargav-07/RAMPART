# RAMPART Backend Dockerfile
FROM python:3.12-slim-bookworm

# Install required system tools (curl for healthchecks)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root application user and group
RUN groupadd -r rampart --gid 1000 && \
    useradd -r -g rampart --uid 1000 --home-dir /app --shell /bin/bash rampart

WORKDIR /app

# Upgrade pip and install wheel build tools
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# Install dependencies from pyproject.toml
COPY pyproject.toml /app/
RUN pip install --no-cache-dir .

# Copy application source, migrations, configuration, and entrypoint
COPY src/ /app/src/
COPY app/ /app/app/
COPY alembic/ /app/alembic/
COPY alembic.ini /app/alembic.ini
COPY scripts/entrypoint.sh /app/scripts/entrypoint.sh

# Set environment variables
ENV PYTHONPATH="/app/src:/app" \
    PYTHONUNBUFFERED=1 \
    PORT=8000

# Fix permissions for non-root user
RUN chown -R rampart:rampart /app && chmod +x /app/scripts/entrypoint.sh

USER rampart

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

ENTRYPOINT ["/app/scripts/entrypoint.sh"]

