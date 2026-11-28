# ── InsightIQ FastAPI Backend — Dockerfile ───────────────────────────────────
# Slim Python 3.11 image; avoids heavy build tools.
# Render injects the $PORT env var automatically at runtime.

FROM python:3.11-slim

# System deps needed by some Python packages (pandas, numpy, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        libffi-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first (layer-cached unless requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# Copy the full source (core/, backend/, app/ etc.)
COPY . .

# Create data directory for SQLite fallback (non-cloud environment)
RUN mkdir -p data/storage data/uploads

# Render sets $PORT at runtime; default to 8000 for local docker run
ENV PORT=8000

# Use shell form so $PORT is expanded at runtime
CMD uvicorn backend.main:app --host 0.0.0.0 --port $PORT
