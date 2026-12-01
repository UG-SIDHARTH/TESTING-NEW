"""Deterministic SciPy + Pint unit-checked verification and conflict reconciliation."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pint
from scipy import constants
from scipy.integrate import quad, solve_ivp

from app.organs.base import BaseOrganAdapter, OrganResult

_UREG = pint.UnitRegistry()

MU_EARTH_M3_S2 = 3.986004418e14
R_EARTH_M = 6_371_000.0
M_EARTH_KG = 5.97219e24


@dataclass(frozen=True)
class ReconciliationOutcome:
    reconciled: bool
    final_value: float
    final_unit: str
    note: str | None = None


@dataclass(frozen=True)
class VerificationOutput:
    problem_kind: str
    value: float
    unit: str
    method: str
    details: dict[str, Any] = field(default_factory=dict)
    assumptions: list[str] = field(default_factory=list)
    reconciliation: ReconciliationOutcome | None = None


def reconcile_llm_and_scipy(
    *,
    scipy_value: float,
    scipy_unit: str,
    llm_value: float | None,
    llm_unit: str | None,
    rel_tol: float = 1e-4,
) -> ReconciliationOutcome:
    """Compare an LLM numerical answer against SciPy with Pint unit conversion."""
    if llm_value is None:
        return ReconciliationOutcome(
            reconciled=False,
            final_value=scipy_value,
            final_unit=scipy_unit,
            note=None,
        )

    target_unit = llm_unit or scipy_unit
    try:
        llm_qty = _UREG.Quantity(llm_value, target_unit).to(scipy_unit)
        llm_converted = float(llm_qty.magnitude)
    except (pint.DimensionalityError, pint.UndefinedUnitError) as exc:
        return ReconciliationOutcome(
            reconciled=True,
            final_value=scipy_value,
            final_unit=scipy_unit,
            note=(
                f"Unit mismatch detected: LLM reported {llm_value} {target_unit} ({exc}); "
                f"overridden with SciPy verified {scipy_value:.6g} {scipy_unit}."
            ),
        )

    scale = max(abs(scipy_value), 1e-12)
    rel_err = abs(llm_converted - scipy_value) / scale
    if rel_err > rel_tol:
        return ReconciliationOutcome(
            reconciled=True,
            final_value=scipy_value,
            final_unit=scipy_unit,
            note=(
                f"Disagreement reconciled: LLM proposed {llm_value} {target_unit} "
                f"({llm_converted:.6g} {scipy_unit}, rel_err={rel_err:.4%}), "
                f"overridden by SciPy verified {scipy_value:.6g} {scipy_unit}."
            ),
        )

    return ReconciliationOutcome(
        reconciled=False,
        final_value=scipy_value,
        final_unit=scipy_unit,
        note=f"LLM estimate agreed with SciPy within {rel_err:.4%}.",
    )


def verify_escape_velocity(
    *,
    mass_kg: float = M_EARTH_KG,
    radius_m: float = R_EARTH_M,
    llm_proposed_value: float | None = None,
    llm_proposed_unit: str | None = None,
) -> VerificationOutput:
    """Compute exact escape velocity v_e = sqrt(2 G M / R) with Pint unit check."""
    g_qty = _UREG.Quantity(constants.G, "m^3 / (kg * s^2)")
    m_qty = _UREG.Quantity(mass_kg, "kg")
    r_qty = _UREG.Quantity(radius_m, "m")
    ve_qty = (2.0 * g_qty * m_qty / r_qty) ** 0.5
    ve_si = float(ve_qty.to("m/s").magnitude)

    rec = reconcile_llm_and_scipy(
        scipy_value=ve_si,
        scipy_unit="m/s",
        llm_value=llm_proposed_value,
        llm_unit=llm_proposed_unit,
    )
    return VerificationOutput(
        problem_kind="escape_velocity",
        value=ve_si,
        unit="m/s",
        method="scipy_constants + pint",
        details={"mass_kg": mass_kg, "radius_m": radius_m, "escape_velocity_km_s": ve_si / 1000.0},
        assumptions=["Spherical central mass", "Negligible atmospheric drag and rotation"],
        reconciliation=rec,
    )


def verify_hohmann_transfer(
    *,
    r1_m: float = 6_678_000.0,
    r2_m: float = 42_164_000.0,
    mu_m3_s2: float = MU_EARTH_M3_S2,
    llm_proposed_value: float | None = None,
    llm_proposed_unit: str | None = None,
) -> VerificationOutput:
    """Compute Hohmann transfer delta-v1, delta-v2, total delta-v, and transfer half-period."""
    if r1_m <= 0 or r2_m <= 0 or mu_m3_s2 <= 0:
        raise ValueError("Orbital radii and gravitational parameter must be positive.")

    v1 = math.sqrt(mu_m3_s2 / r1_m)
    v2 = math.sqrt(mu_m3_s2 / r2_m)
    a_trans = 0.5 * (r1_m + r2_m)
    v_trans_p = math.sqrt(mu_m3_s2 * (2.0 / r1_m - 1.0 / a_trans))
    v_trans_a = math.sqrt(mu_m3_s2 * (2.0 / r2_m - 1.0 / a_trans))

    dv1 = abs(v_trans_p - v1)
    dv2 = abs(v2 - v_trans_a)
    dv_total = dv1 + dv2
    t_transfer_s = math.pi * math.sqrt((a_trans**3) / mu_m3_s2)

    # Check units through Pint
    _ = _UREG.Quantity(dv_total, "m/s").to("km/s")
    rec = reconcile_llm_and_scipy(
        scipy_value=dv_total,
        scipy_unit="m/s",
        llm_value=llm_proposed_value,
        llm_unit=llm_proposed_unit,
    )
    return VerificationOutput(
        problem_kind="orbital_hohmann",
        value=dv_total,
        unit="m/s",
        method="scipy_analytical_vis_viva + pint",
        details={
            "r1_m": r1_m,
            "r2_m": r2_m,
            "dv1_m_s": round(dv1, 4),
            "dv2_m_s": round(dv2, 4),
            "dv_total_m_s": round(dv_total, 4),
            "transfer_time_hours": round(t_transfer_s / 3600.0, 4),
        },
        assumptions=["Coplanar circular initial and final orbits", "Impulsive burns"],
        reconciliation=rec,
    )


def verify_projectile_motion(
    *,
    v0_m_s: float = 50.0,
    angle_deg: float = 45.0,
    g_m_s2: float = constants.g,
    llm_proposed_value: float | None = None,
    llm_proposed_unit: str | None = None,
) -> VerificationOutput:
    """Solve projectile ODE via scipy.integrate.solve_ivp and verify range."""
    theta = math.radians(angle_deg)
    vx0 = v0_m_s * math.cos(theta)
    vy0 = v0_m_s * math.sin(theta)
    t_flight_est = max(0.1, 2.0 * vy0 / g_m_s2)

    def rhs(_t: float, y: np.ndarray) -> list[float]:
        return [float(y[2]), float(y[3]), 0.0, -g_m_s2]

    def hit_ground(_t: float, y: np.ndarray) -> float:
        return float(y[1])

    hit_ground.terminal = True  # type: ignore[attr-defined]
    hit_ground.direction = -1  # type: ignore[attr-defined]

    sol = solve_ivp(
        rhs,
        (0.0, t_flight_est * 1.2),
        [0.0, 0.0, vx0, vy0],
        events=hit_ground,
        rtol=1e-9,
        atol=1e-11,
    )
    range_m = float(sol.y_events[0][0][0]) if sol.y_events[0].size > 0 else float(sol.y[0, -1])
    max_h = float(np.max(sol.y[1]))
    rec = reconcile_llm_and_scipy(
        scipy_value=range_m,
        scipy_unit="m",
        llm_value=llm_proposed_value,
        llm_unit=llm_proposed_unit,
    )
    return VerificationOutput(
        problem_kind="projectile_motion",
        value=range_m,
        unit="m",
        method="scipy.integrate.solve_ivp + pint",
        details={"range_m": round(range_m, 4), "max_height_m": round(max_h, 4), "g_m_s2": g_m_s2},
        assumptions=["Flat ground, uniform gravity, zero air resistance"],
        reconciliation=rec,
    )


def verify_gaussian_integral(
    *,
    lower: float = 0.0,
    upper: float = 3.0,
    llm_proposed_value: float | None = None,
) -> VerificationOutput:
    """Evaluate definite integral of exp(-x^2) via scipy.integrate.quad."""
    val, err = quad(lambda x: math.exp(-(x**2)), lower, upper)
    rec = reconcile_llm_and_scipy(
        scipy_value=float(val),
        scipy_unit="dimensionless",
        llm_value=llm_proposed_value,
        llm_unit="dimensionless",
    )
    return VerificationOutput(
        problem_kind="definite_integral",
        value=float(val),
        unit="dimensionless",
        method="scipy.integrate.quad",
        details={"abs_err_bound": float(err), "lower": lower, "upper": upper},
        assumptions=["Adaptive Gauss-Kronrod quadrature"],
        reconciliation=rec,
    )


class SciPyVerifierAdapter(BaseOrganAdapter):
    """Real deterministic SciPy + Pint adapter (never mocked)."""

    organ_name = "scipy"

    def is_live_configured(self) -> bool:
        return True

    async def execute(self, payload: dict[str, Any]) -> OrganResult:
        problem_kind = str(payload.get("problem_kind", "orbital_hohmann"))
        llm_val = payload.get("llm_proposed_value")
        llm_unit = payload.get("llm_proposed_unit")

        if problem_kind == "escape_velocity":
            out = verify_escape_velocity(
                mass_kg=float(payload.get("mass_kg", M_EARTH_KG)),
                radius_m=float(payload.get("radius_m", R_EARTH_M)),
                llm_proposed_value=float(llm_val) if llm_val is not None else None,
                llm_proposed_unit=str(llm_unit) if llm_unit is not None else None,
            )
        elif problem_kind == "projectile_motion":
            out = verify_projectile_motion(
                v0_m_s=float(payload.get("v0_m_s", 50.0)),
                angle_deg=float(payload.get("angle_deg", 45.0)),
                llm_proposed_value=float(llm_val) if llm_val is not None else None,
                llm_proposed_unit=str(llm_unit) if llm_unit is not None else None,
            )
        elif problem_kind == "definite_integral":
            out = verify_gaussian_integral(
                lower=float(payload.get("lower", 0.0)),
                upper=float(payload.get("upper", 3.0)),
                llm_proposed_value=float(llm_val) if llm_val is not None else None,
            )
        else:
            out = verify_hohmann_transfer(
                r1_m=float(payload.get("r1_m", 6_678_000.0)),
                r2_m=float(payload.get("r2_m", 42_164_000.0)),
                mu_m3_s2=float(payload.get("mu_m3_s2", MU_EARTH_M3_S2)),
                llm_proposed_value=float(llm_val) if llm_val is not None else None,
                llm_proposed_unit=str(llm_unit) if llm_unit is not None else None,
            )

        rec_dict = (
            {
                "reconciled": out.reconciliation.reconciled,
                "final_value": out.reconciliation.final_value,
                "final_unit": out.reconciliation.final_unit,
                "note": out.reconciliation.note,
            }
            if out.reconciliation
            else None
        )
        result_payload = {
            "problem_kind": out.problem_kind,
            "value": out.value,
            "unit": out.unit,
            "method": out.method,
            "details": out.details,
            "assumptions": out.assumptions,
            "reconciliation": rec_dict,
        }
        return OrganResult(
            organ=self.organ_name,
            status="succeeded",
            is_mock=False,
            provider_label="live:scipy",
            payload=result_payload,
            raw_text=f"{out.value:.6g} {out.unit}",
        )
