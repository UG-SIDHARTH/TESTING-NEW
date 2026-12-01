"""Tests verifying the compiled C++ binding matches SciPy DOP853 orbital physics."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.integrate import solve_ivp

from app.cpp.binding import evaluate_field, is_cpp_extension_loaded, run_two_body_rk4

MU_EARTH = 3.986004418e14  # m^3 / s^2


def test_cpp_extension_builds_and_matches_scipy() -> None:
    assert is_cpp_extension_loaded() is True

    r0 = (7_000_000.0, 0.0, 0.0)
    v_circ = math.sqrt(MU_EARTH / r0[0])
    v0 = (0.0, v_circ, 0.0)
    dt = 10.0
    steps = 120  # 1200 seconds (~1/5 orbit)

    cpp_res = run_two_body_rk4(r0=r0, v0=v0, mu=MU_EARTH, dt=dt, steps=steps)
    assert cpp_res.backend == "cpp_extension"
    assert len(cpp_res.positions) == steps + 1
    assert cpp_res.energy_drift_rel < 1e-7

    def rhs(_t: float, y: np.ndarray) -> np.ndarray:
        r = float(np.linalg.norm(y[:3]))
        return np.concatenate([y[3:], -MU_EARTH / (r**3) * y[:3]])

    sol = solve_ivp(
        rhs,
        (0.0, dt * steps),
        np.array([*r0, *v0], dtype=float),
        method="DOP853",
        rtol=1e-11,
        atol=1e-12,
    )
    scipy_final_pos = sol.y[:3, -1]
    pos_err = float(np.linalg.norm(np.array(cpp_res.final_position) - scipy_final_pos))
    assert pos_err < 1.0  # < 1 meter over 1200s orbit (~8000 km travel)


def test_cpp_vector_field_and_validation() -> None:
    vecs, backend = evaluate_field([[1.0, 0.0, 0.0], [0.0, 2.0, 0.0]], strength=8.0)
    assert backend == "cpp_extension"
    assert math.isclose(vecs[0][0], 8.0, rel_tol=1e-9)
    assert math.isclose(vecs[1][1], 2.0, rel_tol=1e-9)  # 8 * 2 / 2^3 = 2

    with pytest.raises(ValueError):
        run_two_body_rk4(r0=(7e6, 0, 0), v0=(0, 7500, 0), mu=MU_EARTH, dt=-1.0, steps=10)
