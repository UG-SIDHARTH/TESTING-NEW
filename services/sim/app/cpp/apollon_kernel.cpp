#include <cmath>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <stdexcept>
#include <vector>

namespace py = pybind11;

namespace {

struct State6 {
    double x, y, z, vx, vy, vz;
};

State6 deriv(const State6& s, double mu) {
    const double r2 = s.x * s.x + s.y * s.y + s.z * s.z;
    const double r = std::sqrt(r2);
    if (r <= 1e-9 || !std::isfinite(r)) {
        throw std::invalid_argument("Orbital radius became singular or non-finite.");
    }
    const double inv_r3 = -mu / (r2 * r);
    return State6{
        s.vx,
        s.vy,
        s.vz,
        inv_r3 * s.x,
        inv_r3 * s.y,
        inv_r3 * s.z,
    };
}

State6 add_scaled(const State6& a, const State6& b, double scale) {
    return State6{
        a.x + scale * b.x,
        a.y + scale * b.y,
        a.z + scale * b.z,
        a.vx + scale * b.vx,
        a.vy + scale * b.vy,
        a.vz + scale * b.vz,
    };
}

double specific_energy(const State6& s, double mu) {
    const double r = std::sqrt(s.x * s.x + s.y * s.y + s.z * s.z);
    const double v2 = s.vx * s.vx + s.vy * s.vy + s.vz * s.vz;
    return 0.5 * v2 - mu / r;
}

}  // namespace

py::dict propagate_two_body_rk4(
    double r0_x,
    double r0_y,
    double r0_z,
    double v0_x,
    double v0_y,
    double v0_z,
    double mu,
    double dt,
    int steps
) {
    if (steps <= 0 || steps > 500000) {
        throw std::invalid_argument("steps must be in [1, 500000].");
    }
    if (!(dt > 0.0) || !std::isfinite(dt) || !(mu > 0.0) || !std::isfinite(mu)) {
        throw std::invalid_argument("dt and mu must be positive finite values.");
    }

    State6 s{r0_x, r0_y, r0_z, v0_x, v0_y, v0_z};
    const double e0 = specific_energy(s, mu);

    std::vector<std::vector<double>> positions;
    positions.reserve(static_cast<size_t>(steps) + 1);
    positions.push_back({s.x, s.y, s.z});

    for (int i = 0; i < steps; ++i) {
        const State6 k1 = deriv(s, mu);
        const State6 k2 = deriv(add_scaled(s, k1, 0.5 * dt), mu);
        const State6 k3 = deriv(add_scaled(s, k2, 0.5 * dt), mu);
        const State6 k4 = deriv(add_scaled(s, k3, dt), mu);

        const double h6 = dt / 6.0;
        s.x += h6 * (k1.x + 2.0 * k2.x + 2.0 * k3.x + k4.x);
        s.y += h6 * (k1.y + 2.0 * k2.y + 2.0 * k3.y + k4.y);
        s.z += h6 * (k1.z + 2.0 * k2.z + 2.0 * k3.z + k4.z);
        s.vx += h6 * (k1.vx + 2.0 * k2.vx + 2.0 * k3.vx + k4.vx);
        s.vy += h6 * (k1.vy + 2.0 * k2.vy + 2.0 * k3.vy + k4.vy);
        s.vz += h6 * (k1.vz + 2.0 * k2.vz + 2.0 * k3.vz + k4.vz);

        positions.push_back({s.x, s.y, s.z});
    }

    const double r_final = std::sqrt(s.x * s.x + s.y * s.y + s.z * s.z);
    const double v_final = std::sqrt(s.vx * s.vx + s.vy * s.vy + s.vz * s.vz);
    const double e_final = specific_energy(s, mu);
    const double drift = std::abs(e0) > 1e-12 ? std::abs(e_final - e0) / std::abs(e0) : 0.0;

    py::dict result;
    result["positions"] = positions;
    result["final_position"] = std::vector<double>{s.x, s.y, s.z};
    result["final_velocity"] = std::vector<double>{s.vx, s.vy, s.vz};
    result["final_radius_m"] = r_final;
    result["final_speed_m_s"] = v_final;
    result["specific_energy_j_kg"] = e_final;
    result["energy_drift_rel"] = drift;
    return result;
}

std::vector<std::vector<double>> evaluate_inverse_square_field(
    const std::vector<std::vector<double>>& points,
    double strength
) {
    if (!std::isfinite(strength)) {
        throw std::invalid_argument("Field strength must be finite.");
    }
    std::vector<std::vector<double>> vectors;
    vectors.reserve(points.size());
    for (const auto& pt : points) {
        if (pt.size() != 3) {
            throw std::invalid_argument("Each grid point must have [x, y, z].");
        }
        const double r2 = pt[0] * pt[0] + pt[1] * pt[1] + pt[2] * pt[2];
        const double r = std::sqrt(r2);
        if (r < 1e-9) {
            vectors.push_back({0.0, 0.0, 0.0});
        } else {
            const double factor = strength / (r2 * r);
            vectors.push_back({factor * pt[0], factor * pt[1], factor * pt[2]});
        }
    }
    return vectors;
}

PYBIND11_MODULE(apollon_cpp, m) {
    m.doc() = "APOLLON validated C++17 numerical kernel for orbital mechanics and vector fields";
    m.def(
        "propagate_two_body_rk4",
        &propagate_two_body_rk4,
        py::arg("r0_x"),
        py::arg("r0_y"),
        py::arg("r0_z"),
        py::arg("v0_x"),
        py::arg("v0_y"),
        py::arg("v0_z"),
        py::arg("mu"),
        py::arg("dt"),
        py::arg("steps"),
        "Propagate a 3D two-body orbit using RK4."
    );
    m.def(
        "evaluate_inverse_square_field",
        &evaluate_inverse_square_field,
        py::arg("points"),
        py::arg("strength"),
        "Evaluate F(r) = k * r / |r|^3 across 3D points."
    );
}
