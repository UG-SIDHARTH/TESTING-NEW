# Build context MUST be the monorepo root:
#   docker build -f services/sim/Dockerfile -t apollon-sim .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    g++ \
    cmake \
    ffmpeg \
    libcairo2-dev \
    libpango1.0-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY packages/schemas/py /workspace/packages/schemas/py
COPY services/sim/pyproject.toml services/sim/uv.lock /workspace/services/sim/

WORKDIR /workspace/services/sim
RUN uv sync --frozen --no-dev

COPY services/sim /workspace/services/sim
RUN .venv/bin/python setup.py build_ext --inplace && mkdir -p /workspace/services/sim/var/renders

CMD [".venv/bin/python", "-c", "from app.capabilities import probe_capabilities; from app.three_scenes.physics_models import run_simulation_pipeline; print('Capabilities:', probe_capabilities()); s, d = run_simulation_pipeline('two_body_orbit', {}); print('Verified sim ready:', s.sim_id, d.title)"]
