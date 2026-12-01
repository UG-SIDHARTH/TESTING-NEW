"""Shared path resolver allowing Brain to import simulation subpackages from services/sim."""

from __future__ import annotations

import sys
from pathlib import Path

_SIM_ROOT = Path(__file__).resolve().parents[3] / "sim"
_SIM_APP = _SIM_ROOT / "app"


def ensure_sim_on_path() -> None:
    """Expose services/sim subpackages under the shared `app` namespace."""
    sim_str = str(_SIM_ROOT)
    if sim_str not in sys.path:
        sys.path.append(sim_str)

    app_pkg = sys.modules.get("app")
    if app_pkg is not None and hasattr(app_pkg, "__path__"):
        sim_app_str = str(_SIM_APP)
        if sim_app_str not in app_pkg.__path__:
            app_pkg.__path__.append(sim_app_str)
