FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN pip install uv && uv sync --no-dev

ENV PATH="/app/.venv/bin:$PATH"

COPY agents/ ./agents/
COPY routers/ ./routers/
COPY storage/ ./storage/
COPY frontend/ ./frontend/
COPY scripts/ ./scripts/
COPY config.py main.py ./

ENV DATA_DIR=/app/data
