"""Brain status and prompt inspection endpoints (no secrets exposed)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.brain import BrainOrchestrator
from app.core.cache import brain_response_cache, simulation_cache
from app.prompts import load_all_prompts

router = APIRouter(prefix="/api/v1/brain", tags=["brain"])


@router.get("/status")
async def brain_status() -> dict[str, Any]:
    """Return adapter live/mock status and loaded versioned system prompts."""
    orchestrator = BrainOrchestrator()
    prompts = load_all_prompts()
    return {
        "adapters": orchestrator.get_adapter_status(),
        "caches": {
            "simulation": simulation_cache.stats(),
            "brain": brain_response_cache.stats(),
        },
        "prompts": {
            pid: {"version": p.version, "output_schema": p.output_schema_name}
            for pid, p in prompts.items()
        },
    }
