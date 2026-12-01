# Optional C++ High-Performance Compute Module

Phase 1 establishes the workspace structure for `/services/sim`.
In Phase 3 and Phase 5, computationally intensive numerical kernels (such as multi-body integration or vector-field grid sweeps) will be implemented here with a validated Python binding (`pybind11`/`nanobind`) and automatically fall back to SciPy if no native extension is compiled on a host.
