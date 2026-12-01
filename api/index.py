"""Vercel serverless entrypoint for the APOLLON brain backend.

The Vercel project root is the monorepo root. In the container deployment
(services/brain/Dockerfile), uvicorn runs from services/brain with the
dependencies installed by uv — including the editable path dependency
``apollon-schemas`` from packages/schemas/py. This shim reproduces that
import layout with sys.path entries computed from this file's location,
so it does not depend on the process working directory:

* ``services/brain``      -> makes the brain's ``app`` package importable
* ``packages/schemas/py`` -> makes ``apollon_schemas`` importable

services/sim needs no entry here: ``app.core.sim_loader`` grafts
``services/sim/app`` onto the brain ``app`` package's ``__path__`` at call
time, using paths resolved from its own file location (unchanged).
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

for _rel in ("packages/schemas/py", "services/brain"):
    _path = str(_ROOT / _rel)
    if _path not in sys.path:
        sys.path.insert(0, _path)

from app.main import create_app  # noqa: E402

app = create_app()
