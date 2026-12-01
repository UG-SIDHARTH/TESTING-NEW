"""Phase 5 tests: verify 3 simulations, parameter changes vs SciPy, and Manim MP4 rendering."""

from __future__ import annotations

import math
from pathlib import Path

from scipy import constants

from app.manim_worker.worker import render_manim_animation
from app.three_scenes.physics_models import run_simulation_pipeline


def test_projectile_parameter_change_matches_scipy() -> None:
    sim_low, _ = run_simulation_pipeline(
        "projectile_motion", {"v0": 30.0, "angle_deg": 45.0, "drag_coeff": 0.0}
    )
    sim_high, diag_high = run_simulation_pipeline(
        "projectile_motion", {"v0": 60.0, "angle_deg": 45.0, "drag_coeff": 0.0}
    )
    assert sim_low.scientific_status == "physically_validated"
    r_low = float(sim_low.computed_metrics["range_m"])
    r_high = float(sim_high.computed_metrics["range_m"])

    expected_low = (30.0**2) / constants.g
    expected_high = (60.0**2) / constants.g
    assert math.isclose(r_low, expected_low, rel_tol=1e-3)
    assert math.isclose(r_high, expected_high, rel_tol=1e-3)
    assert math.isclose(r_high / r_low, 4.0, rel_tol=1e-3)
    assert len(diag_high.annotations) >= 3


def test_two_body_orbit_parameter_change_matches_analytical_vis_viva() -> None:
    sim_circ, _ = run_simulation_pipeline(
        "two_body_orbit",
        {"r_periapsis_km": 7000.0, "speed_factor": 1.0, "central_mass_earths": 1.0},
    )
    sim_ellip, _ = run_simulation_pipeline(
        "two_body_orbit",
        {"r_periapsis_km": 7000.0, "speed_factor": 1.2, "central_mass_earths": 1.0},
    )
    assert float(sim_circ.computed_metrics["eccentricity"]) < 0.005
    e_ellip = float(sim_ellip.computed_metrics["eccentricity"])
    apo_ellip = float(sim_ellip.computed_metrics["apoapsis_km"])

    # Analytical eccentricity for speed_factor k_v at periapsis: e = k_v^2 - 1
    expected_e = 1.2**2 - 1.0
    expected_apo = 7000.0 * (1.0 + expected_e) / (1.0 - expected_e)
    assert math.isclose(e_ellip, expected_e, abs_tol=0.01)
    assert math.isclose(apo_ellip, expected_apo, rel_tol=0.01)


def test_vector_field_parameter_change_scales_and_inverts() -> None:
    sim_pos, _ = run_simulation_pipeline("vector_field", {"strength_k": 10.0, "grid_extent": 4.0})
    sim_dbl, _ = run_simulation_pipeline("vector_field", {"strength_k": 20.0, "grid_extent": 4.0})
    sim_neg, _ = run_simulation_pipeline("vector_field", {"strength_k": -10.0, "grid_extent": 4.0})

    assert sim_pos.scientific_status == "mathematically_derived"
    m1 = float(sim_pos.computed_metrics["max_magnitude"])
    m2 = float(sim_dbl.computed_metrics["max_magnitude"])
    assert math.isclose(m2, 2.0 * m1, rel_tol=1e-4)
    assert sim_pos.field_vectors is not None and sim_neg.field_vectors is not None
    # Flipping sign of k flips every field vector component
    assert math.isclose(sim_pos.field_vectors[0][3], -sim_neg.field_vectors[0][3], rel_tol=1e-4)


def test_manim_worker_renders_real_mp4(tmp_path: Path) -> None:
    asset, mp4_path = render_manim_animation("projectile_motion", tmp_path, timeout_sec=60)
    assert asset.status == "ready", f"Manim degraded unexpectedly: {asset.note}"
    assert mp4_path is not None and mp4_path.exists()
    assert mp4_path.stat().st_size > 1000
