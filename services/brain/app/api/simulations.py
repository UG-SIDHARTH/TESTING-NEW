"""Simulation computation, Manim worker dispatch, and asset serving endpoints."""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
from typing import Annotated

from apollon_schemas import (
    ManimAssetSpec,
    SimulationPipelineRequest,
    SimulationPipelineResponse,
    SimulationType,
)
from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.bootstrap import ensure_local_student
from app.core.cache import simulation_cache
from app.core.sim_loader import ensure_sim_on_path
from app.db.models import Asset
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1/simulations", tags=["simulations"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]

SIM_ASSETS_DIR = Path(__file__).resolve().parents[2] / "var" / "sim_assets"


def _load_sim_workers():
    ensure_sim_on_path()
    from app.manim_worker.worker import render_manim_animation
    from app.three_scenes.physics_models import run_simulation_pipeline

    return run_simulation_pipeline, render_manim_animation


@router.get("/examples", response_model=list[SimulationPipelineResponse])
async def list_verified_examples(response: Response) -> list[SimulationPipelineResponse]:
    """Return the three SciPy/C++ verified example simulations (cached)."""
    cached = simulation_cache.get("examples:all")
    if cached is not None:
        response.headers["X-Cache"] = "HIT"
        return cached

    run_pipeline, _ = _load_sim_workers()
    examples: list[SimulationPipelineResponse] = []
    for sim_type in ("projectile_motion", "two_body_orbit", "vector_field"):
        sim_3d, diagram_2d = run_pipeline(sim_type, {})  # type: ignore[arg-type]
        examples.append(SimulationPipelineResponse(sim_3d=sim_3d, diagram_2d=diagram_2d))
    simulation_cache.set("examples:all", examples)
    response.headers["X-Cache"] = "MISS"
    return examples


@router.post("/compute", response_model=SimulationPipelineResponse)
async def compute_simulation(
    payload: SimulationPipelineRequest,
    response: Response,
    session: DbSessionDep,
) -> SimulationPipelineResponse:
    """Recompute 3D & 2D physics scene JSON against SciPy/C++ and optionally render Manim MP4."""
    cache_key = json.dumps({"sim_type": payload.sim_type, "params": payload.params}, sort_keys=True)
    if not payload.render_manim:
        cached = simulation_cache.get(cache_key)
        if cached is not None:
            response.headers["X-Cache"] = "HIT"
            return cached

    run_pipeline, render_manim = _load_sim_workers()
    sim_3d, diagram_2d = await asyncio.to_thread(run_pipeline, payload.sim_type, payload.params)

    user = await ensure_local_student(session)
    scene_asset = Asset(
        id=sim_3d.sim_id,
        owner_user_id=user.id,
        kind="three_scene",
        storage_backend="local",
        storage_key=f"{sim_3d.sim_id}.json",
        mime_type="application/json",
        byte_size=len(sim_3d.model_dump_json()),
        sha256=hashlib.sha256(sim_3d.model_dump_json().encode("utf-8")).hexdigest(),
        metadata_json={"sim_type": payload.sim_type, "params": payload.params},
    )
    session.add(scene_asset)

    manim_asset: ManimAssetSpec | None = None
    if payload.render_manim:
        manim_asset, mp4_path = await asyncio.to_thread(
            render_manim, payload.sim_type, SIM_ASSETS_DIR
        )
        if mp4_path is not None and mp4_path.exists():
            raw_bytes = mp4_path.read_bytes()
            session.add(
                Asset(
                    id=manim_asset.asset_id,
                    owner_user_id=user.id,
                    kind="manim_video",
                    storage_backend="local",
                    storage_key=mp4_path.name,
                    mime_type="video/mp4",
                    byte_size=len(raw_bytes),
                    sha256=hashlib.sha256(raw_bytes).hexdigest(),
                    metadata_json={"sim_type": payload.sim_type, "engine": manim_asset.engine_used},
                )
            )

    await session.commit()
    result = SimulationPipelineResponse(
        sim_3d=sim_3d,
        diagram_2d=diagram_2d,
        manim_asset=manim_asset,
    )
    if not payload.render_manim:
        simulation_cache.set(cache_key, result)
    response.headers["X-Cache"] = "MISS"
    return result


@router.get("/assets/{filename}")
async def serve_simulation_asset(filename: str) -> FileResponse:
    """Safely serve rendered Manim MP4 animations from SIM_ASSETS_DIR."""
    safe_name = Path(filename).name
    if safe_name != filename or not safe_name.endswith(".mp4"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid asset name.")
    target = (SIM_ASSETS_DIR / safe_name).resolve()
    if not str(target).startswith(str(SIM_ASSETS_DIR.resolve())) or not target.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Simulation asset missing."
        )
    return FileResponse(path=target, media_type="video/mp4", filename=safe_name)


def build_sim_blocks_for_topic(
    user_text: str,
) -> tuple[SimulationType, SimulationPipelineResponse] | None:
    """Match a user prompt to one of the verified simulation pipelines."""
    lowered = user_text.lower()
    if any(k in lowered for k in ("projectile", "ballistic", "launch angle", "trajectory")):
        sim_type: SimulationType = "projectile_motion"
    elif any(k in lowered for k in ("orbit", "kepler", "hohmann", "two-body", "satellite")):
        sim_type = "two_body_orbit"
    elif any(
        k in lowered for k in ("vector field", "inverse-square", "divergence", "flux", "gradient")
    ):
        sim_type = "vector_field"
    else:
        return None

    run_pipeline, _ = _load_sim_workers()
    sim_3d, diagram_2d = run_pipeline(sim_type, {})
    return sim_type, SimulationPipelineResponse(sim_3d=sim_3d, diagram_2d=diagram_2d)
