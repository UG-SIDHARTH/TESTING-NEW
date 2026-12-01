"""Bridge from Brain to the optional compiled C++ module in services/sim."""

from __future__ import annotations

import math
from typing import Any

from app.core.sim_loader import ensure_sim_on_path
from app.organs.base import BaseOrganAdapter, OrganResult


def _load_cpp_binding():
    ensure_sim_on_path()
    from app.cpp.binding import is_cpp_extension_loaded, run_two_body_rk4

    return is_cpp_extension_loaded, run_two_body_rk4


class CppComputeAdapter(BaseOrganAdapter):
    """High-performance C++ compute organ with transparent SciPy fallback."""

    organ_name = "cpp"

    def is_live_configured(self) -> bool:
        try:
            is_loaded, _ = _load_cpp_binding()
            return bool(is_loaded())
        except Exception:
            return False

    async def execute(self, payload: dict[str, Any]) -> OrganResult:
        is_loaded, run_two_body_rk4 = _load_cpp_binding()
        r0_m = float(payload.get("r0_m", 7_000_000.0))
        mu = float(payload.get("mu_m3_s2", 3.986004418e14))
        dt = float(payload.get("dt", 10.0))
        steps = int(payload.get("steps", 60))
        v_circ = math.sqrt(mu / r0_m)

        out = run_two_body_rk4(
            r0=(r0_m, 0.0, 0.0),
            v0=(0.0, v_circ, 0.0),
            mu=mu,
            dt=dt,
            steps=steps,
        )
        return OrganResult(
            organ=self.organ_name,
            status="succeeded",
            is_mock=False,
            provider_label=f"live:{out.backend}",
            payload={
                "backend": out.backend,
                "cpp_extension_active": bool(is_loaded()),
                "final_radius_m": round(out.final_radius_m, 4),
                "final_speed_m_s": round(out.final_speed_m_s, 4),
                "energy_drift_rel": out.energy_drift_rel,
            },
            raw_text=f"r={out.final_radius_m:.2f} m, v={out.final_speed_m_s:.2f} m/s",
        )
