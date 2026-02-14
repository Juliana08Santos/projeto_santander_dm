# ============================================================================
# Dockerfile - Pipeline Worker
# ============================================================================
#
# Este Dockerfile cria a imagem do worker que será escalado horizontalmente.
#
# Build:
#   docker build -t santander/pipeline-worker:latest .
#
# Run (standalone):
#   docker run -p 8000:8000 santander/pipeline-worker:latest
#
# Autor: Equipe Santander Data Engineering
# Data: 2026-02-13
# ============================================================================

FROM python:3.11-slim

# Metadata
LABEL maintainer="Equipe Santander Data Engineering"
LABEL version="1.0.0"
LABEL description="Pipeline worker for Santander Data Engineering Challenge"

# Environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    WORKER_PORT=8000

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements first (better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY config.py ./
COPY utils.py ./

# Create non-root user for security
RUN useradd -m -u 1000 worker && \
    chown -R worker:worker /app

USER worker

# Health check endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:${WORKER_PORT}/health || exit 1

# Expose port
EXPOSE ${WORKER_PORT}

# Start worker
CMD ["python", "-m", "uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
