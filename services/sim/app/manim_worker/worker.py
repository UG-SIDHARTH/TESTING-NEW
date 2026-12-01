"""Manim animation worker rendering MP4 assets and returning asset metadata."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

from apollon_schemas import ManimAssetSpec, SimulationType

from app.capabilities import probe_capabilities


def _manim_script_for_sim(sim_type: SimulationType, output_stem: str) -> str:
    if sim_type == "two_body_orbit":
        return f"""from manim import *

class {output_stem}(Scene):
    def construct(self):
        title = Text("Two-Body Keplerian Orbit", font_size=32)
        title.to_edge(UP)
        planet = Dot(point=LEFT * 1.2, color=ORANGE, radius=0.22)
        orbit = Ellipse(width=6.0, height=3.6, color=BLUE)
        sat = Dot(point=orbit.point_from_proportion(0), color=WHITE, radius=0.12)
        self.play(Write(title), FadeIn(planet), Create(orbit))
        self.play(MoveAlongPath(sat, orbit), run_time=2.5, rate_func=linear)
        self.wait(0.3)
"""
    if sim_type == "vector_field":
        return f"""from manim import *

class {output_stem}(Scene):
    def construct(self):
        title = Text("Inverse-Square Radial Vector Field", font_size=30)
        title.to_edge(UP)
        field = ArrowVectorField(
            lambda pos: pos / max(np.linalg.norm(pos)**3, 0.4) * 0.9,
            x_range=[-3, 3, 1.0],
            y_range=[-2, 2, 1.0],
        )
        source = Dot(ORIGIN, color=RED, radius=0.16)
        self.play(Write(title), FadeIn(source), Create(field), run_time=2.0)
        self.wait(0.4)
"""
    return f"""from manim import *

class {output_stem}(Scene):
    def construct(self):
        title = Text("Projectile Trajectory", font_size=32)
        title.to_edge(UP)
        axes = Axes(x_range=[0, 10, 2], y_range=[0, 5, 1], x_length=8, y_length=4)
        curve = axes.plot(lambda x: 1.6 * x - 0.16 * x * x, x_range=[0, 10], color=BLUE)
        ball = Dot(axes.c2p(0, 0), color=WHITE, radius=0.12)
        self.play(Write(title), Create(axes), Create(curve))
        self.play(MoveAlongPath(ball, curve), run_time=2.0)
        self.wait(0.3)
"""


def render_manim_animation(
    sim_type: SimulationType,
    output_dir: Path,
    timeout_sec: int = 45,
) -> tuple[ManimAssetSpec, Path | None]:
    """Render an educational Manim MP4 into output_dir, degrading gracefully on failure."""
    caps = probe_capabilities()
    asset_id = f"manim_{sim_type}_{uuid4().hex[:8]}"

    if not caps.ffmpeg_available:
        return (
            ManimAssetSpec(
                asset_id=asset_id,
                title=f"{sim_type.replace('_', ' ').title()} Animation",
                status="degraded",
                engine_used="none",
                note="ffmpeg unavailable on host; interactive 2D/3D simulations remain active.",
            ),
            None,
        )

    sim_python = Path(__file__).resolve().parents[2] / ".venv" / "Scripts" / "python.exe"
    py_exe = str(sim_python) if sim_python.exists() else sys.executable
    scene_cls = f"ApollonScene_{uuid4().hex[:6]}"
    script_src = _manim_script_for_sim(sim_type, scene_cls)

    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        script_path = tmp_dir / "scene.py"
        script_path.write_text(script_src, encoding="utf-8")
        media_dir = tmp_dir / "media"

        try:
            proc = subprocess.run(
                [
                    py_exe,
                    "-m",
                    "manim",
                    "-ql",
                    "--media_dir",
                    str(media_dir),
                    str(script_path),
                    scene_cls,
                ],
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                check=False,
            )
            if proc.returncode != 0:
                return (
                    ManimAssetSpec(
                        asset_id=asset_id,
                        title=f"{sim_type.replace('_', ' ').title()} Animation",
                        status="degraded",
                        engine_used="manim",
                        note=f"Manim exited with code {proc.returncode}: {proc.stderr[-220:]}",
                    ),
                    None,
                )

            mp4_files = list(media_dir.rglob("*.mp4"))
            if not mp4_files:
                return (
                    ManimAssetSpec(
                        asset_id=asset_id,
                        title=f"{sim_type.replace('_', ' ').title()} Animation",
                        status="degraded",
                        engine_used="manim",
                        note="Manim completed without producing an MP4 file.",
                    ),
                    None,
                )

            dest_path = output_dir / f"{asset_id}.mp4"
            shutil.copy2(mp4_files[0], dest_path)
            return (
                ManimAssetSpec(
                    asset_id=asset_id,
                    title=f"{sim_type.replace('_', ' ').title()} Animation",
                    status="ready",
                    video_url=f"/api/v1/simulations/assets/{dest_path.name}",
                    mime_type="video/mp4",
                    engine_used="manim + ffmpeg"
                    + (" + latex" if caps.latex_available else " (Text mode, no LaTeX)"),
                    note=None,
                ),
                dest_path,
            )
        except Exception as exc:
            return (
                ManimAssetSpec(
                    asset_id=asset_id,
                    title=f"{sim_type.replace('_', ' ').title()} Animation",
                    status="degraded",
                    engine_used="manim",
                    note=f"Manim render degraded cleanly: {exc}",
                ),
                None,
            )
