"""Tests for Phase 1 simulation capability probing."""

from app.capabilities import SimCapabilities, probe_capabilities


def test_probe_capabilities_returns_booleans() -> None:
    caps = probe_capabilities()
    assert isinstance(caps, SimCapabilities)
    data = caps.to_dict()
    assert set(data.keys()) == {
        "ffmpeg_available",
        "latex_available",
        "dvisvgm_available",
        "cpp_compiler_available",
    }
    assert all(isinstance(v, bool) for v in data.values())
