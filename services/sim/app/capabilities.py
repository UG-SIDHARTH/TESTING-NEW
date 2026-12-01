"""Runtime capability probe for ffmpeg, LaTeX, Manim, and C++ compute."""

from __future__ import annotations

import shutil
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class SimCapabilities:
    """Host runtime capabilities available to the simulation worker."""

    ffmpeg_available: bool
    latex_available: bool
    dvisvgm_available: bool
    cpp_compiler_available: bool

    def to_dict(self) -> dict[str, bool]:
        return asdict(self)


def probe_capabilities() -> SimCapabilities:
    """Detect installed media, TeX, and compiler binaries on the host."""
    return SimCapabilities(
        ffmpeg_available=shutil.which("ffmpeg") is not None,
        latex_available=(
            shutil.which("pdflatex") is not None or shutil.which("xelatex") is not None
        ),
        dvisvgm_available=shutil.which("dvisvgm") is not None,
        cpp_compiler_available=(
            shutil.which("cl") is not None
            or shutil.which("g++") is not None
            or shutil.which("clang++") is not None
        ),
    )
