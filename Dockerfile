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
COPY docs/ ./docs/
COPY scripts/ ./scripts/
COPY .env.example ./.env

# Seed deterministic demo dataset (optional sample data for immediate evaluation)
RUN python -m tonoplast.data_generator.generate_all --output-dir data/raw --extra-asns 480

EXPOSE 8501 8000

HEALTHCHECK --interval=20s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

ENTRYPOINT ["python", "scripts/entrypoint.py"]
