"""Validated Python binding wrapper over the optional C++ kernel with SciPy fallback."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.integrate import solve_ivp

try:
    from . import apollon_cpp as _cpp_ext  # type: ignore[attr-defined]
except ImportError:
    _cpp_ext = None


@dataclass(frozen=True)
class OrbitalPropagationResult:
    positions: list[list[float]]
    final_position: list[float]
    final_velocity: list[float]
    final_radius_m: float
    final_speed_m_s: float
    specific_energy_j_kg: float
    energy_drift_rel: float
    backend: str


def is_cpp_extension_loaded() -> bool:
    """Return True when the compiled C++ pybind11 module is active."""
    return _cpp_ext is not None


def run_two_body_rk4(
    *,
    r0: tuple[float, float, float],
    v0: tuple[float, float, float],
    mu: float,
    dt: float,
    steps: int,
) -> OrbitalPropagationResult:
    """Propagate a two-body orbit in C++ (or SciPy fallback if uncompiled)."""
    if steps <= 0 or steps > 500_000:
        raise ValueError("steps must be between 1 and 500000")
    if dt <= 0 or not math.isfinite(dt) or mu <= 0 or not math.isfinite(mu):
        raise ValueError("dt and mu must be positive finite numbers")

    if _cpp_ext is not None:
        raw: dict[str, Any] = _cpp_ext.propagate_two_body_rk4(
            float(r0[0]),
            float(r0[1]),
            float(r0[2]),
            float(v0[0]),
            float(v0[1]),
            float(v0[2]),
            float(mu),
            float(dt),
            int(steps),
        )
        return OrbitalPropagationResult(
            positions=raw["positions"],
            final_position=raw["final_position"],
            final_velocity=raw["final_velocity"],
            final_radius_m=float(raw["final_radius_m"]),
            final_speed_m_s=float(raw["final_speed_m_s"]),
            specific_energy_j_kg=float(raw["specific_energy_j_kg"]),
            energy_drift_rel=float(raw["energy_drift_rel"]),
            backend="cpp_extension",
        )

    # SciPy DOP853 fallback if compiled extension is absent on a host.
    def rhs(_t: float, y: np.ndarray) -> np.ndarray:
        r = float(np.linalg.norm(y[:3]))
        acc = -mu / (r**3) * y[:3]
        return np.concatenate([y[3:], acc])

    t_eval = np.linspace(0.0, dt * steps, steps + 1)
    y0 = np.array([*r0, *v0], dtype=float)
    sol = solve_ivp(
        rhs, (0.0, dt * steps), y0, method="DOP853", t_eval=t_eval, rtol=1e-10, atol=1e-12
    )
    if not sol.success:
        raise RuntimeError(f"SciPy fallback integration failed: {sol.message}")

    positions = sol.y[:3, :].T.tolist()
    final_pos = sol.y[:3, -1].tolist()
    final_vel = sol.y[3:, -1].tolist()
    r_fin = float(np.linalg.norm(final_pos))
    v_fin = float(np.linalg.norm(final_vel))
    e0 = 0.5 * float(np.dot(v0, v0)) - mu / float(np.linalg.norm(r0))
    ef = 0.5 * (v_fin**2) - mu / r_fin
    drift = abs(ef - e0) / abs(e0) if abs(e0) > 1e-12 else 0.0
    return OrbitalPropagationResult(
        positions=positions,
        final_position=final_pos,
        final_velocity=final_vel,
        final_radius_m=r_fin,
        final_speed_m_s=v_fin,
        specific_energy_j_kg=ef,
        energy_drift_rel=drift,
        backend="scipy_fallback",
    )


def evaluate_field(points: list[list[float]], strength: float) -> tuple[list[list[float]], str]:
    """Evaluate a 3D inverse-square vector field via C++ or NumPy fallback."""
    if _cpp_ext is not None:
        return _cpp_ext.evaluate_inverse_square_field(points, float(strength)), "cpp_extension"

    out: list[list[float]] = []
    for x, y, z in points:
        r2 = x * x + y * y + z * z
        r = math.sqrt(r2)
        if r < 1e-9:
            out.append([0.0, 0.0, 0.0])
        else:
            factor = strength / (r2 * r)
            out.append([factor * x, factor * y, factor * z])
    return out, "python_fallback"
