# Production Dockerfile for Tonoplast Community (UI + REST API + DuckDB)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    TONOPLAST_DB_PATH=/app/data/tonoplast_db.duckdb \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_HEADLESS=true

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install --no-cache-dir --no-deps -e .
COPY assets/ ./assets/
COPY .streamlit/ ./.streamlit/
COPY docs/ ./docs/
COPY scripts/ ./scripts/
COPY .env.example ./.env

# Create non-root runtime user and ensure writable /app/data/raw without baking synthetic demo data;
# entrypoint.py seeds demo rows on boot only when TONOPLAST_DEMO_MODE=true and data/raw is empty.
RUN useradd --create-home --shell /bin/bash tonoplast \
    && mkdir -p /app/data/raw \
    && chown -R tonoplast:tonoplast /app

USER tonoplast

EXPOSE 8501 8000

HEALTHCHECK --interval=20s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

ENTRYPOINT ["python", "scripts/entrypoint.py"]
