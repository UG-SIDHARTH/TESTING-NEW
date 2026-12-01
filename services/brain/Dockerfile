# Build context MUST be the monorepo root:
#   docker build -f services/brain/Dockerfile -t apollon-brain .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_SYSTEM_PYTHON=1

WORKDIR /workspace

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY packages/schemas/py /workspace/packages/schemas/py
COPY services/brain/pyproject.toml services/brain/uv.lock /workspace/services/brain/

WORKDIR /workspace/services/brain
RUN uv sync --frozen --no-dev

COPY services/brain /workspace/services/brain
COPY services/sim/app /workspace/services/sim/app

RUN mkdir -p /workspace/services/brain/var/uploads /workspace/services/brain/var/sim_assets

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/api/v1/health/roundtrip || exit 1

CMD ["sh", "-c", ".venv/bin/alembic upgrade head && .venv/bin/uvicorn app.main:create_app --factory --host 0.0.0.0 --port ${PORT:-8000}"]
